"""
accounts/tasks.py

Celery tasks for the accounts app:
  - send_otp_sms     : sends OTP via Africa's Talking
  - cleanup_expired_otps : periodic task to purge old OTP records
"""
import logging
from celery import shared_task
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=10,
    name='accounts.send_otp_sms',
)
def send_otp_sms(self, phone: str, code: str, purpose: str = 'register'):
    """
    Send an OTP SMS via Africa's Talking.
    Retries up to 3 times with 10s delay on transient failures.
    """
    try:
        import africastalking
        africastalking.initialize(
            username=settings.AT_USERNAME,
            api_key=settings.AT_API_KEY,
        )
        sms = africastalking.SMS

        purpose_messages = {
            'register': f'Your AgnicoEagle verification code is {code}. Valid for 5 minutes. Do not share.',
            'login': f'Your AgnicoEagle login code is {code}. Valid for 5 minutes.',
            'reset': f'Your AgnicoEagle password reset code is {code}. Valid for 5 minutes. If you did not request this, ignore.',
        }
        message = purpose_messages.get(purpose, f'Your AgnicoEagle code is {code}. Valid for 5 minutes.')

        sender = getattr(settings, 'AT_SENDER_ID', 'AgnicoEagle')
        response = sms.send(message, [phone], sender_id=sender)

        logger.info('OTP SMS sent to %s | AT response: %s', phone, response)
        return {'status': 'sent', 'phone': phone, 'response': str(response)}

    except Exception as exc:
        logger.error('Failed to send OTP SMS to %s: %s', phone, exc)
        raise self.retry(exc=exc)


@shared_task(name='accounts.cleanup_expired_otps')
def cleanup_expired_otps():
    """
    Purge OTP records older than 24 hours.
    Runs daily via Celery Beat (add to CELERY_BEAT_SCHEDULE in settings).
    """
    from apps.accounts.models import OTPRecord
    cutoff = timezone.now() - timezone.timedelta(hours=24)
    deleted, _ = OTPRecord.objects.filter(created_at__lt=cutoff).delete()
    logger.info('Cleaned up %d expired OTP records', deleted)
    return deleted