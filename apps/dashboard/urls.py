from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_page, name='home'),
    path('register/', views.register_page, name='register'),
    path('login/', views.login_page, name='login'),
    path('invest/', views.invest_page, name='invest'),
    path('invite/', views.invite_page, name='invite'),
    path('blog/', views.blog_page, name='blog'),
    path('blog/post/', views.post_blog_page, name='post-blog'),   # ← ADD THIS
    path('account/', views.account_page, name='account'),
    path('recharge/', views.recharge_page, name='recharge'),
    path('withdraw/', views.withdraw_page, name='withdraw'),
    path('transactions/', views.transaction_history_page, name='transactions'),
    path('team/<int:level>/', views.team_members_page, name='team-members'),
]