from django.contrib import admin

# Register your models here.
from .models import Partner, Receivable

@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('id','legal_name', 'email', 'nickname', 'contact_person_name', 'mobile_number','type')
    search_fields = ('legal_name', 'email', 'nickname')
    list_filter = ('type',)
    ordering = ('legal_name',) 
    
@admin.register(Receivable)
class ReceivableAdmin(admin.ModelAdmin):
    list_display = ('id','invoice_reference_number', 'partner', 'amount_maximum_reconcilable', 'currency', 'invoice_due_date', 'transaction_type')
    list_filter = ('partner', 'currency', 'transaction_type', 'purpose_code')
    search_fields = ('invoice_reference_number', 'partner__nickname', 'partner__legal_name')
    ordering = ('-invoice_due_date',)



# Optionally, you can customize the admin interface further as needed.

