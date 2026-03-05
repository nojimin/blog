from __future__ import annotations

from typing import Any

from django.contrib.auth.models import AnonymousUser

from .models import APIToken


class TokenAuthMiddleware:
    """
    Authorization: Token <key> 헤더를 읽어서 request.user를 설정하는 미들웨어.
    Django의 AuthenticationMiddleware 이후에 동작하도록 설정해야 합니다.
    """

    def __init__(self, get_response: Any) -> None:
        self.get_response = get_response

    def __call__(self, request):
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        token_prefix = "Token "

        if auth_header.startswith(token_prefix):
            token_key = auth_header[len(token_prefix) :].strip()
            if token_key:
                try:
                    token = APIToken.objects.select_related("user").get(
                        key=token_key,
                        is_active=True,
                    )
                except APIToken.DoesNotExist:
                    token = None

                if token is not None and token.user is not None:
                    request.user = token.user
                    request.api_token = token
                else:
                    request.api_token = None
                    request.user = AnonymousUser()

        response = self.get_response(request)
        return response
