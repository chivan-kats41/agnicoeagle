"""
accounts/admin.py

Custom Django admin for UserProfile and OTPRecord.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.db.models import Sum

from .models import UserProfile, OTPRecord


@admin.register(UserProfile)
class UserProfileAdmin(UserAdmin):
    list_display = [
        'phone', 'nickname', 'vip_badge_display',
        'balance_display', 'commission_display',
        'is_verified', 'is_active', 'date_joined',
    ]
    list_filter = ['vip_level', 'is_verified', 'is_active', 'date_joined']
    search_fields = ['phone', 'nickname', 'invite_code']
    ordering = ['-date_joined']
    readonly_fields = ['date_joined', 'last_login_ip', 'invite_code', 'invite_url_display']

    fieldsets = (
        (_('Login credentials'), {'fields': ('phone', 'password')}),
        (_('Personal info'), {'fields': ('nickname', 'avatar')}),
        (_('Referral'), {'fields': ('invite_code', 'invite_url_display', 'invited_by')}),
        (_('VIP & Wallets'), {'fields': ('vip_level', 'balance', 'commission_bal')}),
        (_('Status'), {'fields': ('is_verified', 'is_active', 'is_staff', 'is_superuser')}),
        (_('Permissions'), {'fields': ('groups', 'user_permissions')}),
        (_('Important dates'), {'fields': ('date_joined', 'last_login_ip')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('phone', 'nickname', 'password1', 'password2'),
        }),
    )

    def vip_badge_display(self, obj):
        colors = {0: '#6c757d', 1: '#007bff', 2: '#fd7e14', 3: '#ffc107'}
        color = colors.get(obj.vip_level, '#6c757d')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px;">{}</span>',
            color,
            obj.get_vip_display_badge(),
        )
    vip_badge_display.short_description = 'VIP'

    def balance_display(self, obj):
        return f'UGX {obj.balance:,.0f}'
    balance_display.short_description = 'Balance'

    def commission_display(self, obj):
        return f'UGX {obj.commission_bal:,.0f}'
    commission_display.short_description = 'Commission'

    def invite_url_display(self, obj):
        return format_html('<a href="{}" target="_blank">{}</a>', obj.invite_url, obj.invite_url)
    invite_url_display.short_description = 'Invite URL'


@admin.register(OTPRecord)
class OTPRecordAdmin(admin.ModelAdmin):
    list_display = ['phone', 'purpose', 'code', 'is_used', 'attempts', 'created_at', 'expires_at']
    list_filter = ['purpose', 'is_used']
    search_fields = ['phone']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'expires_at']

    def has_add_permission(self, request):
        return False