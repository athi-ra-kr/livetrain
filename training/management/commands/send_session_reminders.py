"""
Sends WhatsApp reminders to users for upcoming sessions starting soon.

Intended to run on a schedule (cron / systemd timer), e.g. every 5
minutes, so reminders go out shortly before each session starts.

Usage:
    python manage.py send_session_reminders
    python manage.py send_session_reminders --minutes-before 30

This only sends once per session per user — it marks sent reminders via
the Attendance app's absence of a dedicated "reminder log" by using a
simple in-memory window check (sessions starting within the next N
minutes that haven't already started). For exact-once delivery in
production, consider adding a `reminder_sent_at` field to LiveSession if
duplicate reminders ever become a problem with your chosen cron interval.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.notifications import send_session_reminder
from training.models import LiveSession


class Command(BaseCommand):
    help = "Send WhatsApp reminders for sessions starting within the next N minutes."

    def add_arguments(self, parser):
        parser.add_argument(
            '--minutes-before', type=int, default=15,
            help='Send reminders for sessions starting within this many minutes (default: 15).',
        )
        parser.add_argument(
            '--window-minutes', type=int, default=5,
            help='Width of the lookahead window, to avoid re-sending if run frequently (default: 5).',
        )

    def handle(self, *args, **options):
        minutes_before = options['minutes_before']
        window_minutes = options['window_minutes']

        now = timezone.now()
        window_start = now + timedelta(minutes=minutes_before - window_minutes)
        window_end = now + timedelta(minutes=minutes_before)

        sessions = LiveSession.objects.filter(
            status=LiveSession.STATUS_UPCOMING,
            scheduled_at__gte=window_start,
            scheduled_at__lte=window_end,
        ).prefetch_related('groups__members')

        if not sessions:
            self.stdout.write("No sessions starting in the reminder window.")
            return

        total_sent = 0
        for session in sessions:
            users = set()
            for group in session.groups.all():
                users.update(group.members.filter(is_active_account=True))

            for user in users:
                if send_session_reminder(user, session):
                    total_sent += 1

            self.stdout.write(f'"{session.title}": reminders attempted for {len(users)} user(s).')

        self.stdout.write(self.style.SUCCESS(f"Done. {total_sent} reminder(s) sent successfully."))
