from django.contrib import admin
from .models import BlogPost

@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display  = ['author','content_preview','is_approved','created_at']
    list_filter   = ['is_approved']
    list_editable = ['is_approved']
    search_fields = ['author__phone','author__nickname','content']

    def content_preview(self, obj):
        return obj.content[:80]
    content_preview.short_description = 'Content'