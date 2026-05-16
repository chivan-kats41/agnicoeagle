"""
Management command: python manage.py export_users
Exports all users to a CSV file in the project root.
"""
import csv
import os
from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = 'Export all users to CSV'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            default='users_export.csv',
            help='Output file path (default: users_export.csv)',
        )

    def handle(self, *args, **options):
        from apps.accounts.models import UserProfile

        output_path = options['output']
        users = UserProfile.objects.select_related('invited_by').order_by('date_joined')

        fields = [
            'id', 'phone', 'nickname', 'vip_level', 'invite_code',
            'invited_by_phone', 'balance', 'commission_bal',
            'is_verified', 'is_active', 'date_joined',
        ]

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()

            for u in users:
                writer.writerow({
                    'id': u.id,
                    'phone': u.phone,
                    'nickname': u.nickname,
                    'vip_level': u.vip_level,
                    'invite_code': u.invite_code,
                    'invited_by_phone': u.invited_by.phone if u.invited_by else '',
                    'balance': u.balance,
                    'commission_bal': u.commission_bal,
                    'is_verified': u.is_verified,
                    'is_active': u.is_active,
                    'date_joined': u.date_joined.strftime('%Y-%m-%d %H:%M:%S'),
                })

        count = users.count()
        self.stdout.write(
            self.style.SUCCESS(f'Exported {count} users to {os.path.abspath(output_path)}')
        )