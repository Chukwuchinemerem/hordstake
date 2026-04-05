from django.utils import timezone
from decimal import Decimal
from .models import Investment, ROITransaction, Notification, UserProfile


def create_notification(user, title, message, notif_type='system'):
    Notification.objects.create(
        user=user,
        title=title,
        message=message,
        notif_type=notif_type,
    )


def credit_roi_for_all():
    """
    Credit daily ROI to all active investments.
    Call this via admin panel or a cron job / Celery task.
    Returns (count, total_amount_credited).
    """
    now = timezone.now()
    active = Investment.objects.filter(status='active', end_date__gt=now).select_related('user', 'plan')
    count = 0
    total = Decimal('0')

    for inv in active:
        # Check if ROI already credited today
        last = inv.last_roi_credited
        if last and last.date() == now.date():
            continue

        daily_amount = inv.amount * inv.daily_roi / 100
        profile = inv.user.profile
        profile.balance += daily_amount
        profile.total_earned += daily_amount
        profile.save()

        inv.earned_so_far += daily_amount
        inv.last_roi_credited = now
        # Check if investment is complete
        if inv.earned_so_far >= (inv.total_return - inv.amount):
            inv.status = 'completed'
            create_notification(inv.user, 'Investment Completed! 🎉',
                                f'Your {inv.plan.name} investment of ${inv.amount} has completed. '
                                f'Total earned: ${inv.earned_so_far:.2f}',
                                'investment')
        inv.save()

        ROITransaction.objects.create(
            investment=inv,
            user=inv.user,
            amount=daily_amount,
        )
        create_notification(inv.user, 'Daily ROI Credited',
                            f'${daily_amount:.2f} daily ROI from your {inv.plan.name} plan has been added to your balance.',
                            'roi')
        count += 1
        total += daily_amount

    return count, total
