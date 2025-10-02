import requests
import logging
from django.conf import settings
from .models import (
    Users, BusinessVerification, Director, 
    BeneficialOwner, BusinessRepresentative,
    BankDetailsVerification, TermsOfServiceAcceptance,
    
) 
from Manage_Partener.models import Partner, Receivable

import json
import datetime
logger = logging.getLogger(__name__)

class XFlowAPI:
    def __init__(self):
        self.base_url = "https://api.xflowpay.com/v1/"
        self.token = f"Bearer {settings.X_FLOW_TOKEN}"
    
    def get_headers(self):
        """Base headers for X-Flow API requests"""
        return {
            'Authorization': self.token,
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def create_connected_account(self, user: Users):
        """Create connected account based on Users model"""
        endpoint = f"{self.base_url}accounts"
        
        payload = {
            "type": "user",
            "business_details": {
                "type": self._convert_business_type(user.business_type),
                "email": user.email,
                "legal_name": user.business_legal_name,
                "dba": user.doing_business_as or user.brand_name or "",
                "physical_address": {
                    "country": "IN"
                }
            }
        }
        
        try:
            print("Sending payload to X-Flow:", json.dumps(payload, indent=2))
            response = requests.post(
                endpoint,
                headers=self.get_headers(),
                json=payload
            )
            
            print(f"Response Status: {response.status_code}")
            print(f"Response Body: {response.text}")
            
            if response.status_code not in [200, 201]:
                logger.error(f"X-Flow API Error: {response.text}")
                raise Exception(f"Failed to create connected account: {response.text}")
            
            response_data = response.json()
            user.xflow_id = response_data.get('id')
            user.save()
            
            return response_data
            
        except Exception as e:
            logger.error(f"Error creating connected account: {str(e)}")
            raise

    def _convert_business_type(self, business_type):
        """Convert Django business type to X-Flow business type"""
        mapping = {
            "Private Limited Company": "company",
            "Public Limited Company": "company",
            "Limited Liability Partnership": "limited_liability_partnership",
            "Partnership": "partnership",
            "Sole Proprietorship": "sole_proprietor"
        }
        return mapping.get(business_type, business_type.lower())

    def verify_business(self, verification: BusinessVerification):
        """Submit business verification to X-Flow"""
        if not verification.user.xflow_id:
            raise Exception("User does not have an X-Flow ID") 
        
        accounts_endpoint = f"{self.base_url}accounts/{verification.user.xflow_id}"
        
        try:
            headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Xflow-Account': verification.user.xflow_id
                } 
            # Prepare base payload
            payload = {
                "business_details": {
                    "ids": {}
                }
            }
            # Handle file upload if provided
            if verification.verification_file:
                files_endpoint = f"{self.base_url}files"
                file_headers = {
                    'Authorization': self.token,
                    'Xflow-Account': verification.user.xflow_id
                }
                
                files = {
                    'file': (
                        verification.verification_file.name, 
                        verification.verification_file, 
                        'application/octet-stream'
                    ),
                    'payload': (None, json.dumps({
                        "purpose": "tax_document"
                    }))
                }
                
                file_response = requests.post(
                    files_endpoint,
                    headers=file_headers,
                    files=files
                )
                
                print(f"File Upload Response: {file_response.status_code}")
                print(f"File Upload Body: {file_response.text}")
                
                file_response.raise_for_status()
                file_id = file_response.json().get('id')
                
                payload["supporting_documentation"] = {
                    "id_document": file_id
                }
               
            # Handle verification number
            elif verification.verification_number:

                if verification.verification_type == "PAN":
                    payload["business_details"]["ids"]["tax"] = verification.verification_number.strip()
                elif verification.verification_type == "GSTIN":
                    payload["business_details"]["ids"]["tax_gst"] = verification.verification_number.strip()
                elif verification.verification_type == "CIN":
                    payload["business_details"]["ids"]["business"] = verification.verification_number.strip()
                
            if verification.business_description:
                    payload["business_details"]["product_description"] = verification.business_description  
                    
            if verification.business_url:
                    payload["business_details"]["website"] = verification.business_url 
                    
            else:
                raise Exception("Either verification file or verification number is required")

            print("Account Update Endpoint:", accounts_endpoint)
            print("Headers:", headers)
            print("Payload:", json.dumps(payload, indent=2))
            
            response = requests.post(
                accounts_endpoint,
                headers=headers,
                json=payload
            )
            
            print(f"Business Verification API Response Status: {response.status_code}")
            print(f"Business Verification API Response Body: {response.text}")
            
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Error adding business verification: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to add business verification: {str(e)}")

    def add_director(self, director: Director): 
        if not director.user.xflow_id:
            raise Exception("User does not have an X-Flow ID") 
        persons_endpoint = f"{self.base_url}persons"
        try:  
            headers = {
            'Authorization': self.token,
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            'Xflow-Account': director.user.xflow_id
            }
            
            payload = {
                "relationship": {
                    "director": True
                }
            }
            
            if director.pan_file:
                files_endpoint = f"{self.base_url}files"
                file_headers = {
                    'Authorization': self.token,
                    'Xflow-Account': director.user.xflow_id
                }
                
                # Prepare file upload with correct format
                files = {
                    'file': (director.pan_file.name, director.pan_file, 'application/octet-stream'),
                    'payload': (None, json.dumps({
                        "purpose": "identity_document"
                    }))
                }
                
                file_response = requests.post(
                    files_endpoint,
                    headers=file_headers,
                    files=files
                ) 
                
                print(f"File Upload Response: {file_response.status_code}")
                print(f"File Upload Body: {file_response.text}")
            
                file_response.raise_for_status()
                file_id = file_response.json().get('id') 
                
                payload["supporting_documentation"] = {
                    "id_document": file_id
                } 
                
            elif director.pan_number:
                payload["supporting_ids"] = {
                    "tax": director.pan_number.strip()
                }
                payload["full_name"] = director.name_on_pan.strip() 
                
            else:
                raise Exception("Either PAN file or PAN number is required")

            if director.is_beneficial_owner:
                payload["relationship"]["owner"] = True  
                
            if director.is_business_representative:
                payload["relationship"]["representative"] = True

            print("Person Creation Endpoint:", persons_endpoint)
            print("Person Creation Headers:", headers)
            print("Person Creation Payload:", json.dumps(payload, indent=2))
            
            response = requests.post(
                persons_endpoint,
                headers=headers,
                json=payload
            )
        
            print(f"Director API Response Status: {response.status_code}")
            print(f"Director API Response Body: {response.text}")
            
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Error adding director: {str(e)}")

            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to add director: {str(e)}")

    def add_beneficial_owner(self, owner: BeneficialOwner):
        """Add beneficial owner details"""
        if not owner.user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        owner_endpoint = f"{self.base_url}persons" 
        
        try:
            headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Xflow-Account': owner.user.xflow_id
            }
        
            payload = {
                "relationship": {
                    "owner": True
                }
            }
            
            if owner.pan_file or owner.passport_file:
                files_endpoint = f"{self.base_url}files"
                file_headers = {
                    'Authorization': self.token,
                    'Xflow-Account': owner.user.xflow_id
                } 
                if owner.pan_file:
                    files = {
                        'file': (owner.pan_file.name, owner.pan_file, 'application/octet-stream'),
                        'payload': (None, json.dumps({

                        "purpose": "identity_document"
                    }))
                    }  
                elif owner.passport_file: 
                    files = {
                        'file': (owner.passport_file.name, owner.passport_file, 'application/octet-stream'),
                        'payload': (None, json.dumps({
                            "purpose": "identity_document"
                        }))
                    } 
                file_response = requests.post(
                                files_endpoint,
                                headers=file_headers,
                                files=files
                            )

                file_response.raise_for_status()
                file_id = file_response.json().get('id')
                
                payload["supporting_documentation"] = {
                    "id_document": file_id
                }
            
            elif owner.pan_number:
                payload["supporting_ids"] = {
                    "tax": owner.pan_number.strip()
                }
                payload["full_name"] = owner.name.strip()  
                
            else:
                raise Exception("Either PAN file or PAN number is required") 
            
            if owner.is_director:
                payload["relationship"]["director"] = True
            
            if owner.is_business_representative:
                payload["relationship"]["representative"] = True 
                
            print("Person Creation Endpoint:", owner_endpoint)
            print("Person Creation Headers:", headers)
            print("Person Creation Payload:", json.dumps(payload, indent=2))
            
            response = requests.post(
                owner_endpoint,
                headers=headers,
                json=payload
            )
            
            print(f"Director API Response Status: {response.status_code}")
            print(f"Director API Response Body: {response.text}")
            
            response.raise_for_status()
            return response.json() 
        
        except Exception as e:
            logger.error(f"Error adding beneficial owner: {str(e)}") 
            if hasattr(e, 'response') and e.response is not None: 
                logger.error(f"Response content: {e.response.text}") 
            raise Exception(f"Failed to add beneficial owner: {str(e)}")

    def add_business_representative(self, representative: BusinessRepresentative):
        """Add business representative details"""
        if not representative.user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        persons_endpoint = f"{self.base_url}persons"
        
        try:
            headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Xflow-Account': representative.user.xflow_id
            }
            # Basic payload structure
            payload = {
                "relationship": {
                    "representative": True
                }
            }
            # Handle file upload if provided
            if representative.pan_file:
                files_endpoint = f"{self.base_url}files"
                file_headers = {
                    'Authorization': self.token,
                    'Xflow-Account': representative.user.xflow_id
                }
                
                # Prepare file upload with correct format
                files = {
                    'file': (representative.pan_file.name, representative.pan_file, 'application/octet-stream'),
                    'payload': (None, json.dumps({
                        "purpose": "identity_document"
                    }))
                }
                
                file_response = requests.post(
                    files_endpoint,
                    headers=file_headers,
                    files=files
                )
                
                print(f"File Upload Response: {file_response.status_code}")
                print(f"File Upload Body: {file_response.text}")
                
                file_response.raise_for_status()
                file_id = file_response.json().get('id')
                
                payload["supporting_documentation"] = {
                    "id_document": file_id
                }
                
            elif representative.pan_number:
                # For PAN number verification
                payload["supporting_ids"] = {
                    "tax": representative.pan_number.strip()
                }
                payload["full_name"] = representative.name_on_pan.strip()
                
            else:
                raise Exception("Either PAN file or PAN number with name is required")

            if representative.is_director:
                payload["relationship"]["director"] = True
                
            if representative.is_beneficial_owner:
                payload["relationship"]["owner"] = True

            print("Person Creation Endpoint:", persons_endpoint)
            print("Person Creation Headers:", headers)
            print("Person Creation Payload:", json.dumps(payload, indent=2))
            
            response = requests.post(
                persons_endpoint,
                headers=headers,
                json=payload
            )
            
            print(f"Business Representative API Response Status: {response.status_code}")
            print(f"Business Representative API Response Body: {response.text}")
            
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Error adding business representative: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to add business representative: {str(e)}")
        
    def add_bank_details(self, bank_details: BankDetailsVerification):
        """Add bank account details"""
        if not bank_details.user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        addresses_endpoint = f"{self.base_url}addresses"
        
        try:
            # First upload bank statement if provided and currency is USD
            file_id = None
            if bank_details.currency == "USD" and bank_details.bank_statement_file:
                files_endpoint = f"{self.base_url}files"
                file_headers = {
                    'Authorization': self.token,
                    'Xflow-Account': bank_details.user.xflow_id
                }
                
                files = {
                    'file': (
                        bank_details.bank_statement_file.name,
                        bank_details.bank_statement_file,
                        'application/octet-stream'
                    ),
                    'payload': (None, json.dumps({
                        "purpose": "identity_document"
                    }))
                }
                
                file_response = requests.post(
                    files_endpoint,
                    headers=file_headers,
                    files=files
                )
                file_response.raise_for_status()
                file_id = file_response.json().get('id')

            # Base payload structure
            payload = {
                "bank_account": {
                    "number": str(bank_details.account_number)
                },
                "billing_details": {
                    "country": "IN",  # Always IN for both INR and USD
                },
                "category": "user_payout",
                "currency": bank_details.currency,
                "linked_id": bank_details.user.xflow_id,
                "linked_object": "account",
                "name": bank_details.account_holder_name,
                "type": "bank_account"
            }

            # Add currency-specific fields
            if bank_details.currency == "INR":
                payload["bank_account"]["domestic_credit"] = bank_details.ifsc_code
                
            elif bank_details.currency == "USD":
                payload["bank_account"]["global_wire"] = bank_details.bic_code
                
                if file_id:
                    payload["supporting_documentation"] = {
                        "id_document": file_id
                    }

            headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Xflow-Account': bank_details.user.xflow_id.strip('"')
            }
            
            response = requests.post(
                addresses_endpoint,
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Error adding bank details: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to add bank details: {str(e)}") 
        
    def activate_address(self,user:Users):
        if not user.xflow_id:
            raise Exception("User Does not have an X-flow ID") 
        endpoint = f"{self.base_url}addresses" 
        try:
            headers = {
                "Authorization":self.token,
                "Content-Type": 'application/json',
                "Accept": 'application/json',
                'Xflow-Account':user.xflow_id
            } 
            
            payload ={
                "category":'xflow_receive',
                "currency": "USD",
                "linked_id": user.xflow_id,
                "linked_object":"account"
            }  
            
            logger.info("Activating adress for user: %s",user.xflow_id) 
            logger.info("Address Activation Headers: %s", headers)
            logger.info("Address Activation Payload: %s", json.dumps(payload, indent=2))

            response = requests.post(endpoint, headers=headers, json=payload)
            response.raise_for_status()  # Raise an error for bad responses

            logger.info(f"Address Activation API Response Status: {response.status_code}")
            logger.info(f"Address Activation API Response Body: {response.text}")

            return response.json()  # Return the response data

        except Exception as e:
            logger.error(f"Error activating address: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to activate address: {str(e)}")
            
            
    def accept_terms_of_service(self, tos_acceptance: TermsOfServiceAcceptance):
        """Accept Terms of Service and send to Xflow"""
        if not tos_acceptance.user.xflow_id:
            raise Exception("User does not have an X-Flow ID") 
        
        tos_acceptance_endpoint = f"{self.base_url}accounts/{tos_acceptance.user.xflow_id}"
        
        try:
            headers = {
                "Authorization": self.token,
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Xflow-Account": tos_acceptance.user.xflow_id
            }
            
            # Prepare payload with ToS acceptance details
            payload = {
                "tos_acceptance": {
                    "ip": tos_acceptance.ip_address,
                    "time": int(tos_acceptance.accepted_at.timestamp()),  # Convert to Unix timestamp
                    "user_agent": tos_acceptance.user_agent
                }
            }
            
            logger.info("ToS Acceptance Endpoint: %s", tos_acceptance_endpoint)
            logger.info("ToS Acceptance Headers: %s", headers)
            logger.info("ToS Acceptance Payload: %s", payload)
            
            response = requests.post(tos_acceptance_endpoint, headers=headers, json=payload)
            
            logger.info(f"ToS Acceptance API Response Status: {response.status_code}")
            logger.info(f"ToS Acceptance API Response Body: {response.text}")
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Error accepting terms of service: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to accept terms of service: {str(e)}")

    def activate_account(self, user: Users):
        """Activate the user's account in X-Flow."""
        if not user.xflow_id:
            raise Exception("User does not have an X-Flow ID")
        
        endpoint = f"{self.base_url}accounts/{user.xflow_id}/activate"  # Correct endpoint with /activate
        
        try: 
            try:
                logger.info("Creating fee plan for user: %s", user.xflow_id)
                fee_plan_response = self.create_fee_plan(user)
                logger.info("Successfully created fee plan: %s", fee_plan_response)
            except Exception as fee_error:
                logger.error(f"Error creating fee plan: {str(fee_error)}")
                raise Exception(f"Failed to create fee plan: {str(fee_error)}") 
            
            headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                "Xflow-Account": user.xflow_id
            } 
            
            logger.info("Account Activation Endpoint: %s", endpoint)
            logger.info("Account Activation Headers: %s", headers)
            
            response = requests.post(
                endpoint,
                headers=headers,
            )
            
            logger.info(f"Account Activation API Response Status: {response.status_code}")
            logger.info(f"Account Activation API Response Body: {response.text}")
            
            response.raise_for_status()
    
            user.is_activated = True
            user.activated_at = datetime.datetime.now()
            user.save()
            try:
                logger.info("Creating x-flow receive address for user: %s", user.xflow_id)
                address_response = self.activate_address(user)
                logger.info("Successfully created x-flow receive address: %s", address_response)
            except Exception as addr_error:
                logger.error(f"Error creating x-flow receive address: {str(addr_error)}")

            return response.json()
            
        except Exception as e:
            logger.error(f"Error activating account: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to activate account: {str(e)}")

    def create_fee_plan(self, user: Users):
        """Create a fee plan for a connected user with specific fee structures"""
        if not user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        endpoint = f"{self.base_url}fee_plans"
       
        payload = {
            "linked_id": user.xflow_id,  # Connected user's account ID
            "linked_object": "account",
            "type": "account_fees",
            "payout": [
                {
                    # Default payout fee for all currencies
                    "destination_currency": "*",
                    "fixed": "0.00",
                    "minimum": "0.00",
                    "source_currency": "*",
                    "variable": "1.00"
                },
                {
                    # Special payout fee for AUD
                    "destination_currency": "*",
                    "fixed": "100.00",
                    "minimum": "0.00",
                    "source_currency": "AUD",
                    "variable": "1.00"
                }
            ],
            "payout_fx": [
                {
                    # Default FX fee for all currency pairs
                    "destination_currency": "*",
                    "reference_rate": "mid_market",
                    "source_currency": "*",
                    "variable": "1.00"
                },
                {
                    # Special FX fee for EUR to INR conversion
                    "destination_currency": "INR",
                    "reference_rate": "mid_market",
                    "source_currency": "EUR",
                    "variable": "0.75"
                }
            ],
            "transfer_fx": [
                {
                    # Default transfer FX fee for all currency pairs
                    "destination_currency": "*",
                    "reference_rate": "mid_market",
                    "source_currency": "*",
                    "variable": "1.00",
                    "variable_off_hours": "2.00"
                },
                {
                    # Special transfer FX fee for EUR to GBP conversion
                    "destination_currency": "GBP",
                    "reference_rate": "mid_market",
                    "source_currency": "EUR",
                    "variable": "0.75",
                    "variable_off_hours": "2.00"
                }
            ]
        }
        
        try:
            logger.info("Creating fee plan for user %s with payload: %s", 
                       user.xflow_id, json.dumps(payload, indent=2))
            
            headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Xflow-Account': user.xflow_id  # Include the connected user's account ID
            }
            
            response = requests.post(
                endpoint,
                headers=headers,
                json=payload
            )
            
            logger.info("Fee plan creation response status: %s", response.status_code)
            logger.info("Fee plan creation response body: %s", response.text)
            
            response.raise_for_status()
            
            response_data = response.json()
            logger.info("Fee plan created successfully with ID: %s", 
                       response_data.get('id', 'ID not found'))
            
            return response_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error creating fee plan: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to create fee plan: {str(e)}")

    def add_partner(self, partner: Partner):
        """Add a partner on behalf of the connected user."""
        if not partner.user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        endpoint = f"{self.base_url}accounts"  # Adjust the endpoint as necessary 
        headers = {
            'Authorization': self.token,
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            "Xflow-Account": partner.user.xflow_id
        }  

        payload = {
            "business_details": {
                "email": partner.email,
                "legal_name": partner.legal_name,
                "physical_address": {
                    "line1": partner.physical_address_line1,
                    "city": partner.physical_address_city,
                    "state": partner.physical_address_state,
                    "country": partner.physical_address_country,
                    "postal_code": partner.physical_address_postal_code,
                },
                "type": self._convert_business_type(partner.type),
            },
            "nickname": partner.nickname,
            "type": "partner"
        }

        try: 
            print("Sending payload to X-Flow:", json.dumps(payload, indent=2))
            response = requests.post(
                endpoint,
                headers=headers,
                json=payload
            )

            print(f"Response from X-Flow API: {response.text}")  # Log the full response

            if response.status_code not in [200, 201]:
                logger.error(f"X-Flow API Error: {response.text}")
                raise Exception(f"Failed to add partner: {response.text}")

            response_data = response.json() 
            partner.xflow_id = response_data.get('id')  # Ensure this is the correct key
            try:
                partner.save()  # Save the partner instance
            except Exception as e:
                logger.error(f"Error saving partner: {str(e)}")
                raise

            return response.json() 

        except Exception as e:
            logger.error(f"Error adding partner: {str(e)}")
            raise
    
    
    def create_receivable(self, receivable: Receivable):
        """Create a receivable for a specified partner using the partner's xflow_id as account_id."""
        if not receivable.partner.xflow_id:
            raise Exception("Partner does not have an X-Flow ID")

        # Use partner.xflow_id as account_id
        account_id = receivable.partner.xflow_id
        try:
            
            files_endpoint = f"{self.base_url}files"
            file_headers = {
                    'Authorization': self.token,
                    'Xflow-Account': receivable.partner.user.xflow_id
                    }
                    
            files = {
                    'file': (
                            receivable.invoice_document.name,
                            receivable.invoice_document,
                            'application/octet-stream'
                        ),
                        'payload': (None, json.dumps({
                            "purpose": "finance_document"
                        }))
                    }
                    
            file_response = requests.post(
                        files_endpoint,
                        headers=file_headers,
                        files=files
                    )
            file_response.raise_for_status()
            file_id = file_response.json().get('id')

        except Exception as e:
            logger.error(f"Error uploading document: {str(e)}")
            raise Exception(f"Failed to upload document: {str(e)}")

        # Step 2: Create the receivable
        endpoint = f"{self.base_url}receivables"  # Adjust the endpoint as necessary
        headers = {
            'Authorization': self.token,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Xflow-Account': receivable.partner.user.xflow_id
        }

        # Prepare the payload for the receivable
        payload = {
            "account_id": account_id,  # Use the partner's xflow_id as account_id
            "amount_maximum_reconcilable": float(receivable.amount_maximum_reconcilable),
            "currency": receivable.currency,
            "invoice": {
                "amount": float(receivable.invoice_amount),
                "creation_date": receivable.invoice_creation_date.isoformat(),
                "currency": receivable.invoice_currency,
                "document": file_id,  # Use the uploaded file ID here
                "due_date": receivable.invoice_due_date.isoformat(),
                "reference_number": receivable.invoice_reference_number,
            },
            "purpose_code": receivable.purpose_code,
            "transaction_type": receivable.transaction_type,
        }

        try:
            print("Sending payload to X-Flow for receivable:", json.dumps(payload, indent=2))
            response = requests.post(
                endpoint,
                headers=headers,
                json=payload
            )

            if response.status_code not in [200, 201]:
                logger.error(f"X-Flow API Error: {response.text}")
                raise Exception(f"Failed to create receivable: {response.text}")

            response_data = response.json() 
            receivable.receivable_id = response_data.get('id')  # Store the X-Flow receivable ID
            receivable.save()  # Save the receivable instance to the database
            return response_data 

        except Exception as e:
            logger.error(f"Error creating receivable: {str(e)}")
    
    def confirm_receivable(self, receivable: Receivable):
        """Confirm a receivable using the X-Flow API."""
        if not receivable.receivable_id:
            raise Exception("Receivable does not have a valid X-Flow ID")

        endpoint = f"{self.base_url}receivables/{receivable.receivable_id}/confirm"  # Use the provided receivable_id

        try:
            headers = {
                'Authorization': self.token,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Xflow-Account': receivable.partner.user.xflow_id  # Assuming the partner has a user with xflow_id
            } 
            
            response = requests.post(endpoint, headers=headers)
            response.raise_for_status()  # Raise an error for bad responses
            return response.json()  # Return the confirmation response

        except requests.exceptions.RequestException as e:
            logger.error(f"Error confirming receivable: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to confirm receivable: {str(e)}")
         
    def get_balance(self, user: Users):
        if not user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        endpoint = f"{self.base_url}balance?account_id={user.xflow_id}"  # Use user's xflow_id as account_id

        try:
            headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Xflow-Account': user.xflow_id
            }

            response = requests.get(endpoint, headers=headers)
            response.raise_for_status()  # Raise an error for bad responses
            return response.json()  # Return the balance data

        except requests.exceptions.RequestException as e:
            logger.error(f"Error retrieving balance: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to retrieve balance: {str(e)}")

    def reconcile_receivable(self, user: Users, receivable:Receivable, amount:str):
        if not user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        endpoint = f"{self.base_url}receivables/{receivable.receivable_id}/reconcile"  # Use the provided receivable_id

        try:
            headers = {
                'Authorization': self.token,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Xflow-Account': user.xflow_id
            }

            payload = {
                "account_id": user.xflow_id,  # Use user's xflow_id as account_id
                "amount": amount
            }

            response = requests.post(endpoint, headers=headers, json=payload)
            response.raise_for_status()  # Raise an error for bad responses
            return response.json()  # Return the reconciliation response

        except requests.exceptions.RequestException as e:
            logger.error(f"Error reconciling receivable: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to reconcile receivable: {str(e)}") 
        
    def get_payout_details(self, payout_id: str, user: Users):
      
        if not user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        endpoint = f"{self.base_url}payouts/{payout_id}"
        
        try:
            headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Xflow-Account': user.xflow_id
            }
            
            response = requests.get(endpoint, headers=headers)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Error retrieving payout details: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to retrieve payout details: {str(e)}")  
        
    def list_payouts(self, user: Users, status: str = None):
        if not user.xflow_id:
            raise Exception("User does not have an X-Flow ID")

        endpoint = f"{self.base_url}payouts"
        headers = {
                'Authorization': self.token,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Xflow-Account': user.xflow_id
            }
        
        params = {}
        if status:
            params['status'] = status  # e.g., "processing", "settled", etc.
        
        try:
            response = requests.get(endpoint, headers=headers, params=params)
            response.raise_for_status()
            return response.json()  # The response is expected to have the payout list 
        
        except Exception as e:
            logger.error(f"Error listing payouts: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to list payouts: {str(e)}") 
        
        
    def get_quote(self, buy_amount: str = None, buy_currency: str = None, sell_amount: str = None, sell_currency: str = None, quote_type: str = "payout_fx"):
        endpoint = f"{self.base_url}quotes"
        
        # Validate required parameters
        if not buy_currency or not sell_currency:
            raise Exception("Both buy.currency and sell.currency are required.")
        
        # Construct parameters based on provided values
        params = {
            "buy.currency": buy_currency,
            "sell.currency": sell_currency,
            "type": quote_type
        }
        
        if buy_amount:
            params["buy.amount"] = buy_amount  # Include buy amount if provided
        if sell_amount:
            params["sell.amount"] = sell_amount  # Include sell amount if provided

        try:
            response = requests.get(endpoint, headers=self.get_headers(), params=params)
            response.raise_for_status()  # Raise an error for bad responses
            return response.json()  # Return the response data

        except requests.exceptions.RequestException as e:
            logger.error(f"Error retrieving quote: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Failed to retrieve quote: {str(e)}") 