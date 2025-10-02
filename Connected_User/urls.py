from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet,
    BusinessVerificationViewSet,
    DirectorViewSet,
    BeneficialOwnerViewSet,
    BusinessRepresentativeViewSet,
    BankDetailsViewSet,
    TermsOfServiceViewSet
)

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'business-verification', BusinessVerificationViewSet)
router.register(r'directors', DirectorViewSet)
router.register(r'beneficial-owners', BeneficialOwnerViewSet)
router.register(r'business-representatives', BusinessRepresentativeViewSet)
router.register(r'bank-details', BankDetailsViewSet)
router.register(r'tos-acceptance', TermsOfServiceViewSet, basename='tos-acceptance')

urlpatterns = [
    path('api/', include(router.urls)),
] 
 