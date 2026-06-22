from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.models import TrainingGroup


class LiveSession(models.Model):
    STATUS_UPCOMING = 'upcoming'
    STATUS_LIVE = 'live'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_UPCOMING, 'Upcoming'),
        (STATUS_LIVE, 'Live'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    banner = models.ImageField(upload_to='session_banners/', blank=True, null=True)

    groups = models.ManyToManyField(
        TrainingGroup,
        related_name='live_sessions',
        blank=True,
        help_text="Only members of the selected group(s) can see and join this session.",
    )

    scheduled_at = models.DateTimeField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_UPCOMING)

    chat_enabled = models.BooleanField(default=True)

    # Used later by training/streaming.py to build the MediaMTX/WebRTC
    # player + publisher endpoints. A slug keeps stream paths predictable
    # (e.g. mediamtx path "session-<slug>") without leaking numeric IDs.
    stream_key = models.SlugField(max_length=80, unique=True, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name='created_sessions',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-scheduled_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.stream_key:
            from django.utils.text import slugify
            import uuid
            base = slugify(self.title)[:50] or 'session'
            self.stream_key = f"{base}-{uuid.uuid4().hex[:8]}"
        super().save(*args, **kwargs)

    def is_visible_to(self, user):
        if user.is_staff:
            return True
        if not self.groups.exists():
            return False
        return self.groups.filter(members=user).exists()

    def go_live(self):
        self.status = self.STATUS_LIVE
        self.save(update_fields=['status'])

    def end_session(self):
        self.status = self.STATUS_COMPLETED
        self.save(update_fields=['status'])
        # Close out any attendance records left open (e.g. user closed
        # the tab without the leave-beacon firing).
        for record in self.attendance_records.filter(left_at__isnull=True):
            record.mark_left()


class Attendance(models.Model):
    session = models.ForeignKey(LiveSession, on_delete=models.CASCADE, related_name='attendance_records')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attendance_records')

    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-joined_at']

    def __str__(self):
        return f"{self.user} @ {self.session} ({self.joined_at:%Y-%m-%d %H:%M})"

    def mark_left(self):
        if self.left_at is not None:
            return
        self.left_at = timezone.now()
        self.duration_seconds = int((self.left_at - self.joined_at).total_seconds())
        self.save(update_fields=['left_at', 'duration_seconds'])
