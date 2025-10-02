from django.db import models
from Connected_User.models import Users

class Partner(models.Model):
    PARTNER_TYPE_CHOICES = [
        ("Private Limited Company", "Private Limited Company"),
        ("Public Limited Company", "Public Limited Company"),
        ("Limited Liability Partnership", "Limited Liability Partnership"),
        ("Partnership", "Partnership"),
        ("Sole Proprietorship", "Sole Proprietorship"),
    ] 
    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name='partners') 
    xflow_id = models.CharField(max_length=50, blank=True, null=True)
    legal_name = models.CharField(max_length=255)
    email = models.EmailField()
    physical_address_line1 = models.CharField(max_length=255)
    physical_address_city = models.CharField(max_length=100)
    physical_address_state = models.CharField(max_length=100)
    physical_address_country = models.CharField(max_length=100)
    physical_address_postal_code = models.CharField(max_length=20)
    nickname = models.CharField(max_length=255)
    contact_person_name = models.CharField(max_length=255)
    mobile_number = models.CharField(max_length=20)
    type = models.CharField(max_length=50, choices=PARTNER_TYPE_CHOICES, default='partner')  # Default type

    def __str__(self):
        return self.nickname

class Receivable(models.Model):
    # Define choices for purpose codes
    PURPOSE_CODE_CHOICES = [
        ('P1001', 'Consulting Services'),
        ('P1002', 'Legal Services'),
        ('P1003', 'Marketing Services'),
        ('P1004', 'Financial Services'),
        ('P1005', 'IT Services'),
        ('P0804', 'Repair and maintenance of computer and software'),
        ('P1006',  'Business and management consultancy and public relations services')
    ]

    # Define choices for transaction types
    TRANSACTION_TYPE_CHOICES = [
        ('goods', 'Goods'),
        ('services', 'Services'),
        ('software', 'Software'),
    ]
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name='receivables')
    account_id = models.CharField(max_length=255)  
    receivable_id = models.CharField(max_length=255, null=True,blank=True) 
    xflow_payout_id = models.CharField(max_length=255, null=True, blank=True)
    
    amount_maximum_reconcilable = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3)  # e.g., 'USD'
    
    # Invoice fields
    invoice_amount = models.DecimalField(max_digits=10, decimal_places=2)
    invoice_creation_date = models.DateField()
    invoice_currency = models.CharField(max_length=3)  # e.g., 'USD'
    invoice_document = models.FileField(upload_to='documents/invoice_documents/')  # Store the actual document
    invoice_due_date = models.DateField()
    invoice_reference_number = models.CharField(max_length=255)

    purpose_code = models.CharField(max_length=50, choices=PURPOSE_CODE_CHOICES)
    transaction_type = models.CharField(max_length=50, choices=TRANSACTION_TYPE_CHOICES)

    def __str__(self):
        return f"Receivable {self.invoice_reference_number} for Account {self.account_id}"

