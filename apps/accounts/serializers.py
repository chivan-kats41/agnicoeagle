"""
accounts/serializers.py

DRF serializers for registration, OTP, login, and profile management.
"""
import re
from django.contrib.auth import authenticate
from django.conf import settings
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import UserProfile, OTPRecord


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

UGANDA_PHONE_RE = re.compile(r'^\+256[7][0-9]{8}$')


def normalise_phone(phone: str) -> str:
    phone = phone.strip().replace(' ', '')
    if phone.startswith('07') and len(phone) == 10:
        phone = '+256' + phone[1:]
    elif phone.startswith('256') and not phone.startswith('+'):
        phone = '+' + phone
    return phone


def validate_phone(value: str) -> str:
    value = normalise_phone(value)
    if not UGANDA_PHONE_RE.match(value):
        raise serializers.ValidationError(
            'Enter a valid Uganda phone number (+256 7XXXXXXXX).'
        )
    return value


# ─────────────────────────────────────────────
# Registration
# ─────────────────────────────────────────────

class RegisterSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    password = serializers.CharField(
        min_length=8,
        write_only=True,
        style={'input_type': 'password'},
    )
    password_confirm = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'},
    )
    nickname = serializers.CharField(max_length=50)
    invitation_code = serializers.CharField(max_length=10)

    def validate_phone(self, value):
        value = validate_phone(value)
        if UserProfile.objects.filter(phone=value).exists():
            raise serializers.ValidationError('An account with this phone number already exists.')
        return value

    def validate_invitation_code(self, value):
        value = value.strip().upper()
        if not UserProfile.objects.filter(invite_code=value).exists():
            raise serializers.ValidationError('Invalid invitation code.')
        return value

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        return data

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        invitation_code = validated_data.pop('invitation_code')
        referrer = UserProfile.objects.filter(invite_code=invitation_code).first()

        user = UserProfile.objects.create_user(
            phone=validated_data['phone'],
            password=validated_data['password'],
            nickname=validated_data['nickname'],
            invited_by=referrer,
        )
        return user


# ─────────────────────────────────────────────
# OTP
# ─────────────────────────────────────────────

class SendOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    purpose = serializers.ChoiceField(
        choices=OTPRecord.PURPOSE_CHOICES,
        default=OTPRecord.PURPOSE_REGISTER,
    )

    def validate_phone(self, value):
        return validate_phone(value)


class VerifyOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    code = serializers.CharField(max_length=6, min_length=6)
    purpose = serializers.ChoiceField(
        choices=OTPRecord.PURPOSE_CHOICES,
        default=OTPRecord.PURPOSE_REGISTER,
    )

    def validate_phone(self, value):
        return validate_phone(value)

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError('OTP must contain only digits.')
        return value


# ─────────────────────────────────────────────
# Login
# ─────────────────────────────────────────────

class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate_phone(self, value):
        return validate_phone(value)

    def validate(self, data):
        phone = data.get('phone')
        password = data.get('password')

        user = authenticate(
            request=self.context.get('request'),
            username=phone,
            password=password,
        )
        if not user:
            raise serializers.ValidationError(
                {'non_field_errors': 'Invalid phone number or password.'}
            )
        if not user.is_verified:
            raise serializers.ValidationError(
                {'non_field_errors': 'Please verify your phone number first.'}
            )
        if not user.is_active:
            raise serializers.ValidationError(
                {'non_field_errors': 'Your account has been deactivated. Contact support.'}
            )
        data['user'] = user
        return data

    def get_tokens(self, user) -> dict:
        refresh = RefreshToken.for_user(user)
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }


# ─────────────────────────────────────────────
# Profile
# ─────────────────────────────────────────────

class UserProfileSerializer(serializers.ModelSerializer):
    masked_phone = serializers.ReadOnlyField()
    invite_url = serializers.ReadOnlyField()
    vip_badge = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            'id',
            'phone',
            'masked_phone',
            'nickname',
            'avatar',
            'invite_code',
            'invite_url',
            'invited_by',
            'vip_level',
            'vip_badge',
            'balance',
            'commission_bal',
            'is_verified',
            'date_joined',
        ]
        read_only_fields = [
            'id', 'phone', 'invite_code', 'invited_by',
            'vip_level', 'balance', 'commission_bal',
            'is_verified', 'date_joined',
        ]

    def get_vip_badge(self, obj):
        return obj.get_vip_display_badge()


class UpdateProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ['nickname', 'avatar']


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate(self, data):
        if data['new_password'] != data['new_password_confirm']:
            raise serializers.ValidationError(
                {'new_password_confirm': 'New passwords do not match.'}
            )
        return data

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value