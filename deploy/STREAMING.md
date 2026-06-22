# Enabling Live Streaming (MediaMTX + WebRTC)

This is the piece that turns the placeholder video panel into a real
broadcast. It's deliberately separate from the Django app — MediaMTX is
its own process, and Django just hands out URLs to it.

## How it works

- The **admin** opens a session's **Broadcast** screen, picks camera or
  screen share, and clicks **Start broadcasting**. Their browser captures
  the camera/mic (or screen) and publishes it straight to MediaMTX using
  **WHIP** (WebRTC-HTTP Ingestion Protocol) — a plain HTTPS POST carrying
  an SDP offer, no plugins, no OBS required.
- **Participants** open the session room, and their browser connects to
  MediaMTX using **WHEP** (WebRTC-HTTP Egress Protocol) — same idea in
  reverse, pulling the stream down.
- Django's only job is generating each session's unique `stream_key`
  (already done — see `LiveSession.save()`) and building the WHIP/WHEP
  URLs from it. Django never touches the actual video/audio.

```
   Admin's browser                    Participant's browser
        │  WHIP (publish)                   │  WHEP (watch)
        ▼                                   ▼
   ┌─────────────────────────────────────────────┐
   │              MediaMTX (port 8889)             │
   │         reverse-proxied by Nginx + TLS        │
   └─────────────────────────────────────────────┘
                       ▲
                       │ Django just generates the URLs above —
                       │ it doesn't sit in the media path at all.
                  Django app
```

## Setup steps (on your DigitalOcean droplet)

### 1. Install MediaMTX

```bash
# Check https://github.com/bluenviron/mediamtx/releases for the latest
# version and correct architecture (amd64 for most droplets).
wget https://github.com/bluenviron/mediamtx/releases/latest/download/mediamtx_linux_amd64.tar.gz
sudo mkdir -p /opt/mediamtx
sudo tar -xzf mediamtx_linux_amd64.tar.gz -C /opt/mediamtx
```

Copy `deploy/mediamtx.yml` from this project to `/opt/mediamtx/mediamtx.yml`.

### 2. Run it as a service

```bash
sudo useradd -r -s /usr/sbin/nologin mediamtx
sudo chown -R mediamtx:mediamtx /opt/mediamtx

sudo cp deploy/mediamtx.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mediamtx
sudo systemctl status mediamtx   # should say "active (running)"
```

### 3. Put Nginx + TLS in front of it

Use a separate subdomain for streaming (e.g. `stream.yourdomain.com`) so
it's independent from the main Django app's domain/vhost.

```bash
sudo certbot --nginx -d stream.yourdomain.com
sudo cp deploy/nginx-streaming.conf /etc/nginx/sites-available/stream.yourdomain.com
sudo ln -s /etc/nginx/sites-available/stream.yourdomain.com /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### 4. Open the firewall for WebRTC media

The WHIP/WHEP *signaling* goes through Nginx on 80/443, but the actual
audio/video packets flow directly between browsers and MediaMTX over UDP.
Check your installed MediaMTX version's docs for its exact ICE/SRTP port
range and allow it through `ufw`/DigitalOcean's firewall, e.g.:

```bash
sudo ufw allow 8189/udp   # adjust to match your MediaMTX version
```

### 5. Point Django at it

In your `.env` (see `.env.example`):

```bash
STREAMING_ENABLED=True
MEDIAMTX_BASE_URL=https://stream.yourdomain.com
```

Restart Django (`sudo systemctl restart gunicorn` or however you're
running it). That's it — `training/streaming.py` will now generate real
WHIP/WHEP URLs instead of falling back to the placeholder, and:

- The session room's video panel will attempt a WHEP connection
  automatically, retrying every 5 seconds until the admin starts
  broadcasting.
- Each session's **Broadcast** screen (reachable via "Go live & broadcast"
  on Manage Sessions) will let the admin actually start publishing.

## Testing it without a real droplet yet

You can run MediaMTX locally on your own machine to test the full flow
before deploying:

```bash
./mediamtx deploy/mediamtx.yml
```

Then in your local `.env`:
```bash
STREAMING_ENABLED=True
MEDIAMTX_BASE_URL=http://localhost:8889
```

Modern browsers require HTTPS for camera/mic access *except* on
`localhost`, so this works for local testing without needing a
certificate — but you'll need the real Nginx+TLS setup once you deploy,
since `getUserMedia`/`getDisplayMedia` are blocked on plain HTTP for any
non-localhost domain.

## Known limitations of this build

- **No TURN server configured by default.** STUN (included) is enough
  for most setups, but if your admins or trainees are behind strict
  corporate/campus NATs, some connections may fail to establish. Add a
  TURN server (e.g. [coturn](https://github.com/coturn/coturn)) and list
  it under `webrtcICEServers2` in `mediamtx.yml` if that becomes an issue.
- **No source switching mid-broadcast.** The admin picks camera or screen
  share before going live; switching sources currently requires stopping
  and restarting the broadcast. Worth revisiting if that's a common need.
- **Raise hand isn't broadcast to the admin in real time** — it's a
  client-side visual toggle for now (see `session_room.html`). Wiring it
  to the admin's view needs a proper realtime channel (the chat layer's
  polling could carry it, or this is a natural fit for Django Channels
  if that gets introduced later).
- **No recording**, per the original spec — MediaMTX is configured with
  `record: no` for all paths.
