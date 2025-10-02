from rest_framework import serializers
from .models import Partner, Receivable 

class PartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partner
        fields = [
            'id', 
            'legal_name', 
            'email', 
            'physical_address_line1', 
            'physical_address_city', 
            'physical_address_state', 
            'physical_address_country', 
            'physical_address_postal_code', 
            'nickname', 
            'contact_person_name', 
            'mobile_number', 
            'type'
        ] 
        read_only_fields = ('x_flow_id',)

    def validate_email(self, value):
        """
        Validate that the email is unique and properly formatted.
        """
        if Partner.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def validate_physical_address_postal_code(self, value):
        """
        Validate that the postal code is numeric and of a valid length.
        """
        if not value.isdigit() or len(value) < 5 or len(value) > 10:
            raise serializers.ValidationError("Postal code must be numeric and between 5 to 10 digits.")
        return value

    def validate_mobile_number(self, value):
        """
        Validate that the mobile number is numeric and of a valid length.
        """
        if not value.isdigit() or len(value) < 10 or len(value) > 15:
            raise serializers.ValidationError("Mobile number must be numeric and between 10 to 15 digits.")
        return value

    def validate(self, attrs):
        """
        Additional validations that involve multiple fields can be added here.
        """
        if attrs['type'] not in dict(Partner.PARTNER_TYPE_CHOICES).keys():
            raise serializers.ValidationError("Invalid partner type selected.")
        
        return attrs

class ReceivableSerializer(serializers.ModelSerializer):
    class Meta:
        model = Receivable
        fields = [
            'account_id',
            'amount_maximum_reconcilable',
            'currency',
            'invoice_amount',
            'invoice_creation_date',
            'invoice_currency',
            'invoice_document',
            'invoice_due_date',
            'invoice_reference_number',
            'purpose_code',
            'transaction_type',
        ]