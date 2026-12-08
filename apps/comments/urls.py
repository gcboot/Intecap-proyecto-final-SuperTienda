from django.urls import path

from .views import CommentCreateView, CommentListView

urlpatterns = [
    path("", CommentListView.as_view(), name="comment_list"),
    path("nuevo/", CommentCreateView.as_view(), name="comment_create"),
]
