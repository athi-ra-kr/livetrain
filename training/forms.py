from django import forms

from accounts.models import TrainingGroup
from .models import LiveSession


class LiveSessionForm(forms.ModelForm):
    groups = forms.ModelMultipleChoiceField(
        queryset=TrainingGroup.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        help_text="Only members of the selected group(s) will see this session.",
    )
    scheduled_at = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M'],
    )

    class Meta:
        model = LiveSession
        fields = ['title', 'description', 'banner', 'groups', 'scheduled_at', 'chat_enabled']
