import uuid
from django.db import models
from django.conf import settings

class TransactionType(models.TextChoices):
    RECHARGE   = 'recharge',   'Recharge'
    WITHDRAW   = 'withdraw',   'Withdrawal'
    COMMISSION = 'commission', 'Commission'
    EARNING    = 'earning',    'Daily Earning'
    TAX        = 'tax',        'Tax'

class TransactionProvider(models.TextChoices):
    MTN      = 'mtn',      'MTN MoMo'
    AIRTEL   = 'airtel',   'Airtel Money'
    INTERNAL = 'internal', 'Internal'

class TransactionStatus(models.TextChoices):
    PENDING    = 'pending',    'Pending'
    PROCESSING = 'processing', 'Processing'
    SUCCESS    = 'success',    'Success'
    FAILED     = 'failed',     'Failed'
    CANCELLED  = 'cancelled',  'Cancelled'

class Transaction(models.Model):
    user         = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name='transactions')
    type         = models.CharField(max_length=15, choices=TransactionType.choices, db_index=True)
    provider     = models.CharField(max_length=10, choices=TransactionProvider.choices)
    amount       = models.DecimalField(max_digits=14, decimal_places=2)
    tax_amount   = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    net_amount   = models.DecimalField(max_digits=14, decimal_places=2)
    phone_number = models.CharField(max_length=15)
    provider_ref = models.CharField(max_length=200, null=True, blank=True)
    internal_ref = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    status       = models.CharField(max_length=15, choices=TransactionStatus.choices,
                                    default=TransactionStatus.PENDING, db_index=True)
    callback_data= models.JSONField(null=True, blank=True)
    narration    = models.CharField(max_length=255, blank=True)
    initiated_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-initiated_at']
        indexes  = [models.Index(fields=['user','type','status']),
                    models.Index(fields=['status','initiated_at'])]

    def __str__(self):
        return f'[{self.type.upper()}] {self.user} UGX {self.amount:,.0f} [{self.status}]'

class PaymentWebhookLog(models.Model):
    provider    = models.CharField(max_length=10)
    payload     = models.JSONField()
    processed   = models.BooleanField(default=False)
    received_at = models.DateTimeField(auto_now_add=True)
    notes       = models.TextField(blank=True)

    class Meta:
        ordering = ['-received_at']