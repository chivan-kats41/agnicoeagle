from rest_framework import serializers
from .models import Transaction
import re

UGANDA_PHONE_RE = re.compile(r'^\+256[7][0-9]{8}$')

def validate_phone(val):
    val = val.strip()
    if val.startswith('07') and len(val)==10: val='+256'+val[1:]
    if not UGANDA_PHONE_RE.match(val):
        raise serializers.ValidationError('Valid Uganda phone required (+256 7XXXXXXXX).')
    return val

class RechargeSerializer(serializers.Serializer):
    amount   = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=1000)
    phone    = serializers.CharField(max_length=15)
    provider = serializers.ChoiceField(choices=['mtn','airtel'])
    def validate_phone(self, v): return validate_phone(v)

class WithdrawSerializer(serializers.Serializer):
    amount   = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=5000)
    phone    = serializers.CharField(max_length=15)
    provider = serializers.ChoiceField(choices=['mtn','airtel'])
    def validate_phone(self, v): return validate_phone(v)

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Transaction
        fields = ['id','type','provider','amount','tax_amount','net_amount',
                  'phone_number','provider_ref','internal_ref','status',
                  'narration','initiated_at','completed_at']