from .views import (
    RechargeView, WithdrawView, TransactionListView,
    TransactionStatusView, GoPayCallbackView, recharge_page
)
from django.urls import path

urlpatterns = [
    path('recharge/',              RechargeView.as_view(),         name='recharge'),
    path('withdraw/',              WithdrawView.as_view(),         name='withdraw'),
    path('transactions/',          TransactionListView.as_view(),   name='transactions'),
    path('status/<str:ref>/',      TransactionStatusView.as_view(), name='txn-status'),
    path('callback/gopay/',        GoPayCallbackView.as_view(),     name='gopay-callback'),
]