"""payments/views.py — Recharge, Withdraw, Webhooks, Status"""
import json, logging
from django.shortcuts import render
from decimal import Decimal
from django.conf import settings
from django.db import transaction as db_transaction
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .models import Transaction, PaymentWebhookLog
from .providers import GoPayClient
from .serializers import RechargeSerializer, WithdrawSerializer, TransactionSerializer

logger = logging.getLogger(__name__)

def ok(data, code=status.HTTP_200_OK):
    return Response({'success': True, **data}, status=code)

def err(msg, code=status.HTTP_400_BAD_REQUEST):
    return Response({'success': False, 'message': msg}, status=code)


class RechargeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = RechargeSerializer(data=request.data)
        if not s.is_valid():
            return err(str(s.errors))

        amount   = Decimal(str(s.validated_data['amount']))
        phone    = s.validated_data['phone']
        provider = s.validated_data.get('provider', 'mtn')

        # Create pending transaction
        txn = Transaction.objects.create(
            user=request.user,
            type='recharge',
            provider='gopay',
            amount=amount,
            tax_amount=0,
            net_amount=amount,
            phone_number=phone,
            status='pending',
            narration=f'Recharge via GoPay',
        )

        try:
            result = GoPayClient().create_checkout(
                amount=amount,
                phone=phone,
                internal_ref=str(txn.internal_ref),
                customer_name=request.user.nickname,
            )

            if result['success']:
                txn.provider_ref = result.get('provider_ref', '')
                txn.status = 'processing'
                txn.save(update_fields=['provider_ref', 'status'])
                return ok({
                    'message':         'Redirecting to payment page.',
                    'checkout_url':    result['checkout_url'],
                    'transaction_ref': str(txn.internal_ref),
                    'test_mode':       getattr(settings, 'GOPAY_TEST_MODE', True),
                })

            txn.status = 'failed'
            txn.save(update_fields=['status'])
            return err(f'Payment error: {result.get("error")}')

        except Exception as e:
            logger.error('Recharge error: %s', e)
            txn.status = 'failed'
            txn.save(update_fields=['status'])
            return err('Payment provider unavailable. Please try again.')


class WithdrawView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = WithdrawSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return err(str(s.errors))

        amount   = Decimal(str(s.validated_data['amount']))
        phone    = s.validated_data['phone']
        provider = s.validated_data.get('provider', 'mtn')

        tax_rate = Decimal(str(settings.WITHDRAWAL_TAX_RATE))
        tax      = (amount * tax_rate).quantize(Decimal('0.01'))
        net      = amount - tax

        with db_transaction.atomic():
            from apps.accounts.models import UserProfile
            u = UserProfile.objects.select_for_update().get(pk=request.user.pk)
            if u.balance < amount:
                return err(
                    f'Insufficient balance. Have UGX {u.balance:,.0f}',
                    code=status.HTTP_402_PAYMENT_REQUIRED,
                )
            u.balance -= amount
            u.save(update_fields=['balance'])
            txn = Transaction.objects.create(
                user=u, type='withdraw', provider='gopay',
                amount=amount, tax_amount=tax, net_amount=net,
                phone_number=phone, status='processing',
                narration='Withdrawal via GoPay',
            )

        try:
            result = GoPayClient().disburse(
                amount=net,
                phone=phone,
                recipient_name=request.user.nickname,
                internal_ref=str(txn.internal_ref),
                provider=provider,
            )

            if result['success']:
                txn.provider_ref = result.get('provider_ref', '')
                txn.save(update_fields=['provider_ref'])
                return ok({
                    'message':   f'UGX {net:,.0f} being sent to {phone}.',
                    'net_payout': float(net),
                    'tax':        float(tax),
                })

            # Refund balance on failure
            with db_transaction.atomic():
                from apps.accounts.models import UserProfile
                u2 = UserProfile.objects.select_for_update().get(pk=request.user.pk)
                u2.balance += amount
                u2.save(update_fields=['balance'])
            txn.status = 'failed'
            txn.save(update_fields=['status'])
            return err(f'Withdrawal failed: {result.get("error")}')

        except Exception as e:
            logger.error('Withdraw error: %s', e)
            with db_transaction.atomic():
                from apps.accounts.models import UserProfile
                u2 = UserProfile.objects.select_for_update().get(pk=request.user.pk)
                u2.balance += amount
                u2.save(update_fields=['balance'])
            txn.status = 'failed'
            txn.save(update_fields=['status'])
            return err('Withdrawal failed. Balance refunded.')


class TransactionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Transaction.objects.filter(user=request.user)
        t = request.query_params.get('type')
        if t:
            qs = qs.filter(type=t)
        return ok({'results': TransactionSerializer(qs[:100], many=True).data})


class TransactionStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, ref):
        try:
            txn = Transaction.objects.get(internal_ref=ref, user=request.user)
            return ok({'transaction': TransactionSerializer(txn).data})
        except Transaction.DoesNotExist:
            return err('Not found.', code=status.HTTP_404_NOT_FOUND)


class GoPayCallbackView(APIView):
    """
    GoPay posts to this URL when a payment completes.
    TODO: Verify GoPay's webhook signature once you have credentials.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        try:
            payload = json.loads(request.body)
        except Exception:
            payload = request.data or {}

        log = PaymentWebhookLog.objects.create(
            provider='gopay', payload=payload, processed=False
        )

        try:
            # TODO: Update these field names to match GoPay's actual webhook payload
            ref = (
                payload.get('reference') or
                payload.get('internal_ref') or
                payload.get('merchant_reference') or
                payload.get('transaction_id')
            )

            if not ref:
                log.notes = 'No reference found in payload'
                log.save(update_fields=['notes'])
                return Response({'status': 'ok'})

            txn = Transaction.objects.filter(internal_ref=ref).first()
            if not txn:
                log.notes = f'Transaction not found: {ref}'
                log.save(update_fields=['notes'])
                return Response({'status': 'ok'})

            # TODO: Update status field names to match GoPay's webhook
            raw_status = (
                payload.get('status') or
                payload.get('payment_status') or ''
            ).lower()

            success_statuses = {'success', 'successful', 'completed', 'paid'}
            failed_statuses  = {'failed', 'cancelled', 'expired', 'declined'}

            with db_transaction.atomic():
                from apps.accounts.models import UserProfile
                if raw_status in success_statuses:
                    if txn.type == 'recharge' and txn.status != 'success':
                        u = UserProfile.objects.select_for_update().get(pk=txn.user_id)
                        u.balance += txn.amount
                        u.save(update_fields=['balance'])
                    txn.status = 'success'
                    txn.completed_at = timezone.now()
                elif raw_status in failed_statuses:
                    if txn.type == 'withdraw' and txn.status == 'processing':
                        u = UserProfile.objects.select_for_update().get(pk=txn.user_id)
                        u.balance += txn.amount
                        u.save(update_fields=['balance'])
                    txn.status = 'failed'
                else:
                    txn.status = 'processing'

                txn.callback_data = payload
                txn.save(update_fields=['status', 'completed_at', 'callback_data'])

            log.processed = True
            log.save(update_fields=['processed'])

        except Exception as e:
            logger.error('GoPay callback error: %s', e)
            log.notes = str(e)
            log.save(update_fields=['notes'])

        return Response({'status': 'ok'})


def recharge_page(request):
    quick_amounts = [15000, 30000, 50000, 100000, 300000, 800000, 2000000, 5000000]
    return render(request, 'payments/recharge.html', {'quick_amounts': quick_amounts})