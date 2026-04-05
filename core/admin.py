from django.contrib import admin
from .models import (
    SiteSettings, CryptoWallet, InvestmentPlan, UserProfile,
    Deposit, Investment, Withdrawal, ReferralEarning, Notification, ROITransaction
)

admin.site.site_header = "Hordstake Administration"
admin.site.site_title = "Hordstake Admin"

@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ['site_name', 'minimum_deposit', 'minimum_withdrawal', 'referral_bonus_percent']

@admin.register(CryptoWallet)
class CryptoWalletAdmin(admin.ModelAdmin):
    list_display = ['coin', 'address', 'is_active']

@admin.register(InvestmentPlan)
class InvestmentPlanAdmin(admin.ModelAdmin):
    list_display = ['name', 'daily_roi', 'duration_days', 'min_amount', 'max_amount', 'is_active', 'order']
    list_editable = ['is_active', 'order']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'balance', 'total_deposited', 'total_withdrawn', 'total_earned', 'is_verified']
    search_fields = ['user__username', 'user__email']

@admin.register(Deposit)
class DepositAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'coin', 'status', 'created_at']
    list_filter = ['status', 'coin']
    search_fields = ['user__username', 'transaction_id']

@admin.register(Investment)
class InvestmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'plan', 'amount', 'daily_roi', 'status', 'start_date', 'end_date']
    list_filter = ['status', 'plan']

@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'coin', 'status', 'created_at']
    list_filter = ['status', 'coin']

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'notif_type', 'is_read', 'created_at']

admin.site.register(ReferralEarning)
admin.site.register(ROITransaction)
