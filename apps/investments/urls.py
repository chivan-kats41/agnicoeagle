from django.urls import path
from .views import ProductListView, BuyInvestmentView, MyInvestmentsView, InvestmentHistoryView

urlpatterns = [
    path('products/', ProductListView.as_view(), name='product-list'),
    path('buy/', BuyInvestmentView.as_view(), name='investment-buy'),
    path('my/', MyInvestmentsView.as_view(), name='my-investments'),
    path('history/', InvestmentHistoryView.as_view(), name='investment-history'),
]