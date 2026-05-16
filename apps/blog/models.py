from django.db import models
from django.conf import settings

class BlogPost(models.Model):
    author       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                     related_name='blog_posts')
    content      = models.TextField()
    image        = models.ImageField(upload_to='blog/', null=True, blank=True)
    amount_shown = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    is_approved  = models.BooleanField(default=False, db_index=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
            return f'{self.author.nickname}: {self.content[:50]}'
