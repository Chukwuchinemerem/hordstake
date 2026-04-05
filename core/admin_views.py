from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count
from decimal import Decimal, InvalidOperation

from .models import (
    SiteSettings, InvestmentPlan, UserProfile, Deposit,
    Investment, Withdrawal, ReferralEarning, Notification, CryptoWallet
)
from .utils import create_notification, credit_roi_for_all


def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


admin_required = user_passes_test(is_admin, login_url='/login/')


@login_required
@admin_required
def admin_dashboard(request):
    total_users = UserProfile.objects.count()
    total_deposited = Deposit.objects.filter(status='confirmed').aggregate(s=Sum('amount'))['s'] or 0
    total_withdrawn = Withdrawal.objects.filter(status='approved').aggregate(s=Sum('amount'))['s'] or 0
    total_invested = Investment.objects.filter(status='active').aggregate(s=Sum('amount'))['s'] or 0
    pending_deposits = Deposit.objects.filter(status='pending').count()
    pending_withdrawals = Withdrawal.objects.filter(status='pending').count()
    recent_deposits = Deposit.objects.select_related('user').order_by('-created_at')[:8]
    recent_withdrawals = Withdrawal.objects.select_related('user').order_by('-created_at')[:8]
    active_investments = Investment.objects.filter(status='active').count()
    new_users_today = User.objects.filter(date_joined__date=timezone.now().date()).count()

    return render(request, 'admin_panel/dashboard.html', {
        'total_users': total_users,
        'total_deposited': total_deposited,
        'total_withdrawn': total_withdrawn,
        'total_invested': total_invested,
        'pending_deposits': pending_deposits,
        'pending_withdrawals': pending_withdrawals,
        'recent_deposits': recent_deposits,
        'recent_withdrawals': recent_withdrawals,
        'active_investments': active_investments,
        'new_users_today': new_users_today,
    })


@login_required
@admin_required
def admin_users(request):
    q = request.GET.get('q', '')
    users = UserProfile.objects.select_related('user').order_by('-created_at')
    if q:
        users = users.filter(user__username__icontains=q) | users.filter(user__email__icontains=q)
    return render(request, 'admin_panel/users.html', {'users': users, 'q': q})


@login_required
@admin_required
def admin_user_detail(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    profile = user.profile
    deposits = Deposit.objects.filter(user=user).order_by('-created_at')
    withdrawals = Withdrawal.objects.filter(user=user).order_by('-created_at')
    investments = Investment.objects.filter(user=user).select_related('plan').order_by('-start_date')
    return render(request, 'admin_panel/user_detail.html', {
        'target_user': user,
        'profile': profile,
        'deposits': deposits,
        'withdrawals': withdrawals,
        'investments': investments,
    })


@login_required
@admin_required
def admin_edit_balance(request, user_id):
    if request.method != 'POST':
        return redirect('admin_user_detail', user_id=user_id)
    user = get_object_or_404(User, pk=user_id)
    profile = user.profile
    action = request.POST.get('action')
    try:
        amount = Decimal(request.POST.get('amount', '0'))
    except InvalidOperation:
        messages.error(request, 'Invalid amount.')
        return redirect('admin_user_detail', user_id=user_id)

    if action == 'add':
        profile.balance += amount
        create_notification(user, 'Balance Updated', f'${amount} has been added to your account balance.', 'system')
        messages.success(request, f'Added ${amount} to {user.username}.')
    elif action == 'deduct':
        if profile.balance < amount:
            messages.error(request, 'User has insufficient balance.')
            return redirect('admin_user_detail', user_id=user_id)
        profile.balance -= amount
        create_notification(user, 'Balance Updated', f'${amount} has been deducted from your account balance.', 'system')
        messages.success(request, f'Deducted ${amount} from {user.username}.')
    elif action == 'set':
        profile.balance = amount
        messages.success(request, f'Set {user.username} balance to ${amount}.')
    profile.save()
    return redirect('admin_user_detail', user_id=user_id)


@login_required
@admin_required
def admin_deposits(request):
    status_filter = request.GET.get('status', 'all')
    deposits = Deposit.objects.select_related('user').order_by('-created_at')
    if status_filter != 'all':
        deposits = deposits.filter(status=status_filter)
    return render(request, 'admin_panel/deposits.html', {
        'deposits': deposits,
        'status_filter': status_filter,
    })


@login_required
@admin_required
def admin_deposit_action(request, dep_id):
    if request.method != 'POST':
        return redirect('admin_deposits')
    deposit = get_object_or_404(Deposit, pk=dep_id)
    action = request.POST.get('action')
    note = request.POST.get('note', '')

    if action == 'confirm' and deposit.status == 'pending':
        deposit.status = 'confirmed'
        deposit.admin_note = note
        deposit.confirmed_at = timezone.now()
        deposit.save()

        profile = deposit.user.profile
        profile.balance += deposit.amount
        profile.total_deposited += deposit.amount
        profile.save()

        # Referral bonus
        if profile.referred_by:
            settings = SiteSettings.get_settings()
            bonus = deposit.amount * settings.referral_bonus_percent / 100
            ref_profile = profile.referred_by.profile
            ref_profile.balance += bonus
            ref_profile.referral_earnings += bonus
            ref_profile.save()
            ReferralEarning.objects.create(
                referrer=profile.referred_by,
                referred=deposit.user,
                amount=bonus,
                from_deposit=deposit,
            )
            create_notification(profile.referred_by, 'Referral Bonus!',
                                f'You earned ${bonus} referral bonus from {deposit.user.username}\'s deposit.',
                                'referral')

        create_notification(deposit.user, 'Deposit Confirmed',
                            f'Your deposit of ${deposit.amount} has been confirmed and added to your balance.',
                            'deposit')
        messages.success(request, f'Deposit confirmed. ${deposit.amount} added to {deposit.user.username}.')

    elif action == 'reject' and deposit.status == 'pending':
        deposit.status = 'rejected'
        deposit.admin_note = note
        deposit.save()
        create_notification(deposit.user, 'Deposit Rejected',
                            f'Your deposit of ${deposit.amount} was rejected. Reason: {note}',
                            'deposit')
        messages.warning(request, 'Deposit rejected.')

    return redirect('admin_deposits')


@login_required
@admin_required
def admin_withdrawals(request):
    status_filter = request.GET.get('status', 'all')
    withdrawals = Withdrawal.objects.select_related('user').order_by('-created_at')
    if status_filter != 'all':
        withdrawals = withdrawals.filter(status=status_filter)
    return render(request, 'admin_panel/withdrawals.html', {
        'withdrawals': withdrawals,
        'status_filter': status_filter,
    })


@login_required
@admin_required
def admin_withdrawal_action(request, wdr_id):
    if request.method != 'POST':
        return redirect('admin_withdrawals')
    withdrawal = get_object_or_404(Withdrawal, pk=wdr_id)
    action = request.POST.get('action')
    note = request.POST.get('note', '')
    txn_hash = request.POST.get('txn_hash', '')

    if action == 'approve' and withdrawal.status == 'pending':
        withdrawal.status = 'approved'
        withdrawal.admin_note = note
        withdrawal.txn_hash = txn_hash
        withdrawal.processed_at = timezone.now()
        withdrawal.save()
        profile = withdrawal.user.profile
        profile.total_withdrawn += withdrawal.amount
        profile.save()
        create_notification(withdrawal.user, 'Withdrawal Approved',
                            f'Your withdrawal of ${withdrawal.amount} has been approved and processed.',
                            'withdrawal')
        messages.success(request, 'Withdrawal approved.')

    elif action == 'reject' and withdrawal.status == 'pending':
        withdrawal.status = 'rejected'
        withdrawal.admin_note = note
        withdrawal.processed_at = timezone.now()
        withdrawal.save()
        # Refund
        profile = withdrawal.user.profile
        profile.balance += withdrawal.amount
        profile.save()
        create_notification(withdrawal.user, 'Withdrawal Rejected',
                            f'Your withdrawal of ${withdrawal.amount} was rejected. ${withdrawal.amount} has been refunded. Reason: {note}',
                            'withdrawal')
        messages.warning(request, 'Withdrawal rejected and amount refunded.')

    return redirect('admin_withdrawals')


@login_required
@admin_required
def admin_investments(request):
    investments = Investment.objects.select_related('user', 'plan').order_by('-start_date')
    return render(request, 'admin_panel/investments.html', {'investments': investments})


@login_required
@admin_required
def admin_plans(request):
    plans = InvestmentPlan.objects.all().order_by('order')
    return render(request, 'admin_panel/plans.html', {'plans': plans})


@login_required
@admin_required
def admin_plan_create(request):
    if request.method == 'POST':
        try:
            plan = InvestmentPlan.objects.create(
                name=request.POST['name'],
                slug=request.POST['slug'],
                icon=request.POST.get('icon', '💰'),
                color=request.POST.get('color', 'gold'),
                description=request.POST.get('description', ''),
                daily_roi=Decimal(request.POST['daily_roi']),
                duration_days=int(request.POST['duration_days']),
                min_amount=Decimal(request.POST['min_amount']),
                max_amount=Decimal(request.POST['max_amount']),
                is_active=request.POST.get('is_active') == 'on',
                is_featured=request.POST.get('is_featured') == 'on',
                order=int(request.POST.get('order', 0)),
            )
            messages.success(request, f'Plan "{plan.name}" created.')
            return redirect('admin_plans')
        except Exception as e:
            messages.error(request, f'Error: {e}')
    return render(request, 'admin_panel/plan_form.html', {'plan': None})


@login_required
@admin_required
def admin_plan_edit(request, plan_id):
    plan = get_object_or_404(InvestmentPlan, pk=plan_id)
    if request.method == 'POST':
        try:
            plan.name = request.POST['name']
            plan.slug = request.POST['slug']
            plan.icon = request.POST.get('icon', plan.icon)
            plan.color = request.POST.get('color', plan.color)
            plan.description = request.POST.get('description', '')
            plan.daily_roi = Decimal(request.POST['daily_roi'])
            plan.duration_days = int(request.POST['duration_days'])
            plan.min_amount = Decimal(request.POST['min_amount'])
            plan.max_amount = Decimal(request.POST['max_amount'])
            plan.is_active = request.POST.get('is_active') == 'on'
            plan.is_featured = request.POST.get('is_featured') == 'on'
            plan.order = int(request.POST.get('order', plan.order))
            plan.save()
            messages.success(request, f'Plan "{plan.name}" updated.')
            return redirect('admin_plans')
        except Exception as e:
            messages.error(request, f'Error: {e}')
    return render(request, 'admin_panel/plan_form.html', {'plan': plan})


@login_required
@admin_required
def admin_plan_delete(request, plan_id):
    plan = get_object_or_404(InvestmentPlan, pk=plan_id)
    if request.method == 'POST':
        plan.is_active = False
        plan.save()
        messages.success(request, 'Plan deactivated.')
    return redirect('admin_plans')


@login_required
@admin_required
def admin_wallets(request):
    coin_config = [
        {"coin": "BTC",        "label": "Bitcoin (BTC)",   "network": "Bitcoin Network"},
        {"coin": "ETH",        "label": "Ethereum (ETH)",  "network": "Ethereum ERC20"},
        {"coin": "TON",        "label": "Toncoin (TON)",   "network": "TON Network"},
        {"coin": "USDT_TRC20", "label": "USDT TRC20",      "network": "Tron TRC20 Network"},
    ]
    wallet_map = {w.coin: w for w in CryptoWallet.objects.all()}
    coins = []
    for c in coin_config:
        c["wallet"] = wallet_map.get(c["coin"])
        coins.append(c)
    return render(request, "admin_panel/wallets.html", {"coins": coins})


@login_required
@admin_required
def admin_wallet_save(request):
    if request.method != 'POST':
        return redirect('admin_wallets')
    coin = request.POST.get('coin')
    address = request.POST.get('address', '').strip()
    network = request.POST.get('network', '').strip()
    is_active = request.POST.get('is_active') == 'on'
    wallet, created = CryptoWallet.objects.get_or_create(coin=coin)
    wallet.address = address
    wallet.network = network
    wallet.is_active = is_active
    if request.FILES.get('qr_code'):
        wallet.qr_code = request.FILES['qr_code']
    wallet.save()
    messages.success(request, f'{coin} wallet {"created" if created else "updated"}.')
    return redirect('admin_wallets')


@login_required
@admin_required
def admin_settings(request):
    settings = SiteSettings.get_settings()
    if request.method == 'POST':
        settings.site_name = request.POST.get('site_name', settings.site_name)
        settings.site_tagline = request.POST.get('site_tagline', settings.site_tagline)
        settings.support_email = request.POST.get('support_email', settings.support_email)
        settings.support_telegram = request.POST.get('support_telegram', '')
        settings.support_whatsapp = request.POST.get('support_whatsapp', '')
        settings.hero_title = request.POST.get('hero_title', settings.hero_title)
        settings.hero_subtitle = request.POST.get('hero_subtitle', settings.hero_subtitle)
        try:
            settings.minimum_deposit = Decimal(request.POST.get('minimum_deposit', settings.minimum_deposit))
            settings.minimum_withdrawal = Decimal(request.POST.get('minimum_withdrawal', settings.minimum_withdrawal))
            settings.referral_bonus_percent = Decimal(request.POST.get('referral_bonus_percent', settings.referral_bonus_percent))
        except InvalidOperation:
            messages.error(request, 'Invalid numeric values.')
            return render(request, 'admin_panel/settings.html', {'settings': settings})
        settings.maintenance_mode = request.POST.get('maintenance_mode') == 'on'
        settings.save()
        messages.success(request, 'Settings saved successfully.')
        return redirect('admin_settings')
    return render(request, 'admin_panel/settings.html', {'settings': settings})


@login_required
@admin_required
def admin_run_roi(request):
    if request.method == 'POST':
        count, total = credit_roi_for_all()
        messages.success(request, f'ROI credited to {count} investments. Total: ${total:.2f}')
    return redirect('admin_dashboard')


@login_required
@admin_required
def admin_send_notification(request):
    if request.method == 'POST':
        target = request.POST.get('target', 'all')
        title = request.POST.get('title', '')
        msg = request.POST.get('message', '')
        if target == 'all':
            for user in User.objects.filter(is_active=True, is_staff=False):
                create_notification(user, title, msg, 'system')
            messages.success(request, 'Notification sent to all users.')
        else:
            try:
                user = User.objects.get(pk=int(target))
                create_notification(user, title, msg, 'system')
                messages.success(request, f'Notification sent to {user.username}.')
            except User.DoesNotExist:
                messages.error(request, 'User not found.')
    return redirect('admin_dashboard')
