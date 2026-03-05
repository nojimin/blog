from __future__ import annotations

import json
from http import HTTPStatus
from typing import Any

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from . import services
from .services import (
    CategoryNotFoundError,
    CommentNotFoundError,
    PostFilters,
    PostNotFoundError,
    PostValidationError,
    TagNotFoundError,
)


def _parse_json_body(request: HttpRequest) -> dict[str, Any]:
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return {}


@require_http_methods(["GET"])
def post_list_view(request: HttpRequest) -> JsonResponse:
    search = request.GET.get("search") or None
    category_slug = request.GET.get("category") or None
    tag_slug = request.GET.get("tag") or None

    include_unpublished = request.GET.get("include_unpublished") == "true"

    filters = PostFilters(
        search=search,
        category_slug=category_slug,
        tag_slug=tag_slug,
        include_unpublished=include_unpublished,
    )

    posts = services.list_posts(filters)
    return JsonResponse({"results": posts}, status=HTTPStatus.OK)


@require_http_methods(["GET"])
def post_detail_view(request: HttpRequest, post_id: int) -> JsonResponse:
    include_unpublished = request.GET.get("include_unpublished") == "true"
    try:
        post = services.get_post_by_id(post_id, include_unpublished=include_unpublished)
    except PostNotFoundError:
        return JsonResponse(
            {"detail": "존재하지 않는 게시글입니다."},
            status=HTTPStatus.NOT_FOUND,
        )

    return JsonResponse(post, status=HTTPStatus.OK)


@csrf_exempt
@require_http_methods(["POST"])
def post_create_view(request: HttpRequest) -> JsonResponse:
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse(
            {"detail": "게시글 생성 권한이 없습니다."},
            status=HTTPStatus.UNAUTHORIZED,
        )

    payload = _parse_json_body(request)

    try:
        post = services.create_post(payload)
    except PostValidationError as exc:
        return JsonResponse(
            {"errors": exc.errors},
            status=HTTPStatus.BAD_REQUEST,
        )
    except (CategoryNotFoundError, TagNotFoundError) as exc:
        return JsonResponse(
            {"detail": str(exc)},
            status=HTTPStatus.BAD_REQUEST,
        )

    return JsonResponse(post, status=HTTPStatus.CREATED)


@csrf_exempt
@require_http_methods(["PATCH", "PUT"])
def post_update_view(request: HttpRequest, post_id: int) -> JsonResponse:
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse(
            {"detail": "게시글 수정 권한이 없습니다."},
            status=HTTPStatus.UNAUTHORIZED,
        )

    payload = _parse_json_body(request)

    try:
        post = services.update_post(post_id, payload)
    except PostNotFoundError:
        return JsonResponse(
            {"detail": "존재하지 않는 게시글입니다."},
            status=HTTPStatus.NOT_FOUND,
        )
    except PostValidationError as exc:
        return JsonResponse(
            {"errors": exc.errors},
            status=HTTPStatus.BAD_REQUEST,
        )
    except (CategoryNotFoundError, TagNotFoundError) as exc:
        return JsonResponse(
            {"detail": str(exc)},
            status=HTTPStatus.BAD_REQUEST,
        )

    return JsonResponse(post, status=HTTPStatus.OK)


@csrf_exempt
@require_http_methods(["DELETE"])
def post_delete_view(request: HttpRequest, post_id: int) -> HttpResponse:
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse(
            {"detail": "게시글 삭제 권한이 없습니다."},
            status=HTTPStatus.UNAUTHORIZED,
        )

    try:
        services.delete_post(post_id)
    except PostNotFoundError:
        return JsonResponse(
            {"detail": "존재하지 않는 게시글입니다."},
            status=HTTPStatus.NOT_FOUND,
        )

    return HttpResponse(status=HTTPStatus.NO_CONTENT)


@require_http_methods(["GET"])
def category_list_view(request: HttpRequest) -> JsonResponse:
    categories = services.list_categories()
    return JsonResponse({"results": categories}, status=HTTPStatus.OK)


@require_http_methods(["GET"])
def tag_list_view(request: HttpRequest) -> JsonResponse:
    tags = services.list_tags()
    return JsonResponse({"results": tags}, status=HTTPStatus.OK)


@require_http_methods(["GET"])
def post_comment_list_view(request: HttpRequest, post_id: int) -> JsonResponse:
    include_unapproved = request.GET.get("include_unapproved") == "true"

    # 비승인 댓글 조회는 관리자만
    if include_unapproved and (
        not request.user.is_authenticated or not request.user.is_staff
    ):
        include_unapproved = False

    try:
        comments = services.list_comments_for_post(
            post_id,
            include_unapproved=include_unapproved,
        )
    except PostNotFoundError:
        return JsonResponse(
            {"detail": "존재하지 않는 게시글입니다."},
            status=HTTPStatus.NOT_FOUND,
        )

    return JsonResponse({"results": comments}, status=HTTPStatus.OK)


@csrf_exempt
@require_http_methods(["POST"])
def post_comment_create_view(request: HttpRequest, post_id: int) -> JsonResponse:
    # 인증 댓글: 로그인한 사용자만 허용
    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "댓글 작성은 로그인 후 이용 가능합니다."},
            status=HTTPStatus.UNAUTHORIZED,
        )

    payload = _parse_json_body(request)

    try:
        comment = services.create_comment_for_post(post_id, payload, user=request.user)
    except PostNotFoundError:
        return JsonResponse(
            {"detail": "존재하지 않는 게시글입니다."},
            status=HTTPStatus.NOT_FOUND,
        )
    except PostValidationError as exc:
        return JsonResponse(
            {"errors": exc.errors},
            status=HTTPStatus.BAD_REQUEST,
        )

    return JsonResponse(comment, status=HTTPStatus.CREATED)


@csrf_exempt
@require_http_methods(["DELETE"])
def comment_delete_view(request: HttpRequest, comment_id: int) -> HttpResponse:
    # 댓글 삭제는 스태프(관리자)만 허용
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse(
            {"detail": "댓글 삭제 권한이 없습니다."},
            status=HTTPStatus.UNAUTHORIZED,
        )

    try:
        services.delete_comment(comment_id)
    except CommentNotFoundError:
        return JsonResponse(
            {"detail": "존재하지 않는 댓글입니다."},
            status=HTTPStatus.NOT_FOUND,
        )

    return HttpResponse(status=HTTPStatus.NO_CONTENT)
