from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import action, api_view
from .models import Partner,Receivable
from .serializers import PartnerSerializer, ReceivableSerializer
from Connected_User.utils import XFlowAPI
import logging
from django.http import JsonResponse
from django.views import View
from .models import Users  # Adjust the import based on your project structure
from django.views.decorators.csrf import csrf_exempt
logger = logging.getLogger(__name__)
from django.middleware.csrf import get_token

@api_view(['POST'])
def add_partner(request, user_id):
    """
    Add a partner on behalf of the connected user.
    """
    serializer = PartnerSerializer(data=request.data)
    if serializer.is_valid():
        # Create the partner instance but do not save it yet
        partner = serializer.save(user_id=user_id)  # Set the user_id here

        try:
            xflow = XFlowAPI()
            xflow_response = xflow.add_partner(partner)  # Call the method to add partner to X-Flow
            
            # Check if the response is successful
           
            partner.xflow_id = xflow_response.get('id')  # Save the X-Flow ID
            partner.save()  # Save the partner instance
            return Response({"status": "success", "data": xflow_response}, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.error(f"Error adding partner: {str(e)}")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def create_receivable(request, partner_id):
    """
    Create a receivable for a specified partner.
    """
    try:
        partner = Partner.objects.get(id=partner_id)  # Get the partner by ID
        serializer = ReceivableSerializer(data=request.data)  # Validate incoming data
        serializer.is_valid(raise_exception=True)  # Validate the data

        # Create a Receivable instance but do not save it yet
        receivable = serializer.save(partner=partner)  # Associate the partner

        # Call the XFlowAPI to create the receivable
        xflow = XFlowAPI()
        response_data = xflow.create_receivable(receivable)  # Call the method to create receivable

        confirmation_response = xflow.confirm_receivable(receivable)
        logger.info(f"Confirmation Response: {confirmation_response}")

        # Optionally, you can check the status here or return a response indicating the process
        return Response({"status": "success", "data": response_data}, status=status.HTTP_201_CREATED)

    except Partner.DoesNotExist:
        return Response({"error": "Partner not found."}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"Error creating receivable: {str(e)}")
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST) 
    

class GetBalanceView(View):
    def get(self, request, user_id):
        """Retrieve the balance for a specific user."""
        try:
            user = Users.objects.get(id=user_id)  # Fetch user by ID
            xflow_api = XFlowAPI()
            balance = xflow_api.get_balance(user)
            return JsonResponse(balance, status=200)
        except Users.DoesNotExist:
            return JsonResponse({"error": "User not found"}, status=404)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

  # Apply the decorator here
class ReconcileReceivableView(View):
    def post(self, request, user_id, receivable_id):
        """Reconcile a receivable for a specific user."""
        amount = request.POST.get('amount')  # Get amount from POST data
        if not amount:
            return JsonResponse({"error": "Amount is required"}, status=400)

        try:
            user = Users.objects.get(id=user_id)  # Fetch user by ID 
            receivable = Receivable.objects.get(id=receivable_id)
            xflow_api = XFlowAPI()
            response = xflow_api.reconcile_receivable(user, receivable, amount)
            return JsonResponse(response, status=200)
        except Users.DoesNotExist:
            return JsonResponse({"error": "User not found"}, status=404)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500) 
        
def get_csrf_token(request):
    """Return the CSRF token for the current session."""
    csrf_token = get_token(request)
    return JsonResponse({'csrfToken': csrf_token}) 

@api_view(['GET'])
def get_quote_view(request):
    buy_amount = request.query_params.get('buy_amount')
    buy_currency = request.query_params.get('buy_currency')
    sell_amount = request.query_params.get('sell_amount')
    sell_currency = request.query_params.get('sell_currency')
    quote_type = request.query_params.get('type', 'payout_fx')  

    if not buy_currency or not sell_currency:
        return Response({"error": "Both buy.currency and sell.currency are required."}, status=status.HTTP_400_BAD_REQUEST)

    xflow_api = XFlowAPI()

    try:
        quote = xflow_api.get_quote(buy_amount, buy_currency, sell_amount, sell_currency, quote_type)
        return Response(quote, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Error retrieving quote: {str(e)}")
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ManualPayoutDetailsTestView(APIView):
    def get(self, request):
        payout_id = request.query_params.get('payout_id')
        user_id = request.query_params.get('user_id')
        
        if not payout_id:
            return Response(
                {"error": "payout_id query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not user_id:
            return Response(
                {"error": "user_id query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = Users.objects.get(pk=user_id)
        except Users.DoesNotExist:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            xflow_api = XFlowAPI()
            payout_details = xflow_api.get_payout_details(payout_id, user)
            return Response(
                {"payout_details": payout_details},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            ) 

class PayoutListTestView(APIView):
    def get(self, request, user_id):
        status_filter = request.query_params.get('status')
        
        try:
            user = Users.objects.get(pk=user_id) 
            
        except Users.DoesNotExist:
            return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            xflow_api = XFlowAPI()
            payout_list = xflow_api.list_payouts(user, status=status_filter)
            return Response({"payouts": payout_list}, status=status.HTTP_200_OK) 
        
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)  