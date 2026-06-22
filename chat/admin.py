from django.contrib import admin

from .models import ChatMessage


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('session', 'user', 'text', 'is_deleted', 'created_at')
    list_filter = ('session', 'is_deleted')
    search_fields = ('text', 'user__username')
