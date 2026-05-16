"""
accounts/signals.py

Post-save signals for UserProfile.
"""
import logging
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import UserProfile

logger = logging.getLogger(__name__)


@receiver(post_save, sender=UserProfile)
def on_user_created(sender, instance, created, **kwargs):
    """Log new user registrations."""
    if created:
        logger.info(
            'New UserProfile created: id=%s phone=%s invited_by=%s',
            instance.id,
            instance.phone,
            instance.invited_by_id,
        )