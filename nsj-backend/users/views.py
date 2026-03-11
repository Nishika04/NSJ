# users/views.py
import json
from functools import wraps

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

User = get_user_model()


def require_session(view_func):
    """Return 401 instead of redirecting when the request lacks an authenticated user."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"detail": "Authentication required"}, status=401)
        return view_func(request, *args, **kwargs)

    return _wrapped


@ensure_csrf_cookie
def csrf_probe(request):
    # GET /api/auth/csrf — sets csrftoken cookie for the SPA to read if you later want CSRF
    return JsonResponse({"detail": "ok"})


@csrf_exempt  # keep for login to avoid CSRF setup during local dev
@require_http_methods(["POST"])
def login_view(request):
    """
    POST /api/auth/login
    body: { "email": "admin@nsj.com", "password": "admin123" }
    Creates a Django session (httpOnly cookie).
    """
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    identifier = (payload.get("email") or payload.get("username") or "").strip()
    password = payload.get("password")
    if not identifier or not password:
        return JsonResponse({"detail": "email/username and password required"}, status=400)

    try:
        if "@" in identifier:
            user_obj = User.objects.get(email__iexact=identifier)
        else:
            user_obj = User.objects.get(username__iexact=identifier)
        username = user_obj.get_username()
    except User.DoesNotExist:
        return JsonResponse({"detail": "Invalid credentials"}, status=401)

    user = authenticate(request, username=username, password=password)
    if not user:
        return JsonResponse({"detail": "Invalid credentials"}, status=401)

    login(request, user)
    return JsonResponse(
        {"message": "logged in", "user": {"id": user.id, "email": user.email}}, status=200
    )


@require_session
@require_http_methods(["GET"])
def me_view(request):
    user = request.user
    return JsonResponse({"id": user.id, "email": user.email}, status=200)


@csrf_exempt
@require_session
@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return JsonResponse({"message": "logged out"}, status=200)


@csrf_exempt
@require_session
@require_http_methods(["POST"])
def refresh_view(request):
    # touch the session so the expiry rolls forward on each refresh call
    request.session.modified = True
    user = request.user
    return JsonResponse(
        {"message": "session refreshed", "user": {"id": user.id, "email": user.email}},
        status=200,
    )
