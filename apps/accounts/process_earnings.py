"""
Management command: python manage.py process_earnings
Manual trigger for daily earnings processing (normally run by Celery Beat).
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Manually trigger daily earnings processing for all active investments'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would happen without committing changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN — no changes will be saved.\n'))

        from apps.investments.tasks import process_daily_earnings

        if dry_run:
            # Just show counts
            from apps.investments.models import UserInvestment
            from django.utils import timezone
            today = timezone.now().date()
            qs = UserInvestment.objects.filter(
                status='active',
                end_date__gte=today,
            ).exclude(last_payout=today)
            self.stdout.write(f'Would process {qs.count()} active investment(s).')
        else:
            result = process_daily_earnings()
            self.stdout.write(
                self.style.SUCCESS(f'Daily earnings processed. Result: {result}')
            )