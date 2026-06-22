from django.contrib import admin

from .models import Attendance, LiveSession


@admin.register(LiveSession)
class LiveSessionAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'scheduled_at', 'chat_enabled', 'created_by')
    list_filter = ('status', 'groups')
    filter_horizontal = ('groups',)
    readonly_fields = ('stream_key', 'created_at')


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('session', 'user', 'joined_at', 'left_at', 'duration_seconds')
    list_filter = ('session',)
