from django.urls import path
from .views import add_partner, create_receivable, get_quote_view, GetBalanceView, ReconcileReceivableView, get_csrf_token, ManualPayoutDetailsTestView,PayoutListTestView

urlpatterns = [
    path('users/<int:user_id>/partners/', add_partner, name='add_partner'),
    path('partners/<int:partner_id>/receivables/', create_receivable, name='create_receivable'),  # URL for creating a receivable   # Add this line
    path('quotes/', get_quote_view, name='get_quote'),  # URL for retrieving a quote 
    path('balance/<int:user_id>/', GetBalanceView.as_view(), name='get_balance'),
    path('reconcile/<int:user_id>/<int:receivable_id>/', ReconcileReceivableView.as_view(), name='reconcile_receivable'), 
    path('payout-details/', ManualPayoutDetailsTestView.as_view(), name='get_payout_details'), 
    path('payout-list/<int:user_id>/', PayoutListTestView.as_view(), name='payout_list_test'),
    path('get-csrf-token/', get_csrf_token, name='get_csrf_token'),  # Add this line
]

