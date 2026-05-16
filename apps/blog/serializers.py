# blog/serializers.py
from rest_framework import serializers
from .models import BlogPost

class BlogPostSerializer(serializers.ModelSerializer):
    author_name   = serializers.ReadOnlyField(source='author.nickname')
    author_phone  = serializers.ReadOnlyField(source='author.masked_phone')
    class Meta:
        model  = BlogPost
        fields = ['id','author_name','author_phone','content','image',
                  'amount_shown','is_approved','created_at']
        read_only_fields = ['is_approved','created_at']

class CreateBlogPostSerializer(serializers.ModelSerializer):
    class Meta:
        model  = BlogPost
        fields = ['content','image','amount_shown']