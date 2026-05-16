import logging
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import InvestmentProduct, UserInvestment
from .serializers import InvestmentProductSerializer, BuyInvestmentSerializer, UserInvestmentSerializer
from .tasks import distribute_commissions

logger = logging.getLogger(__name__)

def ok(data, code=status.HTTP_200_OK):
    return Response({'success': True, **data}, status=code)

def err(msg, errors=None, code=status.HTTP_400_BAD_REQUEST):
    payload = {'success': False, 'message': msg}
    if errors: payload['errors'] = errors
    return Response(payload, status=code)


class ProductListView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        qs = InvestmentProduct.objects.filter(is_active=True)
        category = request.query_params.get('category')
        if category: qs = qs.filter(category=category)
        limit = request.query_params.get('limit')
        if limit:
            try: qs = qs[:int(limit)]
            except: pass
        s = InvestmentProductSerializer(qs, many=True, context={'request': request})
        return ok({'results': s.data, 'count': len(s.data)})


class BuyInvestmentView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        s = BuyInvestmentSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return err('Purchase failed.', errors=s.errors)
        product = s.validated_data['product']
        shares  = s.validated_data['shares']
        amount  = s.validated_data['amount']
        user    = request.user
        with transaction.atomic():
            from apps.accounts.models import UserProfile
            locked_user = UserProfile.objects.select_for_update().get(pk=user.pk)
            if locked_user.balance < amount:
                return err(
                    f'Insufficient balance. Need UGX {amount:,.0f}, have UGX {locked_user.balance:,.0f}.',
                    code=status.HTTP_402_PAYMENT_REQUIRED)
            locked_user.balance -= amount
            locked_user.save(update_fields=['balance'])
            today    = timezone.now().date()
            end_date = today + timezone.timedelta(days=product.duration_days)
            investment = UserInvestment.objects.create(
                user=locked_user, product=product, shares=shares,
                amount_paid=amount, start_date=today, end_date=end_date, status='active')
        distribute_commissions.delay(investment.id)
        return ok({'message': f'Successfully invested in {product.name}!',
                   'investment': UserInvestmentSerializer(investment).data},
                  code=status.HTTP_201_CREATED)


class MyInvestmentsView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        qs = UserInvestment.objects.select_related('product').filter(
            user=request.user, status='active').order_by('-created_at')
        return ok({'results': UserInvestmentSerializer(qs, many=True).data, 'count': qs.count()})


class InvestmentHistoryView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        qs = UserInvestment.objects.select_related('product').filter(user=request.user)
        sf = request.query_params.get('status')
        if sf: qs = qs.filter(status=sf)
        return ok({'results': UserInvestmentSerializer(qs, many=True).data, 'count': qs.count()})