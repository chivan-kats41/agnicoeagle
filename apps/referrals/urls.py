from django.urls import path
from .views import ReferralStatsView, TeamMembersView, InviteLinkView
urlpatterns = [
    path('stats/', ReferralStatsView.as_view(), name='referral-stats'),
    path('team/', TeamMembersView.as_view(), name='referral-team'),
    path('link/', InviteLinkView.as_view(), name='referral-link'),
]