import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class TrainingGroup(models.Model):
    """
    A named cohort of users (e.g. "Batch A", "Sales Team").

    Named TrainingGroup rather than Group to avoid clashing with Django's
    built-in auth.Group (permissions groups), which this project does not
    use for session-visibility logic.
    """
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def member_count(self):
        return self.members.count()


class User(AbstractUser):
    """
    Admin-created accounts only. No public sign-up flow exists anywhere
    in this project — accounts are created via Django admin, the
    "create user" view, or bulk Excel import.
    """
    groups_custom = models.ManyToManyField(
        TrainingGroup,
        related_name='members',
        blank=True,
        help_text="Groups this user belongs to. Controls which live sessions they can see.",
    )
    phone_number = models.CharField(
        max_length=20, blank=True,
        help_text="Used for WhatsApp notifications (MSG91), e.g. +230XXXXXXX",
    )
    is_active_account = models.BooleanField(
        default=True,
        help_text="Admin can disable a user without deleting their account/history.",
    )

    # Stamped with a fresh UUID every time the user logs in. The
    # SingleSessionMiddleware compares this against the value stored in
    # the request's session to detect a login that happened elsewhere.
    current_session_token = models.UUIDField(null=True, blank=True, default=None)

    # Plaintext copy of the user's current password, kept ONLY so admins
    # can see it directly in the user list (this project has no
    # self-service password-change flow, so admins are the sole channel
    # for sharing/recovering credentials). This is in addition to, not
    # instead of, Django's normal one-way password hash on `self.password`
    # — actual login authentication still goes through the secure hash.
    # This is a deliberate, explicit product decision for this internal
    # tool; do not carry this pattern into a public-facing project.
    plain_password = models.CharField(max_length=128, blank=True)

    def __str__(self):
        return self.get_full_name() or self.username

    def stamp_new_session(self):
        token = uuid.uuid4()
        self.current_session_token = token
        self.save(update_fields=['current_session_token'])
        return token

    def set_password_and_store_plain(self, raw_password):
        """
        Sets the password the normal secure way (hash used for auth) AND
        keeps a plaintext copy on plain_password for admin visibility.
        Does not save() — caller is responsible for persisting.
        """
        self.set_password(raw_password)
        self.plain_password = raw_password
