from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from django.conf import settings
from apps.accounts.models import UserProfile
from .models import ReferralCommission
from .serializers import ReferralMemberSerializer

def ok(data): return Response({'success': True, **data})

BASE_URL = getattr(settings, 'SITE_BASE_URL', 'http://127.0.0.1:8000')


class ReferralStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        total_commission = ReferralCommission.objects.filter(
            referrer=user).aggregate(total=Sum('commission_amt'))['total'] or 0

        # Generate invite code from user pk if not stored
        invite_code = getattr(user, 'invite_code', None) or f"REF{user.pk:06d}"
        invite_url  = f"{BASE_URL}/register/?ref={invite_code}"

        levels = {}
        for lvl in [1, 2, 3]:
            members_at_level = _get_level_members(user, lvl)
            active = sum(
                1 for m in members_at_level
                if m.investments.filter(status='active').exists()
            )
            levels[lvl] = {'total': len(members_at_level), 'active': active}

        return ok({
            'commission_balance':      float(user.commission_bal),
            'total_commission_earned': float(total_commission),
            'invite_code': invite_code,
            'invite_url':  invite_url,
            'levels': levels,
        })


class TeamMembersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        level   = int(request.query_params.get('level', 1))
        members = _get_level_members(request.user, level)
        s = ReferralMemberSerializer(members, many=True)
        return ok({'level': level, 'members': s.data, 'count': len(members)})


class InviteLinkView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        invite_code = getattr(user, 'invite_code', None) or f"REF{user.pk:06d}"
        invite_url  = f"{BASE_URL}/register/?ref={invite_code}"
        return ok({'invite_code': invite_code, 'invite_url': invite_url})


def _get_level_members(user, level):
    """
    Returns UserProfile queryset for the given referral level.
    Level 1 = users directly invited by `user`
    Level 2 = users invited by level-1 members
    Level 3 = users invited by level-2 members
    """
    if level == 1:
        return list(
            UserProfile.objects.filter(invited_by=user).select_related('invited_by')
        )
    elif level == 2:
        # Get the actual User PKs of level-1 members, not profile PKs
        l1_user_ids = UserProfile.objects.filter(
            invited_by=user
        ).values_list('id', flat=True)
        return list(
            UserProfile.objects.filter(
                invited_by__in=l1_user_ids
            ).select_related('invited_by')
        )
    elif level == 3:
        l1_user_ids = UserProfile.objects.filter(
            invited_by=user
        ).values_list('id', flat=True)
        l2_user_ids = UserProfile.objects.filter(
            invited_by__in=l1_user_ids
        ).values_list('id', flat=True)
        return list(
            UserProfile.objects.filter(
                invited_by__in=l2_user_ids
            ).select_related('invited_by')
        )
    return []