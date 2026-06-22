from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from accounts.views import is_admin
from training.models import LiveSession

from .models import ChatMessage


def _serialize(message):
    return {
        'id': message.id,
        'username': message.user.username,
        'display_name': message.user.get_full_name() or message.user.username,
        'text': message.text,
        'created_at': message.created_at.strftime('%I:%M %p'),
        'is_own': False,  # overwritten client-side by comparing username
    }


@login_required
def poll_messages_view(request, pk):
    """
    Lightweight polling endpoint: returns chat messages newer than
    `after_id`. The session room template polls this every few seconds.

    Kept deliberately simple (HTTP polling, not WebSockets) for this
    build. If message volume or latency ever becomes a problem, this is
    the natural place to swap in Django Channels + a WebSocket consumer
    — the wire format (JSON list of messages) wouldn't need to change.
    """
    live_session = get_object_or_404(LiveSession, pk=pk)
    if not live_session.is_visible_to(request.user):
        return JsonResponse({'error': 'forbidden'}, status=403)

    after_id = request.GET.get('after_id', 0)
    messages = live_session.chat_messages.filter(
        is_deleted=False, id__gt=after_id
    ).select_related('user')[:100]

    return JsonResponse({
        'messages': [_serialize(m) for m in messages],
        'chat_enabled': live_session.chat_enabled,
    })


@login_required
@require_POST
def send_message_view(request, pk):
    live_session = get_object_or_404(LiveSession, pk=pk)
    if not live_session.is_visible_to(request.user):
        return JsonResponse({'error': 'forbidden'}, status=403)

    if not live_session.chat_enabled:
        return JsonResponse({'error': 'Chat is disabled for this session.'}, status=403)

    text = request.POST.get('text', '').strip()
    if not text:
        return JsonResponse({'error': 'Message cannot be empty.'}, status=400)
    if len(text) > 1000:
        text = text[:1000]

    message = ChatMessage.objects.create(session=live_session, user=request.user, text=text)
    return JsonResponse({'message': _serialize(message)})


@user_passes_test(is_admin)
@require_POST
def delete_message_view(request, pk, message_id):
    message = get_object_or_404(ChatMessage, pk=message_id, session_id=pk)
    message.soft_delete(by_user=request.user)
    return JsonResponse({'ok': True})


@user_passes_test(is_admin)
@require_POST
def toggle_chat_view(request, pk):
    live_session = get_object_or_404(LiveSession, pk=pk)
    live_session.chat_enabled = not live_session.chat_enabled
    live_session.save(update_fields=['chat_enabled'])
    return JsonResponse({'chat_enabled': live_session.chat_enabled})
