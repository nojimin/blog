from __future__ import annotations

from django.urls import path

from . import views

urlpatterns = [
    path("posts/create/", views.post_create_view, name="post-create"),
    path("posts/", views.post_list_view, name="post-list"),
    path("posts/<int:post_id>/", views.post_detail_view, name="post-detail"),
    path("posts/<int:post_id>/update/", views.post_update_view, name="post-update"),
    path("posts/<int:post_id>/delete/", views.post_delete_view, name="post-delete"),
    path(
        "posts/<int:post_id>/comments/",
        views.post_comment_list_view,
        name="post-comment-list",
    ),
    path(
        "posts/<int:post_id>/comments/create/",
        views.post_comment_create_view,
        name="post-comment-create",
    ),
    path(
        "comments/<int:comment_id>/delete/",
        views.comment_delete_view,
        name="comment-delete",
    ),
    path("categories/", views.category_list_view, name="category-list"),
    path("tags/", views.tag_list_view, name="tag-list"),
]
