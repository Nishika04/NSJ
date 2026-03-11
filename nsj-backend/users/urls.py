from django.urls import path
from .views import csrf_probe, login_view, logout_view, me_view, refresh_view

urlpatterns = [
    path("auth/csrf", csrf_probe, name="csrf"),
    path("auth/login", login_view, name="login"),
    path("auth/refresh", refresh_view, name="refresh"),
    path("auth/me", me_view, name="me"),
    path("auth/logout", logout_view, name="logout"),
]
