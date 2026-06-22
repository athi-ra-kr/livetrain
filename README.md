# Live Education Sessions Platform

A private, admin-managed live training and education platform built with
Django, MediaMTX, and WebRTC. Admins create groups, add users to groups,
schedule live sessions, assign each session to one or more groups, and
broadcast straight from their browser. Users log in and only see sessions
assigned to their group(s).

This is a complete, working project — every feature in the original spec
is implemented, including real browser-based WebRTC streaming.

> **Security note:** by explicit product decision, this app stores each
> user's current password in plaintext (`User.plain_password`) in
> addition to Django's normal secure hash, so admins can view any user's
> password directly from the Users list — there's no self-service
> "forgot password" flow, so this is the recovery/sharing mechanism.
> This is appropriate for a private, admin-managed internal tool with a
> small trusted admin group, but means anyone with admin access or
> database access can read every user's password in the clear. Don't
> carry this pattern into a public-facing or higher-stakes project
> without reconsidering it.

## Quick start (local, SQLite)

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser  # this becomes your first admin
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`. Log in with the superuser you just
created. The app uses a bottom tab bar (Sessions / Live Now / Profile)
rather than a top menu — admin tools (Manage Sessions, Users, Groups,
Bulk Import) live inside the **Profile** tab and as quick-access tiles
on the home screen for staff accounts.

### First-time workflow

1. **Profile → Groups** (or the home screen grid) → create a group
   (e.g. "Batch A").
2. **Profile → Users** → create a user, tick the group(s) they belong
   to. A password is generated automatically and shown once on creation
   — you can also view any user's current password at any time from the
   Users list (click the masked password to reveal it), or let WhatsApp
   deliver it automatically once that's configured (see below). There's
   no self-service "change password" flow in this app — password
   management is entirely admin-driven, by design.
3. **Profile → Manage Sessions** → create a session, tick which
   group(s) can see it, set a scheduled time.
4. Click **Go live & broadcast** when it's time to start — this takes
   you straight to the **Broadcast** screen.
5. Pick **Camera** or **Screen share**, click **Start broadcasting**.
   Your browser captures the feed and publishes it live — no OBS, no
   extra software.
6. Assigned users see it under the **Live Now** tab and tap **Join now**
   to watch, chat, and (optionally) raise their hand.

Attendance is tracked automatically (join/leave/duration) and can be
exported as Excel or CSV from **Manage Sessions → Attendance**.

## Enabling real streaming

Out of the box, the video panel shows a placeholder until streaming is
configured — this lets you test the entire rest of the app (auth, groups,
sessions, chat, attendance) without needing a media server running.

To turn on real browser-based WebRTC streaming, see
**[`deploy/STREAMING.md`](deploy/STREAMING.md)** for the full walkthrough:
installing MediaMTX, running it as a systemd service, putting Nginx + TLS
in front of it, and pointing Django at it via two environment variables
(`STREAMING_ENABLED`, `MEDIAMTX_BASE_URL`). You can also test the whole
flow locally first by running MediaMTX on your own machine — that guide
covers both paths.

## Enabling WhatsApp notifications (MSG91)

Login credentials, password resets, and session reminders all send over
WhatsApp via MSG91 once configured. Set these in your `.env`
(see `.env.example`):

```bash
NOTIFICATIONS_ENABLED=True
MSG91_AUTH_KEY=your-msg91-auth-key
MSG91_WHATSAPP_NUMBER=your-msg91-registered-number
```

You'll also need to create and get approval for WhatsApp message
templates in your [MSG91 dashboard](https://control.msg91.com/) first —
WhatsApp's Business API requires pre-approved templates, not free-form
text. The template names used in `accounts/notifications.py`
(`login_credentials`, `password_reset`, `session_reminder`) are
placeholders; rename them to match whatever you name your approved
templates.

Session reminders don't send automatically on their own — run (or
schedule) the management command:

```bash
python manage.py send_session_reminders               # default: 15 min before
python manage.py send_session_reminders --minutes-before 30
```

For production, set this up as a recurring job — `deploy/session-reminders.timer`
and `deploy/session-reminders.service` are ready-to-use systemd timer
units that run it every 5 minutes.

## Project layout

```
config/          settings, root urls
accounts/        custom User model, TrainingGroup, login/session logic,
                 admin user & group management, bulk Excel import,
                 MSG91 WhatsApp notifications
training/        LiveSession, Attendance, dashboard, Live Now, Profile,
                 session room (viewer), broadcast screen (admin, WHIP
                 publish), admin session management, attendance export,
                 streaming URL generation, session reminder command
chat/            ChatMessage, polling send/receive endpoints, moderation
templates/       all HTML templates — base.html (app shell with bottom
                 tab bar) for normal pages, base_fullscreen.html for the
                 immersive session room and broadcast screen
static/css/      design system (single main.css) — glassmorphism
                 surfaces, animated gradient backdrop, hero animation,
                 light/dark tokens
deploy/          MediaMTX config, systemd units, Nginx snippet, and the
                 full streaming setup guide
```

## What's implemented

**Accounts & access**
- Admin-created users only, no public sign-up
- Username/password login, single active login per user (new login on
  another device force-logs-out the old session)
- Enable/disable accounts (takes effect immediately, mid-session)
- Admin-triggered password resets, with the current password viewable
  any time from the Users list (click to reveal) — there's no
  self-service password-change page; password management is entirely
  admin-driven
- Bulk user import via Excel, with per-row results (created/skipped/error)
- Users can belong to multiple groups

**Groups & sessions**
- Unlimited groups, group-based session visibility
- Session scheduling with title, description, banner image
- Upcoming / Live / Completed views, filtered to each user's groups

**Live streaming**
- Real browser-based WebRTC: camera or screen share, no OBS required
- WHIP publish (admin) / WHEP playback (participants) via MediaMTX
- Auto-reconnect on both ends if the connection drops
- Mic level meter and mute control on the broadcaster screen
- No recording, per spec

**Participant experience**
- Can watch video/audio and screen share, send/read chat — cannot see
  participant count, participant list, or use their own camera/mic
- Raise hand (visual toggle; see note below)

**Chat**
- Public chat visible to all participants, admin moderation (delete
  messages), per-session chat enable/disable, lightweight polling

**Attendance & reports**
- Join/leave time tracking, duration calculation, Excel/CSV export

**Notifications**
- WhatsApp via MSG91: login credentials, password resets, session
  reminders (via a schedulable management command)

**Design**
- Bottom tab navigation (no top menu), glassmorphism surfaces, animated
  gradient backdrop, hero animation band, light/dark theme toggle,
  mobile-first throughout

## Known limitations / natural next steps

- **Raise hand** is currently a client-side visual toggle — it's not yet
  broadcast to the admin in real time. Wiring that up needs a proper
  realtime channel; the existing chat polling could carry it, or it's a
  good fit for Django Channels if that gets introduced later.
- **No TURN server** configured by default — fine for most networks, but
  add one (e.g. coturn) if admins/trainees are behind strict corporate
  NATs. See `deploy/STREAMING.md`.
- **No source-switching mid-broadcast** — admin picks camera or screen
  share before going live; switching requires stopping and restarting.
- **WhatsApp templates** need to be created and approved in your MSG91
  dashboard before notifications will actually deliver — the code is
  ready, but the template names in `accounts/notifications.py` are
  placeholders for you to match to your approved templates.

## Deploying to DigitalOcean

1. Provision a droplet, install Python, PostgreSQL, and Nginx.
2. Set `DJANGO_DB_ENGINE=postgres` plus the `DB_*` env vars (see
   `.env.example`).
3. Set `DJANGO_DEBUG=False` and `DJANGO_ALLOWED_HOSTS` to your real domain.
4. `python manage.py collectstatic` and serve `/staticfiles/` via Nginx.
5. Run Django under Gunicorn behind Nginx; Nginx terminates TLS.
6. Follow `deploy/STREAMING.md` to add MediaMTX as a second service
   (its own subdomain, its own Nginx vhost, its own systemd unit) —
   it runs alongside Django, not through it.
7. Set up `deploy/session-reminders.timer` if you want automatic
   WhatsApp reminders before each session.
