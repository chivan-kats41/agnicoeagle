"""
investments/models.py
"""
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator


class ProductCategory(models.TextChoices):
    STABLE  = 'stable',  'Stable'
    WELFARE = 'welfare', 'Welfare'
    POPULAR = 'popular', 'Popular'


class InvestmentStatus(models.TextChoices):
    ACTIVE    = 'active',    'Active'
    COMPLETED = 'completed', 'Completed'
    CANCELLED = 'cancelled', 'Cancelled'


class InvestmentProduct(models.Model):
    name         = models.CharField(max_length=100)
    category     = models.CharField(max_length=20, choices=ProductCategory.choices,
                                    default=ProductCategory.STABLE, db_index=True)
    image        = models.ImageField(upload_to='products/', null=True, blank=True)
    description  = models.TextField(blank=True)
    vip_required = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    price        = models.DecimalField(max_digits=12, decimal_places=2)
    duration_days= models.IntegerField(validators=[MinValueValidator(1)])
    daily_earning= models.DecimalField(max_digits=12, decimal_places=2)
    total_return = models.DecimalField(max_digits=12, decimal_places=2)
    max_shares   = models.IntegerField(default=100, validators=[MinValueValidator(1)])
    is_active    = models.BooleanField(default=True, db_index=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['vip_required', 'price']
        verbose_name = 'Investment Product'
        verbose_name_plural = 'Investment Products'

    def __str__(self):
        return f'{self.name} (VIP{self.vip_required}) UGX {self.price:,.0f}'

    def total_for_shares(self, shares):
        return {
            'pay_money': self.price * shares,
            'daily_income': self.daily_earning * shares,
            'total_income': self.total_return * shares,
        }


class UserInvestment(models.Model):
    user    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name='investments')
    product = models.ForeignKey(InvestmentProduct, on_delete=models.PROTECT,
                                related_name='user_investments')
    shares       = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    amount_paid  = models.DecimalField(max_digits=14, decimal_places=2)
    start_date   = models.DateField()
    end_date     = models.DateField()
    status       = models.CharField(max_length=20, choices=InvestmentStatus.choices,
                                    default=InvestmentStatus.ACTIVE, db_index=True)
    total_earned = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    last_payout  = models.DateField(null=True, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'end_date']),
            models.Index(fields=['user', 'status']),
        ]

    def __str__(self):
        return f'{self.user} -> {self.product.name} x{self.shares} [{self.status}]'

    @property
    def daily_earning(self):
        return self.product.daily_earning * self.shares

    @property
    def total_expected_return(self):
        return self.product.total_return * self.shares

    @property
    def progress_percent(self):
        today = timezone.now().date()
        total_days = (self.end_date - self.start_date).days
        if total_days <= 0:
            return 100
        elapsed = (today - self.start_date).days
        return min(100, int(elapsed / total_days * 100))

    @property
    def days_remaining(self):
        return max(0, (self.end_date - timezone.now().date()).days)

    @property
    def is_matured(self):
        return timezone.now().date() >= self.end_date


class DailyEarningLog(models.Model):
    investment  = models.ForeignKey(UserInvestment, on_delete=models.CASCADE,
                                    related_name='earning_logs')
    amount      = models.DecimalField(max_digits=12, decimal_places=2)
    date        = models.DateField()
    credited_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        unique_together = [('investment', 'date')]