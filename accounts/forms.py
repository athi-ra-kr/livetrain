import secrets
import string

from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import TrainingGroup, User


def generate_temp_password(length=10):
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'autofocus': True, 'placeholder': 'Username'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Password'})
    )


class AdminUserCreateForm(forms.ModelForm):
    groups_custom = forms.ModelMultipleChoiceField(
        queryset=TrainingGroup.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = User
        fields = [
            'username', 'first_name', 'last_name', 'email',
            'phone_number', 'groups_custom', 'is_active_account',
        ]

    def save(self, commit=True):
        user = super().save(commit=False)
        raw_password = generate_temp_password()
        user.set_password_and_store_plain(raw_password)
        if commit:
            user.save()
            self.save_m2m()
        # Stashed on the instance (not persisted separately) so the
        # calling view can send it via WhatsApp / show it once to the admin.
        user._raw_password = raw_password
        return user


class AdminUserEditForm(forms.ModelForm):
    groups_custom = forms.ModelMultipleChoiceField(
        queryset=TrainingGroup.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = User
        fields = [
            'username', 'first_name', 'last_name', 'email',
            'phone_number', 'groups_custom', 'is_active_account',
        ]


class TrainingGroupForm(forms.ModelForm):
    class Meta:
        model = TrainingGroup
        fields = ['name', 'description']


class BulkImportForm(forms.Form):
    excel_file = forms.FileField(
        label="Excel file (.xlsx)",
        help_text="Columns required: username, first_name, last_name, email, phone_number, group_names "
                   "(comma-separated group names, must already exist).",
    )
