"""
accounts/models.py

Core user model using phone number as the unique identifier.
Supports VIP levels 0-3, dual wallets (balance + commission),
OTP-based phone verification, and invite-code referral system.
"""
import random
import string
import re

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator
from django.conf import settings


# ─────────────────────────────────────────────
# Validators
# ─────────────────────────────────────────────

UGANDA_PHONE_REGEX = RegexValidator(
    regex=r'^\+256[7][0-9]{8}$',
    message='Phone number must be in format: +256XXXXXXXXX (Uganda MTN/Airtel)'
)


def generate_invite_code(length=6):
    """Generate a unique alphanumeric invite code (uppercase + digits)."""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=length))


# ─────────────────────────────────────────────
# User Manager
# ─────────────────────────────────────────────

class UserProfileManager(BaseUserManager):

    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError(_('Phone number is required'))
        phone = self._normalise_phone(phone)
        extra_fields.setdefault('is_active', True)

        # Generate a unique invite code
        invite_code = self._unique_invite_code()
        user = self.model(phone=phone, invite_code=invite_code, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_verified', True)
        extra_fields.setdefault('nickname', 'Admin')
        return self.create_user(phone, password, **extra_fields)

    @staticmethod
    def _normalise_phone(phone: str) -> str:
        """Accept 07XXXXXXXX or +2567XXXXXXXX and normalise to +2567XXXXXXXX."""
        phone = phone.strip().replace(' ', '')
        if phone.startswith('07') and len(phone) == 10:
            phone = '+256' + phone[1:]
        elif phone.startswith('256') and not phone.startswith('+'):
            phone = '+' + phone
        return phone

    def _unique_invite_code(self) -> str:
        for _ in range(20):
            code = generate_invite_code()
            if not UserProfile.objects.filter(invite_code=code).exists():
                return code
        raise RuntimeError('Could not generate a unique invite code after 20 attempts')


# ─────────────────────────────────────────────
# VIP Level choices
# ─────────────────────────────────────────────

class VIPLevel(models.IntegerChoices):
    VIP0 = 0, 'VIP 0'
    VIP1 = 1, 'VIP 1'
    VIP2 = 2, 'VIP 2'
    VIP3 = 3, 'VIP 3'


# ─────────────────────────────────────────────
# UserProfile
# ─────────────────────────────────────────────

class UserProfile(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model.  Phone number is the unique identifier.
    Two wallets:
      balance         — funded by recharges + daily earnings
      commission_bal  — funded by referral commissions (separate withdrawal rules)
    """

    phone = models.CharField(
        _('phone number'),
        max_length=15,
        unique=True,
        validators=[UGANDA_PHONE_REGEX],
    )
    nickname = models.CharField(_('nickname'), max_length=50)
    avatar = models.ImageField(
        upload_to='avatars/',
        null=True,
        blank=True,
    )

    # Referral / invite system
    invite_code = models.CharField(
        _('invite code'),
        max_length=10,
        unique=True,
        db_index=True,
    )
    invited_by = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='referrals',
        verbose_name=_('invited by'),
    )

    # VIP tier
    vip_level = models.IntegerField(
        _('VIP level'),
        choices=VIPLevel.choices,
        default=VIPLevel.VIP0,
    )

    # Wallets — always use select_for_update() before modifying
    balance = models.DecimalField(
        _('main balance (UGX)'),
        max_digits=14,
        decimal_places=2,
        default=0,
    )
    commission_bal = models.DecimalField(
        _('commission balance (UGX)'),
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    # Status flags
    is_verified = models.BooleanField(
        _('phone verified'),
        default=False,
        help_text=_('Designates whether this user has verified their phone via OTP.'),
    )
    is_active = models.BooleanField(_('active'), default=True)
    is_staff = models.BooleanField(_('staff status'), default=False)

    date_joined = models.DateTimeField(_('date joined'), default=timezone.now)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    objects = UserProfileManager()

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = ['nickname']

    class Meta:
        verbose_name = _('user profile')
        verbose_name_plural = _('user profiles')
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.nickname} ({self.masked_phone})'

    # ── Helpers ──────────────────────────────

    @property
    def masked_phone(self) -> str:
        """Return e.g. +256 7*****89 for display."""
        if len(self.phone) < 6:
            return self.phone
        return self.phone[:5] + '*' * (len(self.phone) - 7) + self.phone[-2:]

    @property
    def invite_url(self) -> str:
        base = getattr(settings, 'FRONTEND_URL', 'https://agnicoeaglefund.com')
        return f'{base}/register/?invitation_code={self.invite_code}'

    def get_vip_display_badge(self) -> str:
        return f'VIP{self.vip_level}'

    def can_invest_in(self, product) -> bool:
        """Check if user's VIP level meets product requirement."""
        return self.vip_level >= product.vip_required

    def has_sufficient_balance(self, amount) -> bool:
        return self.balance >= amount


# ─────────────────────────────────────────────
# OTP Record
# ─────────────────────────────────────────────

class OTPRecord(models.Model):
    """
    One-time passwords for phone verification and password reset.
    Max 3 attempts per OTP.  Expires in OTP_EXPIRY_MINUTES (default 5).
    """

    PURPOSE_REGISTER = 'register'
    PURPOSE_LOGIN = 'login'
    PURPOSE_RESET = 'reset'
    PURPOSE_CHOICES = [
        (PURPOSE_REGISTER, 'Registration'),
        (PURPOSE_LOGIN, 'Login'),
        (PURPOSE_RESET, 'Password Reset'),
    ]

    phone = models.CharField(max_length=15, db_index=True)
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=10, choices=PURPOSE_CHOICES, default=PURPOSE_REGISTER)

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    is_used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = 'OTP record'
        verbose_name_plural = 'OTP records'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone', 'is_used', 'expires_at']),
        ]

    def __str__(self):
        return f'OTP for {self.phone} ({self.purpose}) — {"used" if self.is_used else "active"}'

    def save(self, *args, **kwargs):
        if not self.pk:
            expiry_minutes = getattr(settings, 'OTP_EXPIRY_MINUTES', 5)
            self.expires_at = timezone.now() + timezone.timedelta(minutes=expiry_minutes)
        super().save(*args, **kwargs)

    @property
    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    @property
    def max_attempts_reached(self) -> bool:
        max_attempts = getattr(settings, 'OTP_MAX_ATTEMPTS', 3)
        return self.attempts >= max_attempts

    def verify(self, code: str) -> tuple[bool, str]:
        """
        Attempt to verify the OTP.
        Returns (success: bool, message: str).
        """
        if self.is_used:
            return False, 'OTP already used.'
        if self.is_expired:
            return False, 'OTP has expired. Please request a new one.'
        if self.max_attempts_reached:
            return False, 'Too many incorrect attempts. Please request a new OTP.'

        self.attempts += 1

        if self.code != code:
            self.save(update_fields=['attempts'])
            remaining = getattr(settings, 'OTP_MAX_ATTEMPTS', 3) - self.attempts
            return False, f'Incorrect code. {remaining} attempt(s) remaining.'

        self.is_used = True
        self.save(update_fields=['is_used', 'attempts'])
        return True, 'OTP verified successfully.'

    @classmethod
    def generate_code(cls) -> str:
        """Generate a 6-digit numeric OTP code."""
        return str(random.randint(100000, 999999))

    @classmethod
    def create_for_phone(cls, phone: str, purpose: str = PURPOSE_REGISTER) -> 'OTPRecord':
        """
        Invalidate any existing active OTPs for this phone+purpose,
        then create and return a fresh OTPRecord.
        """
        cls.objects.filter(
            phone=phone,
            purpose=purpose,
            is_used=False,
        ).update(is_used=True)

        return cls.objects.create(
            phone=phone,
            code=cls.generate_code(),
            purpose=purpose,
        )