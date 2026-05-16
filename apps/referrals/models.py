from django.db import models
from django.conf import settings

class ReferralCommission(models.Model):
    referrer       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                       related_name='commissions_earned')
    referred       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                       related_name='commissions_generated')
    investment     = models.ForeignKey('investments.UserInvestment', on_delete=models.CASCADE,
                                       related_name='commissions')
    level          = models.IntegerField()
    rate           = models.DecimalField(max_digits=5, decimal_places=4)
    commission_amt = models.DecimalField(max_digits=12, decimal_places=2)
    is_paid        = models.BooleanField(default=False)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes  = [models.Index(fields=['referrer','level','is_paid'])]

    def __str__(self):
        return (f'L{self.level} commission: {self.referrer} '
                f'← {self.referred} UGX {self.commission_amt:,.0f}')