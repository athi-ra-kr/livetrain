"""
Live streaming via MediaMTX + WebRTC (WHIP/WHEP).

Architecture:
  - MediaMTX runs as its own process (see deploy/mediamtx.yml and
    deploy/mediamtx.service), separate from Django, typically on the
    same droplet, reverse-proxied by Nginx.
  - The ADMIN publishes from their browser straight into MediaMTX using
    WHIP (WebRTC-HTTP Ingestion Protocol) — getUserMedia/getDisplayMedia
    captures their camera/mic/screen, and the browser's RTCPeerConnection
    POSTs an SDP offer to MediaMTX's WHIP endpoint. No OBS, no plugins.
  - PARTICIPANTS watch via WHEP (WebRTC-HTTP Egress Protocol) — the
    session room's <video> element does the WHEP handshake against
    MediaMTX directly from the browser.
  - Django's role is narrow: decide the stream path (live_session.stream_key)
    and hand back the WHIP/WHEP URLs for the two templates to use. Django
    never touches the media stream itself.

Each LiveSession gets a unique stream_key (set on save(), see
training/models.py) which becomes its MediaMTX path, e.g.:
  WHIP (publish): https://stream.yourdomain.com/{stream_key}/whip
  WHEP (watch):   https://stream.yourdomain.com/{stream_key}/whep

Settings (see config/settings.py / .env.example):
  STREAMING_ENABLED   — master on/off switch
  MEDIAMTX_BASE_URL   — e.g. https://stream.yourdomain.com (no trailing slash)
"""

from django.conf import settings


def streaming_configured():
    return bool(settings.STREAMING_ENABLED and settings.MEDIAMTX_BASE_URL)


def get_player_config(live_session):
    """
    Used by the participant-facing session room to know whether to render
    a real WHEP <video> player or the placeholder panel.
    """
    if streaming_configured():
        base = settings.MEDIAMTX_BASE_URL.rstrip('/')
        return {
            'is_live_stream': True,
            'whep_url': f"{base}/{live_session.stream_key}/whep",
        }

    return {
        'is_live_stream': False,
        'whep_url': None,
        'placeholder_message': (
            "Your live education session will appear here once your instructor starts "
            "broadcasting. (Streaming isn't configured on this server yet — see "
            "deploy/STREAMING.md.)"
        ),
    }


def get_publisher_config(live_session):
    """
    Used by the admin-facing broadcaster screen to know where to WHIP-publish.
    """
    if streaming_configured():
        base = settings.MEDIAMTX_BASE_URL.rstrip('/')
        return {
            'is_configured': True,
            'whip_url': f"{base}/{live_session.stream_key}/whip",
        }

    return {
        'is_configured': False,
        'whip_url': None,
    }
