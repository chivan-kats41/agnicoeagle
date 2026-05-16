from rest_framework import serializers
from apps.accounts.models import UserProfile
from .models import ReferralCommission

class ReferralMemberSerializer(serializers.ModelSerializer):
    masked_phone   = serializers.ReadOnlyField()
    has_invested   = serializers.SerializerMethodField()
    class Meta:
        model  = UserProfile
        fields = ['id','masked_phone','nickname','date_joined','has_invested']
    def get_has_invested(self, obj):
        return obj.investments.filter(status='active').exists()

class CommissionSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ReferralCommission
        fields = ['id','level','rate','commission_amt','is_paid','created_at']