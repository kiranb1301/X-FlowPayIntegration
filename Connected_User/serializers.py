from rest_framework import serializers
from .models import Users, BusinessVerification, Director, BeneficialOwner, BusinessRepresentative, BankDetailsVerification, TermsOfServiceAcceptance
from django.conf import settings 
from django.core.validators import FileExtensionValidator,URLValidator
import re 

class UsersSerializer(serializers.ModelSerializer): 
    
    class Meta:
        model = Users
        fields = ['id', 'email', 'business_type', 'business_legal_name', 
                 'brand_name', 'doing_business_as','is_activated','activated_at']
        read_only_fields = ('x_flow_id',) 
        
    def validate_email(self, value):
        if Users.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already registered.")
        return value

class BusinessVerificationSerializer(serializers.ModelSerializer):
    VERIFICATION_TYPES = ['PAN', 'GSTIN', 'CIN']
    
    verification_file = serializers.FileField(required=False, validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])])
    verification_number = serializers.CharField(required=False, max_length=255)
    verification_type = serializers.ChoiceField(choices=VERIFICATION_TYPES)

    class Meta:
        model = BusinessVerification
        fields = [
            'id', 'user', 'verification_type',
            'verification_number', 'verification_file', 'business_description',
            'business_url'
        ]

    def validate(self, data):
    
        has_number = bool(data.get('verification_number'))
        has_file = bool(data.get('verification_file'))

        if has_number == has_file:
            raise serializers.ValidationError("Please provide either verification number or file, not both or neither")

        if has_number:
            self._validate_verification_number(data['verification_type'], data['verification_number'])

        if has_file:
            self._validate_file_size(data['verification_file'])

        return data

    def _validate_verification_number(self, v_type, number):
       
        if v_type == 'PAN':
            if not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', number):
                raise serializers.ValidationError({'verification_number': 'Invalid PAN format. Must be like ABCDE1234F'})

        elif v_type == 'GSTIN':
            if not re.match(r'^\d{2}[A-Z]{5}\d{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$', number):
                raise serializers.ValidationError({'verification_number': 'Invalid GSTIN format'})

        elif v_type == 'CIN':
            if not re.match(r'^[A-Z]{1}\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}$', number):
                raise serializers.ValidationError({'verification_number': 'Invalid CIN format'})

    def _validate_file_size(self, file):
        max_size = 10 * 1024 * 1024  
        if file.size > max_size:
            raise serializers.ValidationError({'verification_file': 'File size cannot exceed 10MB'})

class DirectorSerializer(serializers.ModelSerializer):
    name_on_pan = serializers.CharField(max_length=255, required=False)
    pan_number = serializers.CharField(max_length=10, required=False)
    pan_file = serializers.FileField(required=False)

    class Meta:
        model = Director
        fields = ['id', 'user', 'name_on_pan', 'pan_number', 'pan_file',
                 'is_beneficial_owner', 'is_business_representative', 'created_at']
        
    def validate(self, data):
        has_pan_details = bool(data.get('name_on_pan') and data.get('pan_number'))
        has_pan_file = bool(data.get('pan_file'))

        if has_pan_details == has_pan_file:  
            raise serializers.ValidationError("Please provide either both name_on_pan and pan_number OR just pan_file")

        if has_pan_file:
            if data['pan_file'].size > settings.MAX_UPLOAD_SIZE:
                raise serializers.ValidationError({'pan_file': 'File size too large. Maximum size is 10MB.'})
                
        if has_pan_details:
            pan_number = data['pan_number']
            if not len(pan_number) == 10:
                raise serializers.ValidationError({"pan_number": "PAN number must be 10 characters long."})  
            
            if not (pan_number[:5].isalpha() and pan_number[5:9].isdigit() and pan_number[9].isalpha()):
                raise serializers.ValidationError({"pan_number": "Invalid PAN number format."}) 
            
            if Director.objects.filter(pan_number=pan_number).exists():
                raise serializers.ValidationError({"pan_number": "This PAN number is already registered."})
            data['pan_number'] = pan_number.upper()

        return data

class BeneficialOwnerSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=255, required=False)
    pan_number = serializers.CharField(max_length=10, required=False)
    pan_file = serializers.FileField(required=False)
    passport_file = serializers.FileField(required=False)

    class Meta:
        model = BeneficialOwner
        fields = ['id', 'user', 'name', 'pan_number', 'pan_file',
                 'passport_file', 'is_director', 'is_business_representative',
                 'created_at']
        
    def validate(self, data):
        has_pan_details = bool(data.get('pan_number') and data.get('name'))
        has_pan_file = bool(data.get('pan_file'))
        has_passport = bool(data.get('passport_file'))

        if not (has_pan_details or has_pan_file or has_passport):
            raise serializers.ValidationError(
                "Please provide either: "
                "1. Both PAN number and name, or "
                "2. PAN file, or "
                "3. Passport file"
            )

        if has_pan_file:
            self._validate_file_size(data['pan_file'])
        if has_passport:
            self._validate_file_size(data['passport_file'])

        if pan_number := data.get('pan_number'):
            if not len(pan_number) == 10:
                raise serializers.ValidationError({
                    "pan_number": "PAN number must be 10 characters long."
                })
            if not (pan_number[:5].isalpha() and pan_number[5:9].isdigit() and pan_number[9].isalpha()):
                raise serializers.ValidationError({
                    "pan_number": "Invalid PAN number format."
                })
            data['pan_number'] = pan_number.upper()

        return data

    def _validate_file_size(self, file):
        if file and file.size > settings.MAX_UPLOAD_SIZE:
            raise serializers.ValidationError('File size cannot exceed 10MB.')

class BusinessRepresentativeSerializer(serializers.ModelSerializer):
    name_on_pan = serializers.CharField(max_length=255, required=False)
    pan_number = serializers.CharField(max_length=10, required=False)
    pan_file = serializers.FileField(required=False)

    class Meta:
        model = BusinessRepresentative
        fields = ['id', 'user', 'name_on_pan', 'pan_number', 'pan_file',
                 'is_director', 'is_beneficial_owner', 'created_at']
        
    def validate(self, data):
        has_pan_details = bool(data.get('name_on_pan') and data.get('pan_number'))
        has_pan_file = bool(data.get('pan_file'))

        if has_pan_details == has_pan_file:  
            raise serializers.ValidationError(
                "Please provide either both name_on_pan and pan_number OR just pan_file"
            )

        if has_pan_file:
            if data['pan_file'].size > settings.MAX_UPLOAD_SIZE:
                raise serializers.ValidationError({
                    'pan_file': 'File size too large. Maximum size is 10MB.'
                })

        if has_pan_details:
            pan_number = data['pan_number']
            if not len(pan_number) == 10:
                raise serializers.ValidationError({
                    "pan_number": "PAN number must be 10 characters long."
                })
            if not (pan_number[:5].isalpha() and pan_number[5:9].isdigit() and pan_number[9].isalpha()):
                raise serializers.ValidationError({
                    "pan_number": "Invalid PAN number format."
                })
            if BusinessRepresentative.objects.filter(pan_number=pan_number).exists():
                raise serializers.ValidationError({
                    "pan_number": "This PAN number is already registered."
                })
            data['pan_number'] = pan_number.upper()

        return data

class BankDetailsVerificationSerializer(serializers.ModelSerializer):
    bank_statement_file = serializers.FileField(required=False)
    class Meta:
        model = BankDetailsVerification
        fields = ['id', 'user', 'currency', 'account_holder_name',
                 'account_number', 'ifsc_code', 'bic_code',
                 'bank_statement_file', 'created_at']

    def validate(self, data):
        currency = data.get('currency')
        if currency == 'INR':
            if not data.get('ifsc_code'):
                raise serializers.ValidationError({"ifsc_code": "IFSC code is required for INR accounts."})
            data['bic_code'] = None
            data['bank_statement_file'] = None
            
        elif currency == 'USD':
            if not data.get('bic_code'):
                raise serializers.ValidationError({"bic_code": "BIC/SWIFT code is required for USD accounts."})
            if not data.get('bank_statement_file'):
                raise serializers.ValidationError({"bank_statement_file": "Bank statement is required for USD accounts."})
            data['ifsc_code'] = None

        else:
            raise serializers.ValidationError({"currency": "Currency must be either 'INR' or 'USD'."})

        return data

    def validate_account_number(self, value):
        if not value:
            raise serializers.ValidationError("Account number is required.")
        
        if not str(value).isdigit():
            raise serializers.ValidationError("Account number must contain only digits.")
            
        if len(str(value)) > 20:
            raise serializers.ValidationError("Account number cannot exceed 20 digits.")
            
        if len(str(value)) < 8:
            raise serializers.ValidationError("Account number must be at least 8 digits.")
            
        return value

    def validate_ifsc_code(self, value):
        if value:
            if not len(value) == 11:
                raise serializers.ValidationError("IFSC code must be 11 characters long.")
            
            if not value[:4].isalpha() or not value[4:].isalnum():
                raise serializers.ValidationError("Invalid IFSC code format. Must be like HDFC0001234.")
            
            return value.upper()
        return value

    def validate_bic_code(self, value):
        if value:
            if not (8 <= len(value) <= 11):
                raise serializers.ValidationError("BIC/SWIFT code must be between 8 and 11 characters.")
            
            if not value[:6].isalpha():
                raise serializers.ValidationError("First 6 characters of BIC code must be letters.")
            
            if not value[6:].isalnum():
                raise serializers.ValidationError("Invalid BIC code format.")
            
            return value.upper()
        return value
    
    def validate_bank_statement_file(self, value):
        if value:
            if value.size > settings.MAX_UPLOAD_SIZE:
                raise serializers.ValidationError('File size cannot exceed 10MB.')
            
            allowed_extensions = ['pdf', 'jpg', 'jpeg', 'png']
            file_extension = value.name.split('.')[-1].lower()
            if file_extension not in allowed_extensions:
                raise serializers.ValidationError(f'Invalid file type. Allowed types are: {", ".join(allowed_extensions)}')
            
        return value

    def validate_account_holder_name(self, value):
        if not value:
            raise serializers.ValidationError("Account holder name is required.")
        
        if len(value) > 100:
            raise serializers.ValidationError("Account holder name cannot exceed 100 characters.")
        
        return value.strip()

class TermsOfServiceAcceptanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = TermsOfServiceAcceptance
        fields = ['id', 'user', 'ip_address', 'user_agent', 'accepted_at']
        read_only_fields = ['accepted_at']  
    