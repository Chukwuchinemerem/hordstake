from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum
from decimal import Decimal, InvalidOperation
import uuid

from .models import (
    SiteSettings, InvestmentPlan, UserProfile, Deposit,
    Investment, Withdrawal, ReferralEarning, Notification, CryptoWallet
)
from .utils import create_notification


# ═══════════════════════════════════════
#  PUBLIC PAGES
# ═══════════════════════════════════════

def home(request):
    plans = InvestmentPlan.objects.filter(is_active=True).order_by('order')
    settings = SiteSettings.get_settings()
    total_users = UserProfile.objects.count()
    total_paid = Withdrawal.objects.filter(status='approved').aggregate(s=Sum('amount'))['s'] or 0
    return render(request, 'core/home.html', {
        'plans': plans,
        'settings': settings,
        'total_users': total_users,
        'total_paid': total_paid,
    })


def about(request):
    return render(request, 'core/about.html')


def plans_page(request):
    plans = InvestmentPlan.objects.filter(is_active=True).order_by('order')
    return render(request, 'core/plans.html', {'plans': plans})


def contact(request):
    if request.method == 'POST':
        messages.success(request, 'Your message has been sent. We will get back to you shortly.')
    return render(request, 'core/contact.html')


# ═══════════════════════════════════════
#  AUTH
# ═══════════════════════════════════════

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    ref_code = request.GET.get('ref', '')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')
        referral = request.POST.get('referral_code', '').strip()

        if not username or not email or not password:
            messages.error(request, 'All fields are required.')
            return render(request, 'registration/register.html', {'ref_code': ref_code})
        if password != password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'registration/register.html', {'ref_code': ref_code})
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
            return render(request, 'registration/register.html', {'ref_code': ref_code})
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'registration/register.html', {'ref_code': ref_code})

        user = User.objects.create_user(username=username, email=email, password=password)
        referred_by = None
        if referral:
            try:
                ref_profile = UserProfile.objects.get(referral_code=referral.upper())
                referred_by = ref_profile.user
            except UserProfile.DoesNotExist:
                pass

        UserProfile.objects.create(user=user, referred_by=referred_by)
        login(request, user)
        messages.success(request, f'Welcome to Hordstake, {username}!')
        return redirect('dashboard')

    return render(request, 'registration/register.html', {'ref_code': ref_code})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            next_url = request.GET.get('next', 'dashboard')
            return redirect(next_url)
        messages.error(request, 'Invalid username or password.')
    return render(request, 'registration/login.html')


def logout_view(request):
    logout(request)
    return redirect('home')


# ═══════════════════════════════════════
#  USER DASHBOARD
# ═══════════════════════════════════════

@login_required
def dashboard(request):
    # Ensure user has a profile
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    active_investments = Investment.objects.filter(user=request.user, status='active').select_related('plan')
    recent_deposits = Deposit.objects.filter(user=request.user)[:5]
    recent_withdrawals = Withdrawal.objects.filter(user=request.user)[:5]
    unread_notifications = Notification.objects.filter(user=request.user, is_read=False).count()
    total_invested = Investment.objects.filter(user=request.user).aggregate(s=Sum('amount'))['s'] or Decimal('0')

    return render(request, 'dashboard/dashboard.html', {
        'profile': profile,
        'active_investments': active_investments,
        'recent_deposits': recent_deposits,
        'recent_withdrawals': recent_withdrawals,
        'unread_notifications': unread_notifications,
        'total_invested': total_invested,
    })


@login_required
def deposit_view(request):
    wallets = CryptoWallet.objects.filter(is_active=True)
    settings = SiteSettings.get_settings()
    return render(request, 'dashboard/deposit.html', {
        'wallets': wallets,
        'settings': settings,
    })


@login_required
def deposit_submit(request):
    if request.method != 'POST':
        return redirect('deposit')
    amount_str = request.POST.get('amount', '0')
    coin = request.POST.get('coin', '')
    txn_hash = request.POST.get('txn_hash', '')

    try:
        amount = Decimal(amount_str)
    except InvalidOperation:
        messages.error(request, 'Invalid amount.')
        return redirect('deposit')

    settings = SiteSettings.get_settings()
    if amount < settings.minimum_deposit:
        messages.error(request, f'Minimum deposit is ${settings.minimum_deposit}.')
        return redirect('deposit')

    try:
        wallet = CryptoWallet.objects.get(coin=coin, is_active=True)
    except CryptoWallet.DoesNotExist:
        messages.error(request, 'Invalid wallet selected.')
        return redirect('deposit')

    proof = request.FILES.get('proof_image')
    deposit = Deposit.objects.create(
        user=request.user,
        amount=amount,
        coin=coin,
        wallet_address=wallet.address,
        txn_hash=txn_hash,
        proof_image=proof,
        status='pending',
    )
    create_notification(request.user, 'Deposit Submitted',
                        f'Your deposit of ${amount} via {coin} has been submitted and is pending confirmation.',
                        'deposit')
    messages.success(request, 'Deposit submitted! It will be confirmed within 24 hours.')
    return redirect('dashboard')


@login_required
def invest_view(request):
    plans = InvestmentPlan.objects.filter(is_active=True).order_by('order')
    profile = request.user.profile
    return render(request, 'dashboard/invest.html', {
        'plans': plans,
        'profile': profile,
    })


@login_required
def invest_plan(request, plan_id):
    plan = get_object_or_404(InvestmentPlan, id=plan_id, is_active=True)
    profile = request.user.profile
    if request.method == 'POST':
        amount_str = request.POST.get('amount', '0')
        try:
            amount = Decimal(amount_str)
        except InvalidOperation:
            messages.error(request, 'Invalid amount.')
            return redirect('invest')

        if amount < plan.min_amount:
            messages.error(request, f'Minimum for {plan.name} is ${plan.min_amount}.')
            return redirect('invest')
        if amount > plan.max_amount:
            messages.error(request, f'Maximum for {plan.name} is ${plan.max_amount}.')
            return redirect('invest')
        if profile.balance < amount:
            messages.error(request, 'Insufficient balance. Please deposit first.')
            return redirect('deposit')

        profile.balance -= amount
        profile.save()

        investment = Investment.objects.create(
            user=request.user,
            plan=plan,
            amount=amount,
            daily_roi=plan.daily_roi,
            end_date=timezone.now() + timezone.timedelta(days=plan.duration_days),
            total_return=amount * (1 + plan.total_roi / 100),
        )
        create_notification(request.user, 'Investment Activated',
                            f'Your {plan.name} investment of ${amount} is now active. Daily ROI: {plan.daily_roi}%.',
                            'investment')
        messages.success(request, f'{plan.name} investment activated successfully!')
        return redirect('dashboard')

    return render(request, 'dashboard/invest_plan.html', {
        'plan': plan,
        'profile': profile,
    })


@login_required
def withdraw_view(request):
    profile = request.user.profile
    settings = SiteSettings.get_settings()
    pending = Withdrawal.objects.filter(user=request.user, status='pending').count()
    return render(request, 'dashboard/withdraw.html', {
        'profile': profile,
        'settings': settings,
        'pending_count': pending,
    })


@login_required
def withdraw_submit(request):
    if request.method != 'POST':
        return redirect('withdraw')

    profile = request.user.profile
    settings = SiteSettings.get_settings()
    amount_str = request.POST.get('amount', '0')
    coin = request.POST.get('coin', '')
    wallet_address = request.POST.get('wallet_address', '').strip()

    try:
        amount = Decimal(amount_str)
    except InvalidOperation:
        messages.error(request, 'Invalid amount.')
        return redirect('withdraw')

    if amount < settings.minimum_withdrawal:
        messages.error(request, f'Minimum withdrawal is ${settings.minimum_withdrawal}.')
        return redirect('withdraw')
    if profile.balance < amount:
        messages.error(request, 'Insufficient balance.')
        return redirect('withdraw')
    if not wallet_address:
        messages.error(request, 'Wallet address is required.')
        return redirect('withdraw')

    profile.balance -= amount
    profile.save()

    Withdrawal.objects.create(
        user=request.user,
        amount=amount,
        coin=coin,
        wallet_address=wallet_address,
        status='pending',
    )
    create_notification(request.user, 'Withdrawal Requested',
                        f'Your withdrawal of ${amount} via {coin} is pending admin approval.',
                        'withdrawal')
    messages.success(request, 'Withdrawal request submitted! Processing within 24 hours.')
    return redirect('dashboard')


@login_required
def transactions_view(request):
    deposits = Deposit.objects.filter(user=request.user)
    withdrawals = Withdrawal.objects.filter(user=request.user)
    investments = Investment.objects.filter(user=request.user).select_related('plan')
    return render(request, 'dashboard/transactions.html', {
        'deposits': deposits,
        'withdrawals': withdrawals,
        'investments': investments,
    })


@login_required
def referrals_view(request):
    profile = request.user.profile
    referred_users = User.objects.filter(profile__referred_by=request.user).select_related('profile')
    earnings = ReferralEarning.objects.filter(referrer=request.user).order_by('-created_at')
    settings = SiteSettings.get_settings()
    base_url = request.build_absolute_uri('/register/')
    referral_link = f"{base_url}?ref={profile.referral_code}"
    return render(request, 'dashboard/referrals.html', {
        'profile': profile,
        'referred_users': referred_users,
        'earnings': earnings,
        'settings': settings,
        'referral_link': referral_link,
    })


@login_required
def profile_view(request):
    profile = request.user.profile
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.email = request.POST.get('email', user.email)
        user.save()
        profile.phone = request.POST.get('phone', '')
        profile.country = request.POST.get('country', '')
        if request.FILES.get('avatar'):
            profile.avatar = request.FILES['avatar']
        profile.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
    return render(request, 'dashboard/profile.html', {'profile': profile})


@login_required
def notifications_view(request):
    notifs = Notification.objects.filter(user=request.user)
    notifs.filter(is_read=False).update(is_read=True)
    return render(request, 'dashboard/notifications.html', {'notifications': notifs})


@login_required
def mark_notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.is_read = True
    notif.save()
    return redirect('notifications')
