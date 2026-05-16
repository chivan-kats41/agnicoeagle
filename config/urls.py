"""
AgnicoEagle Fund — root URL configuration.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # API routes
    path('api/auth/', include('apps.accounts.urls')),
    path('api/investments/', include('apps.investments.urls')),
    path('api/payments/', include('apps.payments.urls')),
    path('api/referrals/', include('apps.referrals.urls')),
    path('api/blog/', include('apps.blog.urls')),

    # Frontend (template-based) routes
    path('', include('apps.dashboard.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)