"""
accounts/views.py

All authentication API views:
  POST /api/auth/register/
  POST /api/auth/send-otp/
  POST /api/auth/verify-otp/
  POST /api/auth/login/
  POST /api/auth/logout/
  GET  /api/auth/profile/
  PUT  /api/auth/profile/update/
  POST /api/auth/change-password/
"""
import logging
from django.utils import timezone
from django.db import transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator
from django.shortcuts import render

from .models import UserProfile, OTPRecord
from .serializers import (
    RegisterSerializer,
    SendOTPSerializer,
    VerifyOTPSerializer,
    LoginSerializer,
    UserProfileSerializer,
    UpdateProfileSerializer,
    ChangePasswordSerializer,
)
from .tasks import send_otp_sms

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def success_response(data: dict, status_code=status.HTTP_200_OK) -> Response:
    return Response({'success': True, **data}, status=status_code)


def error_response(message: str, errors=None, status_code=status.HTTP_400_BAD_REQUEST) -> Response:
    payload = {'success': False, 'message': message}
    if errors:
        payload['errors'] = errors
    return Response(payload, status=status_code)


def set_jwt_cookies(response: Response, user) -> Response:
    """Attach JWT access + refresh tokens as httpOnly cookies."""
    refresh = RefreshToken.for_user(user)
    access_token = str(refresh.access_token)
    refresh_token = str(refresh)

    response.set_cookie(
        'access_token',
        access_token,
        httponly=True,
        secure=True,
        samesite='Lax',
        max_age=86400,        # 24 hours
    )
    response.set_cookie(
        'refresh_token',
        refresh_token,
        httponly=True,
        secure=True,
        samesite='Lax',
        max_age=30 * 86400,   # 30 days
    )
    return response, {'access': access_token, 'refresh': refresh_token}


# ─────────────────────────────────────────────
# Registration
# ─────────────────────────────────────────────

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Registration failed.', errors=serializer.errors)

        with transaction.atomic():
            user = serializer.save()

        logger.info('New user registered: %s (invited by: %s)',
                    user.phone, user.invited_by)

        return success_response(
            {
                'message': 'Registration successful. Please verify your phone number.',
                'user_id': user.id,
                'phone': user.phone,
            },
            status_code=status.HTTP_201_CREATED,
        )


# ─────────────────────────────────────────────
# OTP: Send
# ─────────────────────────────────────────────

@method_decorator(ratelimit(key='post:phone', rate='3/h', method='POST', block=True), name='dispatch')
class SendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SendOTPSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Invalid request.', errors=serializer.errors)

        phone = serializer.validated_data['phone']
        purpose = serializer.validated_data.get('purpose', OTPRecord.PURPOSE_REGISTER)

        # For registration OTP, phone must not yet be verified
        if purpose == OTPRecord.PURPOSE_REGISTER:
            user = UserProfile.objects.filter(phone=phone).first()
            if user and user.is_verified:
                return error_response(
                    'This phone number is already verified. Please log in.',
                    status_code=status.HTTP_409_CONFLICT,
                )

        # Create OTP record (invalidates previous active ones)
        otp = OTPRecord.create_for_phone(phone, purpose=purpose)

        # Dispatch SMS via Celery (async)
        send_otp_sms.delay(phone, otp.code, purpose)

        logger.info('OTP dispatched to %s (purpose: %s)', phone, purpose)

        return success_response({
            'message': f'OTP sent to {phone}. Valid for 5 minutes.',
            'phone': phone,
        })


# ─────────────────────────────────────────────
# OTP: Verify
# ─────────────────────────────────────────────

class VerifyOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Invalid request.', errors=serializer.errors)

        phone = serializer.validated_data['phone']
        code = serializer.validated_data['code']
        purpose = serializer.validated_data.get('purpose', OTPRecord.PURPOSE_REGISTER)

        # Find the latest active OTP for this phone + purpose
        otp = (
            OTPRecord.objects
            .filter(phone=phone, purpose=purpose, is_used=False)
            .order_by('-created_at')
            .first()
        )

        if not otp:
            return error_response(
                'No active OTP found. Please request a new one.',
                status_code=status.HTTP_404_NOT_FOUND,
            )

        success, message = otp.verify(code)
        if not success:
            return error_response(message, status_code=status.HTTP_400_BAD_REQUEST)

        # Mark user as verified and issue JWT
        if purpose == OTPRecord.PURPOSE_REGISTER:
            user = UserProfile.objects.filter(phone=phone).first()
            if not user:
                return error_response(
                    'User not found. Please register first.',
                    status_code=status.HTTP_404_NOT_FOUND,
                )
            with transaction.atomic():
                user.is_verified = True
                user.save(update_fields=['is_verified'])

            response = success_response({
                'message': 'Phone verified successfully. Welcome to AgnicoEagle!',
                'user': UserProfileSerializer(user).data,
            })
            response, tokens = set_jwt_cookies(response, user)
            response.data['tokens'] = tokens
            return response

        return success_response({'message': message, 'phone': phone})


# ─────────────────────────────────────────────
# Login
# ─────────────────────────────────────────────

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return error_response('Login failed.', errors=serializer.errors)

        user = serializer.validated_data['user']

        # Record login IP
        ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', ''))
        if ip:
            user.last_login_ip = ip.split(',')[0].strip()
            user.save(update_fields=['last_login_ip'])

        tokens = serializer.get_tokens(user)
        response = success_response({
            'message': 'Login successful.',
            'user': UserProfileSerializer(user).data,
            'tokens': tokens,
        })
        response, _ = set_jwt_cookies(response, user)

        logger.info('User logged in: %s from IP %s', user.phone, ip)
        return response


# ─────────────────────────────────────────────
# Logout
# ─────────────────────────────────────────────

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh') or request.COOKIES.get('refresh_token')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except TokenError:
            pass  # Already expired or invalid — still clear cookies

        response = success_response({'message': 'Logged out successfully.'})
        response.delete_cookie('access_token')
        response.delete_cookie('refresh_token')
        return response


# ─────────────────────────────────────────────
# Profile
# ─────────────────────────────────────────────

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return success_response({'user': serializer.data})

    def put(self, request):
        serializer = UpdateProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        if not serializer.is_valid():
            return error_response('Update failed.', errors=serializer.errors)
        serializer.save()
        return success_response({
            'message': 'Profile updated.',
            'user': UserProfileSerializer(request.user).data,
        })


# ─────────────────────────────────────────────
# Change Password
# ─────────────────────────────────────────────

class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request},
        )
        if not serializer.is_valid():
            return error_response('Password change failed.', errors=serializer.errors)

        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])

        # Invalidate all tokens by blacklisting current refresh
        try:
            refresh = request.data.get('refresh') or request.COOKIES.get('refresh_token')
            if refresh:
                RefreshToken(refresh).blacklist()
        except TokenError:
            pass

        return success_response({'message': 'Password changed successfully. Please log in again.'})
    
    def account_page(request):
        menu_items = [
            {"label": "Transaction History", "url": "/transactions/"},
            {"label": "Investment Records",  "url": "/investments/"},
            {"label": "Recharge Records",    "url": "/recharge/"},
            {"label": "Withdrawal Records",  "url": "/withdraw/"},
            {"label": "Security Settings",   "url": "/account/security/"},
            {"label": "Team Members",        "url": "/team/1/"},
        ]
        return render(request, 'accounts/account.html', {'menu_items': menu_items})