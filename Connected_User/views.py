from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction 
from .utils import XFlowAPI
from datetime import datetime
from rest_framework.permissions import AllowAny
import logging
logger = logging.getLogger(__name__)

from .models import (
    Users, BusinessVerification, Director, 
    BeneficialOwner, BusinessRepresentative,
    BankDetailsVerification, TermsOfServiceAcceptance
) 

from .serializers import (
    UsersSerializer, BusinessVerificationSerializer,
    DirectorSerializer, BeneficialOwnerSerializer,
    BusinessRepresentativeSerializer, BankDetailsVerificationSerializer,
    TermsOfServiceAcceptanceSerializer
)   

class UserViewSet(viewsets.ModelViewSet):
    queryset = Users.objects.all()
    serializer_class = UsersSerializer
    permission_classes = [AllowAny]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            user = serializer.save()
            xflow = XFlowAPI()
            xflow_response = xflow.create_connected_account(user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            transaction.set_rollback(True)
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        try:
            user = self.get_object()
            logger.info(f"Attempting to activate account for user: {user.email}")
            
            if not user.xflow_id:
                logger.error(f"User {user.email} does not have an X-Flow ID")
                return Response(
                    {'error': 'User does not have an X-Flow ID'}, 
                    status=status.HTTP_400_BAD_REQUEST
                ) 
            
            if user.is_activated:
                logger.info(f"User {user.email} is already activated")
                return Response(
                    {'message': 'Account is already activated'}, 
                    status=status.HTTP_200_OK
                )
            
            xflow = XFlowAPI() 
            xflow_response = xflow.activate_account(user)  
            logger.info(f"Successfully activated account for user: {user.email}")
            return Response({'status': 'success', 'message': 'Account activated successfully', 'data': xflow_response})
            
        except Exception as e:
            logger.error(f"Error activating account: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def configure_fee_plan(self, request, pk=None):
        user = self.get_object()  
        xflow = XFlowAPI()
        
        try:
            fee_plan_response = xflow.create_fee_plan(user.xflow_id)  # Pass the user's X-Flow ID
            return Response({
                'status': 'success',
                'message': 'Fee plan configured successfully',
                'data': fee_plan_response
            })
        except Exception as e:
            return Response({'error': str(e)}, status=400) 
        
class BusinessVerificationViewSet(viewsets.ModelViewSet):
    queryset = BusinessVerification.objects.all()
    serializer_class = BusinessVerificationSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            verification = serializer.save()
            xflow = XFlowAPI()
            xflow_response = xflow.verify_business(verification)
            
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            transaction.set_rollback(True)
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

class DirectorViewSet(viewsets.ModelViewSet):
    queryset = Director.objects.all()
    serializer_class = DirectorSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            director = serializer.save()
            xflow = XFlowAPI()
            xflow_response = xflow.add_director(director)
            
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            transaction.set_rollback(True)
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

class BeneficialOwnerViewSet(viewsets.ModelViewSet):
    queryset = BeneficialOwner.objects.all()
    serializer_class = BeneficialOwnerSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            owner = serializer.save()
            xflow = XFlowAPI()
            xflow_response = xflow.add_beneficial_owner(owner)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            transaction.set_rollback(True)
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

class BusinessRepresentativeViewSet(viewsets.ModelViewSet):
    queryset = BusinessRepresentative.objects.all()
    serializer_class = BusinessRepresentativeSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            representative = serializer.save()
            xflow = XFlowAPI()
            xflow_response = xflow.add_business_representative(representative)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            transaction.set_rollback(True)
            return Response({'error': str(e)},  status=status.HTTP_400_BAD_REQUEST)

class BankDetailsViewSet(viewsets.ModelViewSet):
    queryset = BankDetailsVerification.objects.all()
    serializer_class = BankDetailsVerificationSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            bank_details = serializer.save()
            try:
                xflow = XFlowAPI()
                xflow_response = xflow.add_bank_details(bank_details)
                bank_details.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
                
            except Exception as e:
                bank_details.delete()
                raise e 
            
        except Exception as e:
            transaction.set_rollback(True)
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class TermsOfServiceViewSet(viewsets.ModelViewSet):
    queryset = TermsOfServiceAcceptance.objects.all()
    serializer_class = TermsOfServiceAcceptanceSerializer
    permission_classes = [AllowAny]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        user_id = request.data.get('user')
        try:
            user = Users.objects.get(id=user_id)
            if TermsOfServiceAcceptance.objects.filter(user=user).exists():
                return Response({'message': 'Terms of Service already accepted'}, status=status.HTTP_200_OK)
            
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            ip_address = x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            
            tos_acceptance = TermsOfServiceAcceptance.objects.create(user=user, ip_address=ip_address, user_agent=user_agent, accepted_at=datetime.now())  # Capture the current time)

            xflow = XFlowAPI()
            xflow_response = xflow.accept_terms_of_service(tos_acceptance)
            serializer = self.get_serializer(tos_acceptance)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Users.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            transaction.set_rollback(True)
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)   
        