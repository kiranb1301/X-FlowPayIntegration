from django.db import models
from django.core.validators import URLValidator, FileExtensionValidator
from django.core.exceptions import ValidationError
from django.db.models import Q

class Users(models.Model):
    BUSINESS_TYPE_CHOICES = [
        ("Private Limited Company", "Private Limited Company"),
        ("Public Limited Company", "Public Limited Company"),
        ("Limited Liability Partnership", "Limited Liability Partnership"),
        ("Partnership", "Partnership"),
        ("Sole Proprietorship", "Sole Proprietorship"),   
    ] 
    
    xflow_id = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(unique=True, help_text="User's email address", max_length=254) 
    business_type = models.CharField(max_length=50, choices=BUSINESS_TYPE_CHOICES, help_text="The legal name of the business")
    business_legal_name = models.CharField(max_length=255, help_text="The legal name of the business.")
    brand_name = models.CharField(max_length=255, blank=True, null=True, help_text="The brand name or name used for invoicing purposes.")
    doing_business_as = models.CharField(max_length=255, blank=True, null=True, help_text="Alias name or DBA name (Doing Business As).")
    is_activated = models.BooleanField(default=False)
    activated_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    def __str__(self):
        return self.email

class BusinessVerification(models.Model): 
    
    VERIFICATION_TYPE_CHOICES = [
        ("PAN", "PAN"),
        ("GSTIN", "GSTIN"),
        ("CIN", "CIN"),
    ] 
    
    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name="verifications")
    verification_type = models.CharField(max_length=10, choices=VERIFICATION_TYPE_CHOICES, help_text="Type of business verification: PAN, GSTIN, or CIN.")
    verification_number = models.CharField(max_length=50, blank=True, null=True, help_text="Number for PAN, GSTIN, or CIN.")
    verification_file = models.FileField(
        upload_to='documents/business_verifications/',
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])], null=True
    ) 
    
    business_description = models.TextField(blank=True, help_text="A brief description of the business.")
    business_url = models.URLField(blank=True, null=True, validators=[URLValidator()], help_text="Provide the URL link for the business (optional).")
    submitted_at = models.DateTimeField(auto_now_add=True)
    
    def clean(self):
        if not self.verification_number and not self.verification_file:
            raise ValidationError("You must provide either a number or a file for verification.")
        
        if self.verification_number and self.verification_file:
            raise ValidationError("You cannot provide both a number and a file. Choose one.")

        if self.business_url and not self.business_url.startswith(("http://", "https://")):
            raise ValidationError("The URL must start with http:// or https://.")

    def __str__(self):
        return f"{self.user.email} - {self.verification_type}"


class Director(models.Model):
    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name="company_directors") 
    name_on_pan = models.CharField(max_length=255)
    pan_number = models.CharField(max_length=10, null=True, blank=True)
    pan_file = models.FileField(
        upload_to='documents/pan_cards/',
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])]
    )
    is_beneficial_owner = models.BooleanField(default=False)
    is_business_representative = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Director: {self.name_on_pan}" 
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['pan_number'],
                name='unique_pan_number_director',
                condition=~Q(pan_number=None)
            )
        ] 

class BeneficialOwner(models.Model):
    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name="beneficial_directors") 
    name = models.CharField(max_length=255)
    
    pan_number = models.CharField(max_length=10, null=True, blank=True)
    pan_file = models.FileField(
        upload_to='documents/pan_cards/',
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])]
    )

    passport_file = models.FileField(
        upload_to='documents/passports/',
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])]
    )
    
    is_director = models.BooleanField(default=False)
    is_business_representative = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Beneficial Owner: {self.name}" 
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['pan_number'],
                name='unique_pan_number_beneficial',
                condition=~Q(pan_number=None)
            )
        ]

class BusinessRepresentative(models.Model):
    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name="business_representatives") 
    name_on_pan = models.CharField(max_length=255)
    pan_number = models.CharField(max_length=10, null=True, blank=True)
    pan_file = models.FileField(upload_to="documents/pan_cards/", null=True, blank=True)

    is_director = models.BooleanField(default=False)
    is_beneficial_owner = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Business Representative: {self.name_on_pan}" 
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['pan_number'],
                name='unique_pan_number_representative',
                condition=~Q(pan_number=None)
            )
        ]

class BankDetailsVerification(models.Model):
    ACCOUNT_CURRENCY_CHOICES = [
        ("INR", "INR"),
        ("USD", "USD (EEFC)"),
    ] 
    
    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name="bank_details")
    currency = models.CharField(max_length=10, choices=ACCOUNT_CURRENCY_CHOICES)
    account_holder_name = models.CharField(max_length=255)
    account_number = models.CharField(max_length=20)  # Changed from BigIntegerField to CharField
    ifsc_code = models.CharField(max_length=50, blank=True, null=True)
    bic_code = models.CharField(max_length=11, blank=True, null=True)
    bank_statement_file = models.FileField(
        upload_to='documents/bank_statements/',
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])],
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'bank_details_verification'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.account_holder_name}"
    
    
class TermsOfServiceAcceptance(models.Model):
    user = models.ForeignKey(Users, on_delete=models.CASCADE)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    accepted_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Terms of Service Acceptance"
        verbose_name_plural = "Terms of Service Acceptances"
    
    def __str__(self):
        return f"{self.user.email} - {self.accepted_at}"
    
    
class Payout(models.Model):
    user = models.ForeignKey(Users, on_delete=models.CASCADE)
    payout_id = models.CharField(max_length=255, unique=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=50)
    arrival_date = models.DateTimeField()
    payment_advice = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    
    
    