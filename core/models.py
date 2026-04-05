from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
import uuid


class SiteSettings(models.Model):
    site_name = models.CharField(max_length=100, default='Hordstake')
    site_tagline = models.CharField(max_length=200, default='AI-Powered Staking & Investment Platform')
    support_email = models.EmailField(default='support@hordstake.com')
    support_telegram = models.CharField(max_length=100, blank=True)
    support_whatsapp = models.CharField(max_length=50, blank=True)
    minimum_deposit = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('50.00'))
    minimum_withdrawal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('20.00'))
    referral_bonus_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'))
    hero_title = models.CharField(max_length=200, default='STAKE SMARTER WITH INTELLIGENCE')
    hero_subtitle = models.TextField(default='An AI-assisted staking and investment platform—analytics, execution, and support aligned with serious investors.')
    maintenance_mode = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        return self.site_name

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class CryptoWallet(models.Model):
    COIN_CHOICES = [
        ('BTC', 'Bitcoin (BTC)'),
        ('ETH', 'Ethereum (ETH)'),
        ('USDT_TRC20', 'USDT TRC20'),
        ('USDT_ERC20', 'USDT ERC20'),
        ('BNB', 'BNB'),
        ('LTC', 'Litecoin (LTC)'),
        ('XRP', 'Ripple (XRP)'),
    ]
    coin = models.CharField(max_length=20, choices=COIN_CHOICES, unique=True)
    address = models.CharField(max_length=255)
    network = models.CharField(max_length=100, blank=True)
    qr_code = models.ImageField(upload_to='qr_codes/', blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.coin} - {self.address[:20]}..."


class InvestmentPlan(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    color = models.CharField(max_length=20, default='gold')  # for badge color
    icon = models.CharField(max_length=50, default='🥉')
    description = models.TextField(blank=True)
    daily_roi = models.DecimalField(max_digits=5, decimal_places=2, help_text='Daily ROI %')
    duration_days = models.IntegerField(help_text='Plan duration in days')
    min_amount = models.DecimalField(max_digits=12, decimal_places=2)
    max_amount = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order', 'min_amount']

    def __str__(self):
        return self.name

    @property
    def total_roi(self):
        return self.daily_roi * self.duration_days

    @property
    def total_return_percent(self):
        return 100 + float(self.total_roi)


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    referral_code = models.CharField(max_length=20, unique=True)
    referred_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='referrals')
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_deposited = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_withdrawn = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_earned = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    referral_earnings = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    phone = models.CharField(max_length=30, blank=True)
    country = models.CharField(max_length=100, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    kyc_submitted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} Profile"

    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    @property
    def active_investments_count(self):
        return self.user.investments.filter(status='active').count()

    @property
    def pending_withdrawals(self):
        return self.user.withdrawals.filter(status='pending').count()


class Deposit(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('rejected', 'Rejected'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='deposits')
    transaction_id = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    coin = models.CharField(max_length=20)
    wallet_address = models.CharField(max_length=255)
    txn_hash = models.CharField(max_length=255, blank=True)
    proof_image = models.ImageField(upload_to='deposit_proofs/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - ${self.amount} - {self.status}"

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = 'DEP-' + uuid.uuid4().hex[:10].upper()
        super().save(*args, **kwargs)


class Investment(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='investments')
    plan = models.ForeignKey(InvestmentPlan, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    daily_roi = models.DecimalField(max_digits=5, decimal_places=2)
    total_return = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    earned_so_far = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField()
    last_roi_credited = models.DateTimeField(null=True, blank=True)
    transaction_id = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.user.username} - {self.plan.name} - ${self.amount}"

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = 'INV-' + uuid.uuid4().hex[:10].upper()
        if not self.end_date:
            self.end_date = timezone.now() + timezone.timedelta(days=self.plan.duration_days)
        if not self.total_return:
            self.total_return = self.amount * (1 + self.plan.total_roi / 100)
        super().save(*args, **kwargs)

    @property
    def progress_percent(self):
        total = (self.end_date - self.start_date).total_seconds()
        elapsed = (timezone.now() - self.start_date).total_seconds()
        if total <= 0:
            return 100
        return min(100, int((elapsed / total) * 100))

    @property
    def days_remaining(self):
        delta = self.end_date - timezone.now()
        return max(0, delta.days)


class ROITransaction(models.Model):
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name='roi_transactions')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    credited_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ROI {self.amount} for {self.user.username}"


class Withdrawal(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawals')
    transaction_id = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    coin = models.CharField(max_length=20)
    wallet_address = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_note = models.TextField(blank=True)
    txn_hash = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - ${self.amount} - {self.status}"

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = 'WDR-' + uuid.uuid4().hex[:10].upper()
        super().save(*args, **kwargs)


class ReferralEarning(models.Model):
    referrer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referral_earnings_list')
    referred = models.ForeignKey(User, on_delete=models.CASCADE, related_name='triggered_referrals')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    from_deposit = models.ForeignKey(Deposit, on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.referrer.username} earned ${self.amount} from {self.referred.username}"


class Notification(models.Model):
    TYPE_CHOICES = [
        ('deposit', 'Deposit'),
        ('withdrawal', 'Withdrawal'),
        ('investment', 'Investment'),
        ('roi', 'ROI Credit'),
        ('referral', 'Referral'),
        ('system', 'System'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notif_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='system')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.title}"
