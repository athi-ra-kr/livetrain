from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from accounts.views import is_admin
from chat.models import ChatMessage
from .forms import LiveSessionForm
from .models import Attendance, LiveSession
from .reports import export_attendance_csv, export_attendance_excel
from .streaming import get_player_config, get_publisher_config


def _visible_sessions_for(user):
    if user.is_staff:
        return LiveSession.objects.all()
    return LiveSession.objects.filter(groups__members=user).distinct()


# ---------------------------------------------------------------------------
# Participant-facing
# ---------------------------------------------------------------------------

@login_required
def dashboard_view(request):
    visible_sessions = _visible_sessions_for(request.user)
    view_all = request.GET.get('view')  # 'upcoming' | 'completed' | None

    upcoming_qs = visible_sessions.filter(status=LiveSession.STATUS_UPCOMING).order_by('scheduled_at')
    completed_qs = visible_sessions.filter(status=LiveSession.STATUS_COMPLETED).order_by('-scheduled_at')

    PREVIEW_COUNT = 3

    context = {
        'upcoming_sessions': upcoming_qs if view_all == 'upcoming' else upcoming_qs[:PREVIEW_COUNT],
        'completed_sessions': completed_qs if view_all == 'completed' else completed_qs[:PREVIEW_COUNT],
        'upcoming_total': upcoming_qs.count(),
        'completed_total': completed_qs.count(),
        'view_all': view_all,
    }
    return render(request, 'training/dashboard.html', context)


@login_required
def live_now_view(request):
    visible_sessions = _visible_sessions_for(request.user)
    live_sessions = visible_sessions.filter(status=LiveSession.STATUS_LIVE).order_by('scheduled_at')
    return render(request, 'training/live_now.html', {'live_sessions': live_sessions})


@login_required
def profile_view(request):
    return render(request, 'training/profile.html', {})


@login_required
def session_room_view(request, pk):
    live_session = get_object_or_404(LiveSession, pk=pk)

    if not live_session.is_visible_to(request.user):
        messages.error(request, "You don't have access to that session.")
        return redirect('training:dashboard')

    # Track / resume attendance for this user on this session.
    attendance, _ = Attendance.objects.get_or_create(
        session=live_session, user=request.user, left_at__isnull=True,
        defaults={},
    )

    player_config = get_player_config(live_session)
    chat_messages = live_session.chat_messages.filter(is_deleted=False).select_related('user')[:200]

    context = {
        'live_session': live_session,
        'player_config': player_config,
        'chat_messages': chat_messages,
        'attendance_id': attendance.id,
    }
    return render(request, 'training/session_room.html', context)


@csrf_exempt
@require_POST
def session_leave_view(request, pk):
    """
    Called via navigator.sendBeacon() on page unload to close out the
    attendance record's left_at / duration. sendBeacon cannot attach a
    CSRF header or custom auth, so this view is CSRF-exempt and instead
    relies on the session cookie (same-origin) for identifying the user;
    it does nothing destructive beyond stamping a timestamp on a record
    that already belongs to that session's cookie-holder.

    Best-effort — if the beacon never fires (e.g. browser crash),
    end_session() on the admin side sweeps up any attendance records
    still open when the session is marked completed.
    """
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False}, status=401)

    live_session = get_object_or_404(LiveSession, pk=pk)
    record = Attendance.objects.filter(
        session=live_session, user=request.user, left_at__isnull=True
    ).order_by('-joined_at').first()
    if record:
        record.mark_left()
    return JsonResponse({'ok': True})


# ---------------------------------------------------------------------------
# Admin: session management
# ---------------------------------------------------------------------------

@user_passes_test(is_admin)
def admin_session_list_view(request):
    sessions = LiveSession.objects.all()
    return render(request, 'training/admin_session_list.html', {'sessions': sessions})


@user_passes_test(is_admin)
def admin_session_create_view(request):
    form = LiveSessionForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        live_session = form.save(commit=False)
        live_session.created_by = request.user
        live_session.save()
        form.save_m2m()
        messages.success(request, f'Session "{live_session.title}" created.')
        return redirect('training:admin_session_list')
    return render(request, 'training/admin_session_form.html', {'form': form, 'mode': 'create'})


@user_passes_test(is_admin)
def admin_session_edit_view(request, pk):
    live_session = get_object_or_404(LiveSession, pk=pk)
    form = LiveSessionForm(request.POST or None, request.FILES or None, instance=live_session)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Session "{live_session.title}" updated.')
        return redirect('training:admin_session_list')
    return render(request, 'training/admin_session_form.html',
                  {'form': form, 'mode': 'edit', 'live_session': live_session})


@user_passes_test(is_admin)
@require_POST
def admin_session_go_live_view(request, pk):
    live_session = get_object_or_404(LiveSession, pk=pk)
    live_session.go_live()
    messages.success(request, f'"{live_session.title}" is now live.')
    return redirect('training:admin_broadcast', pk=live_session.pk)


@user_passes_test(is_admin)
def admin_broadcast_view(request, pk):
    """
    The admin's "Go Live" broadcaster screen: captures camera/mic or
    screen share in the browser and WHIP-publishes straight to MediaMTX.
    Separate from session_room_view (the viewer's page) since the admin
    needs publish controls, not a chat-focused viewing layout.
    """
    live_session = get_object_or_404(LiveSession, pk=pk)
    publisher_config = get_publisher_config(live_session)
    return render(request, 'training/admin_broadcast.html', {
        'live_session': live_session,
        'publisher_config': publisher_config,
    })


@user_passes_test(is_admin)
@require_POST
def admin_session_end_view(request, pk):
    live_session = get_object_or_404(LiveSession, pk=pk)
    live_session.end_session()
    messages.success(request, f'"{live_session.title}" marked as completed.')
    return redirect('training:admin_session_list')


@user_passes_test(is_admin)
def admin_session_attendance_view(request, pk):
    live_session = get_object_or_404(LiveSession, pk=pk)
    records = live_session.attendance_records.select_related('user').order_by('-joined_at')
    return render(request, 'training/admin_session_attendance.html',
                  {'live_session': live_session, 'records': records})


@user_passes_test(is_admin)
def admin_session_attendance_export_view(request, pk):
    live_session = get_object_or_404(LiveSession, pk=pk)
    file_format = request.GET.get('format', 'xlsx')
    if file_format == 'csv':
        return export_attendance_csv(live_session)
    return export_attendance_excel(live_session)
