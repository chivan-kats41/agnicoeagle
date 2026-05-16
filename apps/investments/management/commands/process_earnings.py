"""
Management command: python manage.py process_earnings
Manual trigger for daily earnings processing (normally run by Celery Beat at midnight).
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Manually trigger daily earnings processing for all active investments'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would happen without saving any changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN — no changes will be saved.\n'))
            from apps.investments.models import UserInvestment
            from django.utils import timezone
            today = timezone.now().date()
            qs = UserInvestment.objects.filter(
                status='active',
                end_date__gte=today,
            ).exclude(last_payout=today)
            self.stdout.write(f'Would process {qs.count()} active investment(s).')
            for inv in qs:
                earning = inv.product.daily_earning * inv.shares
                self.stdout.write(
                    f'  → {inv.user} | {inv.product.name} x{inv.shares} '
                    f'| UGX {earning:,.0f}'
                )
            return

        self.stdout.write('Processing daily earnings...\n')

        from django.utils import timezone
        from django.db import transaction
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

        total = active.count()
        self.stdout.write(f'Found {total} investment(s) to process.\n')

        for inv in active:
            try:
                with transaction.atomic():
                    user = UserProfile.objects.select_for_update().get(pk=inv.user_id)
                    earning = inv.product.daily_earning * inv.shares

                    user.balance += earning
                    user.save(update_fields=['balance'])

                    inv.total_earned += earning
                    inv.last_payout = today
                    if today >= inv.end_date:
                        inv.status = 'completed'
                    inv.save(update_fields=['total_earned', 'last_payout', 'status'])

                    DailyEarningLog.objects.get_or_create(
                        investment=inv,
                        date=today,
                        defaults={'amount': earning},
                    )

                processed += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'  ✓ {inv.user} | {inv.product.name} x{inv.shares} '
                        f'| +UGX {earning:,.0f}'
                        + (' [COMPLETED]' if inv.status == 'completed' else '')
                    )
                )

            except Exception as exc:
                errors += 1
                self.stdout.write(
                    self.style.ERROR(f'  ✗ Investment {inv.id} failed: {exc}')
                )

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(f'Done — {processed} processed, {errors} errors.'))