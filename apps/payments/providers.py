"""
payments/providers.py

GoPay Uganda payment gateway client.
Handles checkout session creation and payment status polling.
"""
import logging
import uuid
from decimal import Decimal

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

GOPAY_BASE = getattr(settings, 'GOPAY_BASE_URL', 'https://api.gopayug.com')


class GoPayClient:
    """
    GoPay Uganda — creates checkout sessions and polls payment status.
    Replace all GOPAY_* settings with your real credentials from the GoPay dashboard.
    """

    def __init__(self):
        self.merchant_id  = getattr(settings, 'GOPAY_MERCHANT_ID',  'YOUR_MERCHANT_ID')
        self.api_key      = getattr(settings, 'GOPAY_API_KEY',      'YOUR_API_KEY')
        self.api_secret   = getattr(settings, 'GOPAY_API_SECRET',   'YOUR_API_SECRET')
        self.callback_url = getattr(settings, 'GOPAY_CALLBACK_URL', '')
        self.return_url   = getattr(settings, 'GOPAY_RETURN_URL',   '')

    def _headers(self) -> dict:
        return {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type':  'application/json',
            'Accept':        'application/json',
            'X-Merchant-ID': self.merchant_id,
        }

    # ── Create checkout session (deposit) ────────────────────────────────

    def create_checkout(
        self,
        amount: Decimal,
        phone: str,
        internal_ref: str,
        customer_name: str = '',
        narration: str = 'AgnicoEagle Recharge',
    ) -> dict:

        # ── TEST MODE: returns a GoPay-style URL without hitting the API ──
        # Set GOPAY_TEST_MODE = False in settings once you have real credentials
        if getattr(settings, 'GOPAY_TEST_MODE', True):
            logger.info('GoPay TEST MODE: simulating checkout for ref=%s', internal_ref)
            return {
                'success':      True,
                'checkout_url': f'https://sdk.gopayug.com/checkout/{internal_ref}',
                'provider_ref': internal_ref,
            }
        # ── END TEST MODE ──

        payload = {
            'merchant_id':   self.merchant_id,
            'amount':        int(amount),
            'currency':      'UGX',
            'reference':     internal_ref,
            'phone':         phone.lstrip('+'),
            'customer_name': customer_name,
            'description':   narration,
            'callback_url':  self.callback_url,
            'return_url':    self.return_url,
        }

        try:
            resp = requests.post(
                f'{GOPAY_BASE}/v1/checkout/create',
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()

            if resp.status_code in (200, 201) and data.get('success'):
                checkout_url = (
                    data.get('checkout_url') or
                    data.get('url') or
                    data.get('redirect_url')
                )
                txn_id = (
                    data.get('transaction_id') or
                    data.get('reference') or
                    internal_ref
                )
                logger.info('GoPay checkout created: ref=%s url=%s', internal_ref, checkout_url)
                return {
                    'success':      True,
                    'checkout_url': checkout_url,
                    'provider_ref': txn_id,
                }

            logger.error('GoPay checkout failed: %s %s', resp.status_code, data)
            return {'success': False, 'error': data.get('message', str(data))}

        except Exception as e:
            logger.error('GoPay checkout exception: %s', e)
            return {'success': False, 'error': str(e)}

    # ── Poll payment status ───────────────────────────────────────────────

    def get_status(self, reference: str) -> dict:
        """
        Poll the status of a transaction by internal reference.
        Returns dict with 'status': 'success' | 'failed' | 'pending'
        TODO: Update endpoint to match GoPay's actual status API.
        """
        try:
            resp = requests.get(
                f'{GOPAY_BASE}/v1/transaction/{reference}/status',
                headers=self._headers(),
                timeout=15,
            )
            data = resp.json()

            raw = (data.get('status') or data.get('payment_status') or '').lower()

            if raw in ('success', 'successful', 'completed', 'paid'):
                mapped = 'success'
            elif raw in ('failed', 'cancelled', 'expired', 'declined'):
                mapped = 'failed'
            else:
                mapped = 'pending'

            return {
                'success': True,
                'status':  mapped,
                'raw':     raw,
                'data':    data,
            }

        except Exception as e:
            logger.error('GoPay status check error: %s', e)
            return {'success': False, 'status': 'pending', 'error': str(e)}

    # ── Disbursement (withdrawal) ─────────────────────────────────────────

    def disburse(
        self,
        amount: Decimal,
        phone: str,
        recipient_name: str,
        internal_ref: str,
        provider: str = 'mtn',
    ) -> dict:
        """
        Send money to a recipient via GoPay disbursement API.
        TODO: Update endpoint and payload to match GoPay's disbursement docs.
        """
        payload = {
            'merchant_id':    self.merchant_id,
            'amount':         int(amount),
            'currency':       'UGX',
            'reference':      internal_ref,
            'phone':          phone.lstrip('+'),
            'recipient_name': recipient_name,
            'provider':       provider.upper(),
            'narration':      'AgnicoEagle Withdrawal',
        }

        try:
            resp = requests.post(
                f'{GOPAY_BASE}/v1/disbursement/send',
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
            data = resp.json()

            if resp.status_code in (200, 201, 202) and data.get('success'):
                provider_ref = (
                    data.get('transaction_id') or
                    data.get('reference') or
                    internal_ref
                )
                logger.info('GoPay disburse initiated: ref=%s phone=%s', internal_ref, phone)
                return {'success': True, 'provider_ref': provider_ref}

            logger.error('GoPay disburse failed: %s %s', resp.status_code, data)
            return {'success': False, 'error': data.get('message', str(data))}

        except Exception as e:
            logger.error('GoPay disburse exception: %s', e)
            return {'success': False, 'error': str(e)}