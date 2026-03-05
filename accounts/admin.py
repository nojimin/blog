from __future__ import annotations

from django.contrib import admin

from .models import APIToken


@admin.register(APIToken)
class APITokenAdmin(admin.ModelAdmin):
    list_display = ("key", "user", "name", "is_active", "created_at")
    list_filter = ("is_active", "user")
    search_fields = ("key", "name", "user__username", "user__email")
    readonly_fields = ("key", "created_at")
