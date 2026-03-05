from __future__ import annotations

from typing import Any

from django.contrib.auth import authenticate, get_user_model

User = get_user_model()


class AuthenticationError(Exception):
    pass


class SignupValidationError(Exception):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__("Invalid signup data")


class PasswordChangeError(Exception):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__("Invalid password change data")


class AccountDeleteError(Exception):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__("Invalid account delete data")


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


def signup_user(
    *, username: str, email: str | None, password: str, password_confirm: str
) -> Any:
    errors: dict[str, str] = {}

    username = username.strip()
    email = (email or "").strip()

    if not username:
        errors["username"] = "아이디는 필수입니다."

    if not password:
        errors["password"] = "비밀번호는 필수입니다."
    elif len(password) < 8:
        errors["password"] = "비밀번호는 8자 이상이어야 합니다."

    if password != password_confirm:
        errors["password_confirm"] = "비밀번호가 일치하지 않습니다."

    if username and User.objects.filter(username=username).exists():
        errors["username"] = "이미 사용 중인 아이디입니다."

    # email은 중복 허용

    if errors:
        raise SignupValidationError(errors)

    user = User.objects.create_user(
        username=username, email=email or None, password=password
    )
    return user


def change_password(
    *,
    user: Any,
    current_password: str,
    new_password: str,
    new_password_confirm: str,
) -> Any:
    errors: dict[str, str] = {}

    if not current_password:
        errors["current_password"] = "현재 비밀번호는 필수입니다."
    elif not user.check_password(current_password):
        errors["current_password"] = "현재 비밀번호가 올바르지 않습니다."

    if not new_password:
        errors["new_password"] = "새 비밀번호는 필수입니다."
    elif len(new_password) < 8:
        errors["new_password"] = "새 비밀번호는 8자 이상이어야 합니다."

    if new_password != new_password_confirm:
        errors["new_password_confirm"] = "새 비밀번호가 일치하지 않습니다."

    if errors:
        raise PasswordChangeError(errors)

    user.set_password(new_password)
    user.save()
    return user


def delete_user(*, user: Any, confirm_text: str) -> None:
    expected = f"{user.get_username()} 탈퇴"
    errors: dict[str, str] = {}

    if confirm_text.strip() != expected:
        errors["confirm_text"] = f"'{expected}'를 정확히 입력해야 탈퇴할 수 있습니다."

    if errors:
        raise AccountDeleteError(errors)

    user.delete()
