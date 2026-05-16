from django.contrib import admin
from django.utils.html import format_html
from .models import InvestmentProduct, UserInvestment, DailyEarningLog


@admin.register(InvestmentProduct)
class InvestmentProductAdmin(admin.ModelAdmin):
    list_display  = ['name', 'category', 'vip_required', 'price_display',
                     'daily_earning_display', 'duration_days', 'max_shares', 'is_active']
    list_filter   = ['category', 'vip_required', 'is_active']
    search_fields = ['name']
    list_editable = ['is_active']

    def price_display(self, obj):
        return f'UGX {obj.price:,.0f}'
    price_display.short_description = 'Price/share'

    def daily_earning_display(self, obj):
        return f'UGX {obj.daily_earning:,.0f}'
    daily_earning_display.short_description = 'Daily/share'


@admin.register(UserInvestment)
class UserInvestmentAdmin(admin.ModelAdmin):
    list_display  = ['user', 'product', 'shares', 'amount_paid_display',
                     'status', 'start_date', 'end_date', 'total_earned_display']
    list_filter   = ['status', 'product', 'start_date']
    search_fields = ['user__phone', 'user__nickname', 'product__name']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'created_at'

    def amount_paid_display(self, obj):
        return f'UGX {obj.amount_paid:,.0f}'
    amount_paid_display.short_description = 'Amount paid'

    def total_earned_display(self, obj):
        return f'UGX {obj.total_earned:,.0f}'
    total_earned_display.short_description = 'Total earned'


@admin.register(DailyEarningLog)
class DailyEarningLogAdmin(admin.ModelAdmin):
    list_display  = ['investment', 'date', 'amount', 'credited_at']
    list_filter   = ['date']
    search_fields = ['investment__user__phone']
    readonly_fields = ['credited_at']