from django.contrib.auth import logout
from django.contrib import messages
from django.shortcuts import redirect


SESSION_TOKEN_KEY = 'auth_session_token'


class SingleSessionMiddleware:
    """
    Enforces "single active login per user".

    On login (see accounts/views.py), the user's `current_session_token`
    is refreshed and the same value is written into the Django session
    under SESSION_TOKEN_KEY. If a user logs in again somewhere else, their
    `current_session_token` changes — so the *old* browser's session now
    holds a stale token. On its next request, this middleware notices the
    mismatch and force-logs that browser out.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)

        if user is not None and user.is_authenticated:
            session_token = request.session.get(SESSION_TOKEN_KEY)
            current_token = str(user.current_session_token) if user.current_session_token else None

            if session_token is not None and session_token != current_token:
                logout(request)
                messages.warning(
                    request,
                    "You were logged out because your account was signed in from another device."
                )
                return redirect('accounts:login')

        return self.get_response(request)


class ActiveAccountMiddleware:
    """
    If an admin disables a user's account mid-session, this kicks them
    out on their next request rather than waiting for the cookie to expire.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)

        if user is not None and user.is_authenticated and not user.is_active_account:
            logout(request)
            messages.error(request, "Your account has been disabled. Contact your administrator.")
            return redirect('accounts:login')

        return self.get_response(request)
