from .models import SiteSettings, Notification


def site_settings(request):
    settings = SiteSettings.get_settings()
    unread = 0
    if request.user.is_authenticated:
        unread = Notification.objects.filter(user=request.user, is_read=False).count()
    return {
        'site_settings': settings,
        'unread_notifications': unread,
    }
