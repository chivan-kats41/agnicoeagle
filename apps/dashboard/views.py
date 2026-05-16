"""
dashboard/views.py — Template-based page views.
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required


def register_page(request):
    if request.user.is_authenticated:
        return redirect('/')
    return render(request, 'accounts/register.html')


def login_page(request):
    if request.user.is_authenticated:
        return redirect('/')
    return render(request, 'accounts/login.html')


@login_required(login_url='/login/')
def home_page(request):
    return render(request, 'dashboard/home.html')


@login_required(login_url='/login/')
def invest_page(request):
    return render(request, 'investments/invest.html')


@login_required(login_url='/login/')
def invite_page(request):
    return render(request, 'referrals/invite.html')


@login_required(login_url='/login/')
def blog_page(request):
    return render(request, 'blog/blog.html')


@login_required(login_url='/login/')
def account_page(request):
    return render(request, 'accounts/account.html')


@login_required(login_url='/login/')
def recharge_page(request):
    return render(request, 'payments/recharge.html')


@login_required(login_url='/login/')
def withdraw_page(request):
    return render(request, 'payments/withdraw.html')


@login_required(login_url='/login/')
def transaction_history_page(request):
    return render(request, 'payments/transaction_history.html')


@login_required(login_url='/login/')
def team_members_page(request, level=1):
    return render(request, 'referrals/team_members.html', {'level': level})

@login_required(login_url='/login/')
def post_blog_page(request):
    return render(request, 'blog/post_blog.html')