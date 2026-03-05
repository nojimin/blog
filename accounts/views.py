from __future__ import annotations

import json
from http import HTTPStatus
from typing import Any

from django.contrib.auth import login, logout
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .services import AuthenticationError, login_user, serialize_user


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
