from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .bulk_import import import_users_from_excel
from .forms import (
    AdminUserCreateForm, AdminUserEditForm, BulkImportForm,
    LoginForm, TrainingGroupForm, generate_temp_password,
)
from .middleware import SESSION_TOKEN_KEY
from .models import TrainingGroup, User
from .notifications import send_login_credentials, send_password_reset_notification


def is_admin(user):
    return user.is_authenticated and user.is_staff


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

def login_view(request):
    if request.user.is_authenticated:
        return redirect('training:dashboard')

    form = LoginForm(request, data=request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()

            if not user.is_active_account:
                messages.error(request, "Your account has been disabled. Contact your administrator.")
                return render(request, 'accounts/login.html', {'form': form})

            auth_login(request, user)

            # Single active login: stamp a fresh token on the user record
            # and mirror it into this session. Any other session carrying
            # the old token gets force-logged-out by SingleSessionMiddleware.
            token = user.stamp_new_session()
            request.session[SESSION_TOKEN_KEY] = str(token)

            return redirect('training:dashboard')
    return render(request, 'accounts/login.html', {'form': form})


@login_required
def logout_view(request):
    auth_logout(request)
    return redirect('accounts:login')


# ---------------------------------------------------------------------------
# Admin: Groups
# ---------------------------------------------------------------------------

@user_passes_test(is_admin)
def group_list_view(request):
    groups = TrainingGroup.objects.all()
    return render(request, 'accounts/group_list.html', {'groups': groups})


@user_passes_test(is_admin)
def group_create_view(request):
    form = TrainingGroupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Group created.")
        return redirect('accounts:group_list')
    return render(request, 'accounts/group_form.html', {'form': form, 'mode': 'create'})


@user_passes_test(is_admin)
def group_edit_view(request, pk):
    group = get_object_or_404(TrainingGroup, pk=pk)
    form = TrainingGroupForm(request.POST or None, instance=group)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Group updated.")
        return redirect('accounts:group_list')
    return render(request, 'accounts/group_form.html', {'form': form, 'mode': 'edit', 'group': group})


@user_passes_test(is_admin)
def group_delete_view(request, pk):
    group = get_object_or_404(TrainingGroup, pk=pk)
    if request.method == 'POST':
        name = group.name
        group.delete()
        messages.success(request, f'Group "{name}" deleted.')
        return redirect('accounts:group_list')
    return render(request, 'accounts/group_confirm_delete.html', {'group': group})


# ---------------------------------------------------------------------------
# Admin: Users
# ---------------------------------------------------------------------------

@user_passes_test(is_admin)
def user_list_view(request):
    users = User.objects.all().prefetch_related('groups_custom').order_by('username')
    return render(request, 'accounts/user_list.html', {'users': users})


@user_passes_test(is_admin)
def user_create_view(request):
    form = AdminUserCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        send_login_credentials(user, user._raw_password)
        messages.success(
            request,
            f'User "{user.username}" created. Password: {user._raw_password} '
            f'(also visible any time from the Users list, and sent via WhatsApp if a phone number '
            f'was provided and notifications are enabled).'
        )
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'mode': 'create'})


@user_passes_test(is_admin)
def user_edit_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    form = AdminUserEditForm(request.POST or None, instance=user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'User "{user.username}" updated.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'mode': 'edit', 'edited_user': user})


@user_passes_test(is_admin)
def user_toggle_active_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        user.is_active_account = not user.is_active_account
        user.save(update_fields=['is_active_account'])
        state = "enabled" if user.is_active_account else "disabled"
        messages.success(request, f'User "{user.username}" {state}.')
    return redirect('accounts:user_list')


@user_passes_test(is_admin)
def user_reset_password_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        raw_password = generate_temp_password()
        user.set_password_and_store_plain(raw_password)
        user.save(update_fields=['password', 'plain_password'])
        send_password_reset_notification(user, raw_password)
        messages.success(
            request,
            f'Password reset for "{user.username}". New password: {raw_password}'
        )
    return redirect('accounts:user_list')


@user_passes_test(is_admin)
def user_bulk_import_view(request):
    form = BulkImportForm(request.POST or None, request.FILES or None)
    results = None

    if request.method == 'POST' and form.is_valid():
        try:
            results, created_users = import_users_from_excel(request.FILES['excel_file'])
            for user, raw_password in created_users:
                send_login_credentials(user, raw_password)
            created_count = sum(1 for r in results if r.status == 'created')
            messages.success(request, f'Import complete: {created_count} user(s) created.')
        except ValueError as exc:
            messages.error(request, f"Import failed: {exc}")

    return render(request, 'accounts/user_bulk_import.html', {'form': form, 'results': results})
