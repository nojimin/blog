from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from django.utils.text import slugify

from .models import Category, Comment, Post, Tag


class PostNotFoundError(Exception):
    pass


class CategoryNotFoundError(Exception):
    pass


class TagNotFoundError(Exception):
    pass


class PostValidationError(Exception):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__("Invalid post data")


class CommentNotFoundError(Exception):
    pass


@dataclass
class PostFilters:
    search: str | None = None
    category_slug: str | None = None
    tag_slug: str | None = None
    include_unpublished: bool = False


def _validate_post_payload(data: Mapping[str, Any]) -> None:
    errors: dict[str, str] = {}

    title = str(data.get("title") or "").strip()
    content = str(data.get("content") or "").strip()

    if not title:
        errors["title"] = "제목은 필수입니다."
    if not content:
        errors["content"] = "내용은 필수입니다."

    if errors:
        raise PostValidationError(errors)


def serialize_category(category: Category) -> dict[str, Any]:
    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
    }


def serialize_tag(tag: Tag) -> dict[str, Any]:
    return {
        "id": tag.id,
        "name": tag.name,
        "slug": tag.slug,
    }


def serialize_post(post: Post) -> dict[str, Any]:
    return {
        "id": post.id,
        "title": post.title,
        "summary": post.summary,
        "content": post.content,
        "is_published": post.is_published,
        "published_at": post.published_at.isoformat() if post.published_at else None,
        "thumbnail_url": post.thumbnail_url,
        "category": serialize_category(post.category) if post.category else None,
        "tags": [serialize_tag(tag) for tag in post.tags.all()],
        "created_at": post.created_at.isoformat() if post.created_at else None,
        "updated_at": post.updated_at.isoformat() if post.updated_at else None,
    }


def serialize_comment(comment: Comment) -> dict[str, Any]:
    user_data: dict[str, Any] | None = None
    if comment.user is not None:
        user_data = {
            "id": comment.user.id,
            "username": comment.user.get_username(),
        }

    return {
        "id": comment.id,
        "post_id": comment.post_id,
        "user": user_data,
        "author_name": comment.author_name,
        "author_email": comment.author_email,
        "content": comment.content,
        "is_approved": comment.is_approved,
        "created_at": comment.created_at.isoformat() if comment.created_at else None,
        "updated_at": comment.updated_at.isoformat() if comment.updated_at else None,
    }


def list_posts(filters: PostFilters | None = None) -> list[dict[str, Any]]:
    filters = filters or PostFilters()

    qs: QuerySet[Post] = (
        Post.objects.select_related("category").prefetch_related("tags").all()
    )

    if not filters.include_unpublished:
        qs = qs.filter(is_published=True)

    if filters.search:
        qs = qs.filter(
            Q(title__icontains=filters.search)
            | Q(content__icontains=filters.search)
            | Q(summary__icontains=filters.search)
        )

    if filters.category_slug:
        qs = qs.filter(category__slug=filters.category_slug)

    if filters.tag_slug:
        qs = qs.filter(tags__slug=filters.tag_slug)

    return [serialize_post(post) for post in qs]


def get_post_by_id(
    post_id: int, *, include_unpublished: bool = False
) -> dict[str, Any]:
    qs: QuerySet[Post] = Post.objects.select_related("category").prefetch_related(
        "tags"
    )
    if not include_unpublished:
        qs = qs.filter(is_published=True)

    try:
        post = qs.get(id=post_id)
    except Post.DoesNotExist as exc:  # pragma: no cover - 기본 예외 처리
        raise PostNotFoundError(f"Post with id '{post_id}' not found") from exc

    return serialize_post(post)


def list_categories() -> list[dict[str, Any]]:
    return [serialize_category(category) for category in Category.objects.all()]


def list_tags() -> list[dict[str, Any]]:
    return [serialize_tag(tag) for tag in Tag.objects.all()]


def create_post(data: Mapping[str, Any]) -> dict[str, Any]:
    _validate_post_payload(data)

    title = str(data.get("title")).strip()
    summary = str(data.get("summary") or "").strip()
    content = str(data.get("content")).strip()
    is_published = bool(data.get("is_published", False))
    thumbnail_url = str(data.get("thumbnail_url") or "").strip()

    category_id = data.get("category_id")
    tag_ids = data.get("tag_ids") or []

    category: Category | None = None
    if category_id is not None:
        try:
            category = Category.objects.get(id=category_id)
        except Category.DoesNotExist as exc:
            raise CategoryNotFoundError(
                f"Category id '{category_id}' not found"
            ) from exc

    tags: list[Tag] = []
    if tag_ids:
        tags = list(Tag.objects.filter(id__in=tag_ids))
        missing_count = len(tag_ids) - len(tags)
        if missing_count > 0:
            raise TagNotFoundError("Some tags were not found.")

    published_at = None
    if is_published:
        published_at = timezone.now()

    with transaction.atomic():
        post = Post.objects.create(
            title=title,
            summary=summary,
            content=content,
            is_published=is_published,
            published_at=published_at,
            thumbnail_url=thumbnail_url,
            category=category,
        )
        if tags:
            post.tags.set(tags)

    return serialize_post(post)


def update_post(post_id: int, data: Mapping[str, Any]) -> dict[str, Any]:
    try:
        post = Post.objects.select_for_update().get(id=post_id)
    except Post.DoesNotExist as exc:
        raise PostNotFoundError(f"Post with id '{id}' not found") from exc

    with transaction.atomic():
        # 유효성 검사 (필수 필드가 들어온 경우만 체크)
        if "title" in data or "content" in data:
            merged = {
                "title": data.get("title", post.title),
                "content": data.get("content", post.content),
            }
            _validate_post_payload(merged)

        if "title" in data and data["title"] is not None:
            post.title = str(data["title"]).strip()

        if "summary" in data:
            post.summary = str(data.get("summary") or "").strip()

        if "content" in data and data["content"] is not None:
            post.content = str(data["content"]).strip()

        if "thumbnail_url" in data:
            post.thumbnail_url = str(data.get("thumbnail_url") or "").strip()

        if "is_published" in data:
            new_published = bool(data["is_published"])
            if new_published and not post.is_published and post.published_at is None:
                post.published_at = timezone.now()
            post.is_published = new_published

        if "category_id" in data:
            category_id = data.get("category_id")
            if category_id is None:
                post.category = None
            else:
                try:
                    post.category = Category.objects.get(id=category_id)
                except Category.DoesNotExist as exc:
                    raise CategoryNotFoundError(
                        f"Category id '{category_id}' not found"
                    ) from exc

        if "tag_ids" in data:
            tag_ids = data.get("tag_ids") or []
            tags = list(Tag.objects.filter(id__in=tag_ids))
            if len(tags) != len(tag_ids):
                raise TagNotFoundError("Some tags were not found.")
            post.tags.set(tags)

        post.save()

    return serialize_post(post)


def delete_post(post_id: int) -> None:
    try:
        post = Post.objects.get(id=post_id)
    except Post.DoesNotExist as exc:
        raise PostNotFoundError(f"Post with id '{id}' not found") from exc

    post.delete()


def list_comments_for_post(
    post_id: int, *, include_unapproved: bool = False
) -> list[dict[str, Any]]:
    try:
        post = Post.objects.get(id=post_id)
    except Post.DoesNotExist as exc:
        raise PostNotFoundError(f"Post with id '{post_id}' not found") from exc

    qs: QuerySet[Comment] = post.comments.all()
    if not include_unapproved:
        qs = qs.filter(is_approved=True)

    return [serialize_comment(comment) for comment in qs]


def create_comment_for_post(
    post_id: int,
    data: Mapping[str, Any],
    *,
    user: Any | None = None,
) -> dict[str, Any]:
    try:
        post = Post.objects.get(id=post_id)
    except Post.DoesNotExist as exc:
        raise PostNotFoundError(f"Post with id '{post_id}' not found") from exc

    content = str(data.get("content") or "").strip()
    author_name = str(data.get("author_name") or "").strip()
    author_email = str(data.get("author_email") or "").strip()

    errors: dict[str, str] = {}
    if not content:
        errors["content"] = "댓글 내용은 필수입니다."

    if user is None and not author_name:
        errors["author_name"] = "이름은 필수입니다."

    if errors:
        raise PostValidationError(errors)

    comment = Comment.objects.create(
        post=post,
        user=user if user and user.is_authenticated else None,
        author_name=author_name,
        author_email=author_email,
        content=content,
        is_approved=True,
    )

    return serialize_comment(comment)


def delete_comment(comment_id: int) -> None:
    try:
        comment = Comment.objects.get(id=comment_id)
    except Comment.DoesNotExist as exc:
        raise CommentNotFoundError(f"Comment '{comment_id}' not found") from exc

    comment.delete()
