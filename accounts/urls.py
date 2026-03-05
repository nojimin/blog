from __future__ import annotations

from django.urls import path

from . import views

urlpatterns = [
    path("signup/", views.signup_view, name="auth-signup"),
    path("login/", views.login_view, name="auth-login"),
    path("logout/", views.logout_view, name="auth-logout"),
    path("me/", views.me_view, name="auth-me"),
    path("password/change/", views.password_change_view, name="auth-password-change"),
    path("delete/", views.delete_account_view, name="auth-delete-account"),
]
