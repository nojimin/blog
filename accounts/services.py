from __future__ import annotations

from typing import Any

from django.contrib.auth import authenticate, get_user_model

User = get_user_model()


class AuthenticationError(Exception):
    pass


def serialize_user(user: Any) -> dict[str, Any]:
    return {
        "id": user.id,
        "username": user.get_username(),
        "email": user.email,
        "is_staff": bool(user.is_staff),
        "is_superuser": bool(user.is_superuser),
    }


def login_user(username: str, password: str):
    user = authenticate(username=username, password=password)
    if user is None:
        raise AuthenticationError("잘못된 사용자명 또는 비밀번호입니다.")
    if not user.is_active:
        raise AuthenticationError("비활성화된 계정입니다.")
    return user
