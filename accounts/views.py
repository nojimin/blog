from __future__ import annotations

import json
from http import HTTPStatus
from typing import Any

from django.contrib.auth import login, logout, update_session_auth_hash
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .services import (
    AccountDeleteError,
    AuthenticationError,
    PasswordChangeError,
    SignupValidationError,
    change_password,
    delete_user,
    login_user,
    serialize_user,
    signup_user,
)


def _parse_json_body(request: HttpRequest) -> dict[str, Any]:
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return {}


@csrf_exempt
@require_http_methods(["POST"])
def login_view(request: HttpRequest) -> JsonResponse:
    data = _parse_json_body(request)
    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "")

    if not username or not password:
        return JsonResponse(
            {"detail": "username과 password는 필수입니다."},
            status=HTTPStatus.BAD_REQUEST,
        )

    try:
        user = login_user(username=username, password=password)
    except AuthenticationError as exc:
        return JsonResponse({"detail": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    login(request, user)
    return JsonResponse(serialize_user(user), status=HTTPStatus.OK)


@csrf_exempt
@require_http_methods(["POST"])
def signup_view(request: HttpRequest) -> JsonResponse:
    data = _parse_json_body(request)
    username = str(data.get("username") or "").strip()
    email = str(data.get("email") or "").strip()
    password = str(data.get("password") or "")
    password_confirm = str(data.get("password_confirm") or "")

    try:
        user = signup_user(
            username=username,
            email=email,
            password=password,
            password_confirm=password_confirm,
        )
    except SignupValidationError as exc:
        return JsonResponse({"errors": exc.errors}, status=HTTPStatus.BAD_REQUEST)

    return JsonResponse(serialize_user(user), status=HTTPStatus.CREATED)


@csrf_exempt
@require_http_methods(["POST"])
def logout_view(request: HttpRequest) -> JsonResponse:
    if request.user.is_authenticated:
        logout(request)
    return JsonResponse({}, status=HTTPStatus.NO_CONTENT)


@require_http_methods(["GET"])
def me_view(request: HttpRequest) -> JsonResponse:
    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "인증이 필요합니다."},
            status=HTTPStatus.UNAUTHORIZED,
        )

    return JsonResponse(serialize_user(request.user), status=HTTPStatus.OK)


@csrf_exempt
@require_http_methods(["POST"])
def password_change_view(request: HttpRequest) -> JsonResponse:
    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "인증이 필요합니다."},
            status=HTTPStatus.UNAUTHORIZED,
        )

    data = _parse_json_body(request)
    current_password = str(data.get("current_password") or "")
    new_password = str(data.get("new_password") or "")
    new_password_confirm = str(data.get("new_password_confirm") or "")

    try:
        user = change_password(
            user=request.user,
            current_password=current_password,
            new_password=new_password,
            new_password_confirm=new_password_confirm,
        )
    except PasswordChangeError as exc:
        return JsonResponse({"errors": exc.errors}, status=HTTPStatus.BAD_REQUEST)

    # 비밀번호 변경 후에도 세션 유지
    update_session_auth_hash(request, user)

    return JsonResponse(serialize_user(user), status=HTTPStatus.OK)


@csrf_exempt
@require_http_methods(["POST"])
def delete_account_view(request: HttpRequest) -> JsonResponse:
    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "인증이 필요합니다."},
            status=HTTPStatus.UNAUTHORIZED,
        )

    data = _parse_json_body(request)
    confirm_text = str(data.get("confirm_text") or "")

    try:
        delete_user(user=request.user, confirm_text=confirm_text)
    except AccountDeleteError as exc:
        return JsonResponse({"errors": exc.errors}, status=HTTPStatus.BAD_REQUEST)

    logout(request)
    return JsonResponse({}, status=HTTPStatus.NO_CONTENT)
