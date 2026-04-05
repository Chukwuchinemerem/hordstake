from django.urls import path
from . import views, admin_views

urlpatterns = [
    # ── Public ──
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('plans/', views.plans_page, name='plans'),
    path('contact/', views.contact, name='contact'),

    # ── Auth ──
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # ── User Dashboard ──
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/deposit/', views.deposit_view, name='deposit'),
    path('dashboard/deposit/submit/', views.deposit_submit, name='deposit_submit'),
    path('dashboard/invest/', views.invest_view, name='invest'),
    path('dashboard/invest/<int:plan_id>/', views.invest_plan, name='invest_plan'),
    path('dashboard/withdraw/', views.withdraw_view, name='withdraw'),
    path('dashboard/withdraw/submit/', views.withdraw_submit, name='withdraw_submit'),
    path('dashboard/transactions/', views.transactions_view, name='transactions'),
    path('dashboard/referrals/', views.referrals_view, name='referrals'),
    path('dashboard/profile/', views.profile_view, name='profile'),
    path('dashboard/notifications/', views.notifications_view, name='notifications'),
    path('dashboard/notifications/read/<int:pk>/', views.mark_notification_read, name='mark_read'),

    # ── Admin Panel ──
    path('admin-panel/', admin_views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/users/', admin_views.admin_users, name='admin_users'),
    path('admin-panel/users/<int:user_id>/', admin_views.admin_user_detail, name='admin_user_detail'),
    path('admin-panel/users/<int:user_id>/edit-balance/', admin_views.admin_edit_balance, name='admin_edit_balance'),
    path('admin-panel/deposits/', admin_views.admin_deposits, name='admin_deposits'),
    path('admin-panel/deposits/<int:dep_id>/action/', admin_views.admin_deposit_action, name='admin_deposit_action'),
    path('admin-panel/withdrawals/', admin_views.admin_withdrawals, name='admin_withdrawals'),
    path('admin-panel/withdrawals/<int:wdr_id>/action/', admin_views.admin_withdrawal_action, name='admin_withdrawal_action'),
    path('admin-panel/investments/', admin_views.admin_investments, name='admin_investments'),
    path('admin-panel/plans/', admin_views.admin_plans, name='admin_plans'),
    path('admin-panel/plans/create/', admin_views.admin_plan_create, name='admin_plan_create'),
    path('admin-panel/plans/<int:plan_id>/edit/', admin_views.admin_plan_edit, name='admin_plan_edit'),
    path('admin-panel/plans/<int:plan_id>/delete/', admin_views.admin_plan_delete, name='admin_plan_delete'),
    path('admin-panel/wallets/', admin_views.admin_wallets, name='admin_wallets'),
    path('admin-panel/wallets/save/', admin_views.admin_wallet_save, name='admin_wallet_save'),
    path('admin-panel/settings/', admin_views.admin_settings, name='admin_settings'),
    path('admin-panel/run-roi/', admin_views.admin_run_roi, name='admin_run_roi'),
    path('admin-panel/notifications/send/', admin_views.admin_send_notification, name='admin_send_notification'),
]
