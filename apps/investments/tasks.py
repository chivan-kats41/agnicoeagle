"""
investments/tasks.py

Celery tasks:
  process_daily_earnings   — runs at midnight via Celery Beat
  expire_investments       — marks overdue investments completed
  distribute_commissions   — triggered on purchase (3-level MLM)
"""
import logging
from decimal import Decimal
from celery import shared_task
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# Daily earnings cron (00:00 daily)
# ─────────────────────────────────────────────

@shared_task(name='apps.investments.tasks.process_daily_earnings')
def process_daily_earnings():
    """
    Credit daily earnings to all active investments whose last_payout
    is before today.  Marks investments as 'completed' when end_date is reached.
    """
    from apps.investments.models import UserInvestment, DailyEarningLog
    from apps.accounts.models import UserProfile

    today = timezone.now().date()
    processed = 0
    errors = 0

    active = (
        UserInvestment.objects
        .select_related('user', 'product')
        .filter(status='active', end_date__gte=today)
        .exclude(last_payout=today)
    )

    for inv in active:
        try:
            with transaction.atomic():
                user = (
                    UserProfile.objects
                    .select_for_update()
                    .get(pk=inv.user_id)
                )
                earning = inv.product.daily_earning * inv.shares

                user.balance += earning
                user.save(update_fields=['balance'])

                inv.total_earned += earning
                inv.last_payout  = today
                if today >= inv.end_date:
                    inv.status = 'completed'
                inv.save(update_fields=['total_earned', 'last_payout', 'status'])

                DailyEarningLog.objects.get_or_create(
                    investment=inv,
                    date=today,
                    defaults={'amount': earning},
                )
                processed += 1

        except Exception as exc:
            logger.error('Error processing earnings for investment %s: %s', inv.id, exc)
            errors += 1

    logger.info('Daily earnings: processed=%d errors=%d date=%s', processed, errors, today)
    return {'processed': processed, 'errors': errors, 'date': str(today)}


# ─────────────────────────────────────────────
# Expire overdue investments (01:00 daily)
# ─────────────────────────────────────────────

@shared_task(name='apps.investments.tasks.expire_investments')
def expire_investments():
    """Mark active investments whose end_date has passed as completed."""
    from apps.investments.models import UserInvestment
    today = timezone.now().date()

    expired = UserInvestment.objects.filter(
        status='active', end_date__lt=today
    )
    count = expired.count()
    expired.update(status='completed')

    logger.info('Expired %d overdue investment(s)', count)
    return {'expired': count}


# ─────────────────────────────────────────────
# Referral commission distribution (triggered on purchase)
# ─────────────────────────────────────────────

COMMISSION_RATES = {1: Decimal('0.30'), 2: Decimal('0.05'), 3: Decimal('0.01')}


@shared_task(name='apps.investments.tasks.distribute_commissions', bind=True, max_retries=3)
def distribute_commissions(self, investment_id: int):
    """
    Walk up the referral tree (3 levels) and credit commission balances.
    Creates ReferralCommission records for audit.
    """
    try:
        from apps.investments.models import UserInvestment
        from apps.accounts.models import UserProfile
        from apps.referrals.models import ReferralCommission

        inv = UserInvestment.objects.select_related(
            'user__invited_by__invited_by__invited_by'
        ).get(pk=investment_id)

        amount   = inv.amount_paid
        referrer = inv.user.invited_by
        level    = 1

        while referrer and level <= 3:
            rate       = COMMISSION_RATES[level]
            commission = (amount * rate).quantize(Decimal('0.01'))

            with transaction.atomic():
                ref_user = UserProfile.objects.select_for_update().get(pk=referrer.pk)
                ref_user.commission_bal += commission
                ref_user.save(update_fields=['commission_bal'])

                ReferralCommission.objects.create(
                    referrer=referrer,
                    referred=inv.user,
                    investment=inv,
                    level=level,
                    rate=rate,
                    commission_amt=commission,
                    is_paid=True,
                )

            logger.info(
                'Commission L%d: %s → %s  UGX %.2f',
                level, inv.user.phone, referrer.phone, commission,
            )

            referrer = referrer.invited_by
            level   += 1

    except Exception as exc:
        logger.error('distribute_commissions error for inv %s: %s', investment_id, exc)
        raise self.retry(exc=exc, countdown=30)