from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import TrainingGroup, User


@admin.register(TrainingGroup)
class TrainingGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'member_count', 'created_at')
    search_fields = ('name',)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'email', 'is_active_account', 'is_staff')
    list_filter = ('is_active_account', 'is_staff', 'groups_custom')
    filter_horizontal = ('groups_custom', 'groups', 'user_permissions')

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Live Training Platform', {
            'fields': ('groups_custom', 'phone_number', 'is_active_account',
                       'current_session_token', 'plain_password'),
        }),
    )
    readonly_fields = ('current_session_token',)
