"""
Management command: python manage.py seed_products
Creates the default investment products (Copper, Silver, Gold, Zinc).
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Seed default investment products'

    def handle(self, *args, **options):
        # Import here — app must be ready
        from apps.investments.models import InvestmentProduct

        products = [
            {
                'name': 'Copper',
                'category': 'stable',
                'vip_required': 0,
                'price': 15000,
                'duration_days': 60,
                'daily_earning': 750,
                'total_return': 45000,
                'max_shares': 100,
            },
            {
                'name': 'Silver',
                'category': 'welfare',
                'vip_required': 1,
                'price': 50000,
                'duration_days': 60,
                'daily_earning': 2750,
                'total_return': 165000,
                'max_shares': 50,
            },
            {
                'name': 'Gold',
                'category': 'popular',
                'vip_required': 2,
                'price': 150000,
                'duration_days': 60,
                'daily_earning': 8750,
                'total_return': 525000,
                'max_shares': 20,
            },
            {
                'name': 'Zinc',
                'category': 'popular',
                'vip_required': 0,
                'price': 30000,
                'duration_days': 45,
                'daily_earning': 1500,
                'total_return': 67500,
                'max_shares': 80,
            },
        ]

        created = 0
        for p in products:
            obj, was_created = InvestmentProduct.objects.get_or_create(
                name=p['name'],
                defaults=p,
            )
            if was_created:
                created += 1
                self.stdout.write(self.style.SUCCESS(f'  Created: {obj.name}'))
            else:
                self.stdout.write(f'  Already exists: {obj.name}')

        self.stdout.write(self.style.SUCCESS(f'\nDone — {created} product(s) created.'))