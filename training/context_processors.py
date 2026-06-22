"""
Adds `has_live_sessions` to every template's context, so the bottom tab
bar can show a live-pulse indicator on the "Live Now" tab regardless of
which page is currently rendered.
"""

from .models import LiveSession


def live_sessions_flag(request):
    if not request.user.is_authenticated:
        return {}

    if request.user.is_staff:
        qs = LiveSession.objects.filter(status=LiveSession.STATUS_LIVE)
    else:
        qs = LiveSession.objects.filter(
            status=LiveSession.STATUS_LIVE, groups__members=request.user
        )

    return {'has_live_sessions': qs.exists()}
