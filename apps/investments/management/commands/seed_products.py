"""
Management command: python manage.py seed_products
Creates the default investment products (Copper, Silver, Gold, Zinc).
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Seed investment products with custom prices'

    def handle(self, *args, **options):
        from apps.investments.models import InvestmentProduct

        products = [

            # ── COPPER (Stable) ──────────────────────────────────────────
            {'name': 'Copper', 'category': 'stable', 'vip_required': 0,
             'price': 15000,  'duration_days': 30, 'daily_earning': 750,
             'total_return': 22500,   'max_shares': 100,
             'description': 'Copper Plan — Starter'},

            {'name': 'Copper', 'category': 'stable', 'vip_required': 0,
             'price': 50000,  'duration_days': 30, 'daily_earning': 2500,
             'total_return': 75000,   'max_shares': 100,
             'description': 'Copper Plan — Basic'},

            {'name': 'Copper', 'category': 'stable', 'vip_required': 0,
             'price': 100000, 'duration_days': 30, 'daily_earning': 5000,
             'total_return': 150000,  'max_shares': 50,
             'description': 'Copper Plan — Standard'},

            {'name': 'Copper', 'category': 'stable', 'vip_required': 1,
             'price': 300000, 'duration_days': 45, 'daily_earning': 10000,
             'total_return': 450000,  'max_shares': 30,
             'description': 'Copper Plan — Advanced'},

            {'name': 'Copper', 'category': 'stable', 'vip_required': 1,
             'price': 500000, 'duration_days': 45, 'daily_earning': 17000,
             'total_return': 765000,  'max_shares': 20,
             'description': 'Copper Plan — Premium'},

            # ── GOLD (Popular) ───────────────────────────────────────────
            {'name': 'Gold', 'category': 'popular', 'vip_required': 2,
             'price': 15000,  'duration_days': 60, 'daily_earning': 500,
             'total_return': 30000,   'max_shares': 100,
             'description': 'Gold Plan — Starter'},

            {'name': 'Gold', 'category': 'popular', 'vip_required': 2,
             'price': 50000,  'duration_days': 60, 'daily_earning': 1667,
             'total_return': 100000,  'max_shares': 100,
             'description': 'Gold Plan — Basic'},

            {'name': 'Gold', 'category': 'popular', 'vip_required': 2,
             'price': 100000, 'duration_days': 60, 'daily_earning': 3333,
             'total_return': 200000,  'max_shares': 50,
             'description': 'Gold Plan — Standard'},

            {'name': 'Gold', 'category': 'popular', 'vip_required': 2,
             'price': 300000, 'duration_days': 60, 'daily_earning': 10000,
             'total_return': 600000,  'max_shares': 30,
             'description': 'Gold Plan — Advanced'},

            {'name': 'Gold', 'category': 'popular', 'vip_required': 3,
             'price': 500000, 'duration_days': 60, 'daily_earning': 17000,
             'total_return': 1020000, 'max_shares': 20,
             'description': 'Gold Plan — Premium'},

            # ── ZINC (Popular) ───────────────────────────────────────────
            {'name': 'Zinc', 'category': 'popular', 'vip_required': 0,
             'price': 20000,   'duration_days': 20, 'daily_earning': 1200,
             'total_return': 24000,   'max_shares': 100,
             'description': 'Zinc Plan — Starter'},

            {'name': 'Zinc', 'category': 'popular', 'vip_required': 0,
             'price': 50000,   'duration_days': 20, 'daily_earning': 3000,
             'total_return': 60000,   'max_shares': 100,
             'description': 'Zinc Plan — Basic'},

            {'name': 'Zinc', 'category': 'popular', 'vip_required': 0,
             'price': 100000,  'duration_days': 20, 'daily_earning': 6000,
             'total_return': 120000,  'max_shares': 50,
             'description': 'Zinc Plan — Standard'},

            {'name': 'Zinc', 'category': 'popular', 'vip_required': 1,
             'price': 300000,  'duration_days': 25, 'daily_earning': 15000,
             'total_return': 375000,  'max_shares': 30,
             'description': 'Zinc Plan — Advanced'},

            {'name': 'Zinc', 'category': 'popular', 'vip_required': 1,
             'price': 500000,  'duration_days': 25, 'daily_earning': 25000,
             'total_return': 625000,  'max_shares': 20,
             'description': 'Zinc Plan — Premium'},

            # ── SILVER (Welfare) ─────────────────────────────────────────
            {'name': 'Silver', 'category': 'welfare', 'vip_required': 0,
             'price': 20000,   'duration_days': 40, 'daily_earning': 700,
             'total_return': 28000,   'max_shares': 100,
             'description': 'Silver Plan — Starter'},

            {'name': 'Silver', 'category': 'welfare', 'vip_required': 0,
             'price': 75000,   'duration_days': 40, 'daily_earning': 2500,
             'total_return': 100000,  'max_shares': 100,
             'description': 'Silver Plan — Basic'},

            {'name': 'Silver', 'category': 'welfare', 'vip_required': 1,
             'price': 150000,  'duration_days': 40, 'daily_earning': 5000,
             'total_return': 200000,  'max_shares': 50,
             'description': 'Silver Plan — Standard'},

            {'name': 'Silver', 'category': 'welfare', 'vip_required': 1,
             'price': 300000,  'duration_days': 45, 'daily_earning': 9000,
             'total_return': 405000,  'max_shares': 30,
             'description': 'Silver Plan — Advanced'},

            {'name': 'Silver', 'category': 'welfare', 'vip_required': 2,
             'price': 600000,  'duration_days': 45, 'daily_earning': 18000,
             'total_return': 810000,  'max_shares': 20,
             'description': 'Silver Plan — Premium'},
        ]

        self.stdout.write('\nSeeding investment products...\n')
        created = 0
        skipped = 0

        for p in products:
            obj, was_created = InvestmentProduct.objects.get_or_create(
                name=p['name'],
                price=p['price'],
                duration_days=p['duration_days'],
                defaults=p,
            )
            if was_created:
                created += 1
                self.stdout.write(self.style.SUCCESS(
                    f'  + Created : {obj.name:<8} '
                    f'UGX {obj.price:>10,.0f} | '
                    f'{obj.duration_days} days | '
                    f'Daily UGX {obj.daily_earning:>8,.0f} | '
                    f'Total UGX {obj.total_return:>10,.0f}'
                ))
            else:
                skipped += 1
                self.stdout.write(
                    f'  - Exists  : {obj.name:<8} UGX {obj.price:>10,.0f}'
                )

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(
            f'Done — {created} created, {skipped} already existed.'
        ))