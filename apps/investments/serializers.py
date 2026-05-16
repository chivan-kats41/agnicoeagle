from rest_framework import serializers
from .models import InvestmentProduct, UserInvestment, DailyEarningLog


class InvestmentProductSerializer(serializers.ModelSerializer):
    vip_badge = serializers.SerializerMethodField()

    class Meta:
        model  = InvestmentProduct
        fields = ['id','name','category','image','description','vip_required','vip_badge',
                  'price','duration_days','daily_earning','total_return','max_shares','is_active']

    def get_vip_badge(self, obj):
        return f'VIP{obj.vip_required}'


class BuyInvestmentSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    shares     = serializers.IntegerField(min_value=1)

    def validate(self, data):
        try:
            product = InvestmentProduct.objects.get(id=data['product_id'], is_active=True)
        except InvestmentProduct.DoesNotExist:
            raise serializers.ValidationError({'product_id': 'Product not found or inactive.'})
        user = self.context['request'].user
        if not user.can_invest_in(product):
            raise serializers.ValidationError(
                {'product_id': f'VIP{product.vip_required} required. You are VIP{user.vip_level}.'})
        if data['shares'] > product.max_shares:
            raise serializers.ValidationError({'shares': f'Max {product.max_shares} shares.'})
        data['product'] = product
        data['amount']  = product.price * data['shares']
        return data


class DailyEarningLogSerializer(serializers.ModelSerializer):
    class Meta:
        model  = DailyEarningLog
        fields = ['id','amount','date','credited_at']


class UserInvestmentSerializer(serializers.ModelSerializer):
    product          = InvestmentProductSerializer(read_only=True)
    daily_earning    = serializers.ReadOnlyField()
    total_expected   = serializers.ReadOnlyField(source='total_expected_return')
    progress_percent = serializers.ReadOnlyField()
    days_remaining   = serializers.ReadOnlyField()
    earning_logs     = DailyEarningLogSerializer(many=True, read_only=True)

    class Meta:
        model  = UserInvestment
        fields = ['id','product','shares','amount_paid','start_date','end_date','status',
                  'total_earned','total_expected','daily_earning','progress_percent',
                  'days_remaining','last_payout','created_at','earning_logs']