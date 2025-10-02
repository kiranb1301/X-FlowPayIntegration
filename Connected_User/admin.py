from django.contrib import admin
from .models import (
    Users, BusinessVerification, Director, 
    BeneficialOwner, BusinessRepresentative, 
    BankDetailsVerification, TermsOfServiceAcceptance
)

@admin.register(Users)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('id',"email", "business_type", "business_legal_name")
    list_filter = ("business_type",)
    search_fields = ("email", "business_legal_name", "brand_name", "doing_business_as")

@admin.register(BusinessVerification)
class BusinessVerificationAdmin(admin.ModelAdmin):
    list_display = ("user", "verification_type", "submitted_at")
    list_filter = ("verification_type", "submitted_at")
    search_fields = ("user__email", "verification_number")

@admin.register(Director)
class DirectorAdmin(admin.ModelAdmin):
    list_display = ("user", "name_on_pan", "is_beneficial_owner", "is_business_representative")
    list_filter = ("is_beneficial_owner", "is_business_representative")
    search_fields = ("user__email", "name_on_pan", "pan_number")

@admin.register(BeneficialOwner)
class BeneficialOwnerAdmin(admin.ModelAdmin):
    list_display = ("user", "name", "is_director", "is_business_representative")
    list_filter = ("is_director", "is_business_representative")
    search_fields = ("user__email", "name", "pan_number")

@admin.register(BusinessRepresentative)
class BusinessRepresentativeAdmin(admin.ModelAdmin):
    list_display = ("user", "name_on_pan", "is_director", "is_beneficial_owner")
    list_filter = ("is_director", "is_beneficial_owner")
    search_fields = ("user__email", "name_on_pan", "pan_number")

@admin.register(BankDetailsVerification)
class BankDetailsAdmin(admin.ModelAdmin):
    list_display = ("user", "account_holder_name", "account_number", "currency")
    list_filter = ("currency",)
    search_fields = ("user__email", "account_holder_name", "account_number")

@admin.register(TermsOfServiceAcceptance)
class TermsOfServiceAcceptanceAdmin(admin.ModelAdmin):
    list_display = ("user", "ip_address", "accepted_at")
    list_filter = ("accepted_at",)
    search_fields = ("user__email", "ip_address")
    readonly_fields = ("accepted_at", "ip_address", "user_agent")