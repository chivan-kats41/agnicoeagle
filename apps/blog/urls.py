from django.urls import path
from .views import BlogPostListView, CreateBlogPostView, DeleteBlogPostView
urlpatterns = [
    path('posts/', BlogPostListView.as_view(), name='blog-list'),
    path('posts/create/', CreateBlogPostView.as_view(), name='blog-create'),
    path('posts/<int:pk>/', DeleteBlogPostView.as_view(), name='blog-delete'),
]