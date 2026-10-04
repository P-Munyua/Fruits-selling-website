# services.py - Complete QuickBooks REST API Integration with Automatic Invoice Creation

import logging
import json
import requests
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

class QuickBooksService:
    """Main service class for QuickBooks OAuth and API operations using REST API directly"""
    
    # QuickBooks field length limits - CORRECTED
    MAX_DISPLAY_NAME = 100
    MAX_GIVEN_NAME = 21
    MAX_FAMILY_NAME = 21
    MAX_EMAIL = 100
    MAX_PHONE = 30
    MAX_ADDRESS_LINE = 500
    MAX_CITY = 100
    MAX_STATE = 100
    MAX_POSTAL_CODE = 30
    MAX_COUNTRY = 100
    MAX_INVOICE_NUMBER = 21  # QuickBooks DocNumber limit
    MAX_DESCRIPTION = 4000
    MAX_PRIVATE_NOTE = 5000
    MAX_ITEM_NAME = 100
    MAX_COMPANY_NAME = 100
    MAX_TITLE = 50
    MAX_ORDER_NUMBER = 21  # For order number field
    
    def __init__(self, access_token: Optional[str] = None, 
                 refresh_token: Optional[str] = None,
                 realm_id: Optional[str] = None):
        """
        Initialize QuickBooks service
        
        Args:
            access_token: OAuth access token
            refresh_token: OAuth refresh token  
            realm_id: QuickBooks company ID
        """
        self.client_id = settings.QUICKBOOKS_CLIENT_ID
        self.client_secret = settings.QUICKBOOKS_CLIENT_SECRET
        self.redirect_uri = settings.QUICKBOOKS_REDIRECT_URI
        self.environment = settings.QUICKBOOKS_ENVIRONMENT
        
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.realm_id = realm_id
        
        # Set base URL based on environment
        if self.environment == 'sandbox':
            self.base_url = "https://sandbox-quickbooks.api.intuit.com"
        else:
            self.base_url = "https://quickbooks.api.intuit.com"
        
        self.api_url = f"{self.base_url}/v3/company"
        
        logger.info(f"QuickBooks service initialized for {self.environment} environment")
    
    # ============ FIELD VALIDATION HELPERS ============
    
    def _truncate_string(self, value: str, max_length: int, field_name: str = '') -> str:
        """
        Truncate a string to max_length and log warning
        
        Args:
            value: String to truncate
            max_length: Maximum allowed length
            field_name: Name of field for logging
            
        Returns:
            Truncated string
        """
        if not value:
            return ''
        
        value = str(value).strip()
        
        if len(value) > max_length:
            logger.warning(f"Field '{field_name}' truncated from {len(value)} to {max_length} characters")
            return value[:max_length]
        return value
    
    def _validate_customer_fields(self, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and truncate customer fields for QuickBooks
        
        QuickBooks limits:
        - DisplayName: max 100 characters
        - GivenName: max 21 characters
        - FamilyName: max 21 characters
        - Email Address: max 100 characters
        - Phone: max 30 characters
        - Address Line1: max 500 characters
        - City: max 100 characters
        - CountrySubDivisionCode: max 100 characters
        - PostalCode: max 30 characters
        """
        validated = {}
        
        # Name fields - QuickBooks limits
        validated['DisplayName'] = self._truncate_string(
            customer_data.get('display_name', ''), 
            self.MAX_DISPLAY_NAME, 
            'DisplayName'
        )
        
        validated['GivenName'] = self._truncate_string(
            customer_data.get('first_name', ''), 
            self.MAX_GIVEN_NAME, 
            'GivenName'
        )
        
        validated['FamilyName'] = self._truncate_string(
            customer_data.get('last_name', 'Customer'), 
            self.MAX_FAMILY_NAME, 
            'FamilyName'
        )
        
        # Email
        if customer_data.get('email'):
            validated['PrimaryEmailAddr'] = {
                'Address': self._truncate_string(
                    customer_data['email'], 
                    self.MAX_EMAIL, 
                    'Email'
                )
            }
        
        # Phone
        if customer_data.get('phone'):
            validated['PrimaryPhone'] = {
                'FreeFormNumber': self._truncate_string(
                    customer_data['phone'], 
                    self.MAX_PHONE, 
                    'Phone'
                )
            }
        
        # Address
        if customer_data.get('address_line1'):
            address = {
                'Line1': self._truncate_string(
                    customer_data.get('address_line1', ''), 
                    self.MAX_ADDRESS_LINE, 
                    'Address Line1'
                ),
                'City': self._truncate_string(
                    customer_data.get('city', ''), 
                    self.MAX_CITY, 
                    'City'
                ),
                'CountrySubDivisionCode': self._truncate_string(
                    customer_data.get('state', ''), 
                    self.MAX_STATE, 
                    'State'
                ),
                'PostalCode': self._truncate_string(
                    customer_data.get('postal_code', ''), 
                    self.MAX_POSTAL_CODE, 
                    'Postal Code'
                ),
                'Country': self._truncate_string(
                    customer_data.get('country', 'KE'), 
                    self.MAX_COUNTRY, 
                    'Country'
                )
            }
            
            # Add Line2 if provided
            if customer_data.get('address_line2'):
                address['Line2'] = self._truncate_string(
                    customer_data['address_line2'], 
                    self.MAX_ADDRESS_LINE, 
                    'Address Line2'
                )
            
            # Remove empty fields
            validated['BillAddr'] = {k: v for k, v in address.items() if v}
        
        return validated
    
    def _validate_invoice_fields(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and truncate invoice fields for QuickBooks
        
        QuickBooks limits:
        - DocNumber: max 21 characters
        - PrivateNote: max 5000 characters
        - Description: max 4000 characters
        - CustomerRef: required
        """
        validated = {}
        
        # Customer reference
        validated['customer_id'] = invoice_data.get('customer_id')
        if not validated['customer_id']:
            raise ValueError("Customer ID is required")
        
        # Invoice number - CRITICAL: Must be <= 21 characters
        if invoice_data.get('invoice_number'):
            invoice_num = self._truncate_string(
                invoice_data['invoice_number'], 
                self.MAX_INVOICE_NUMBER, 
                'Invoice Number'
            )
            # Ensure it's not empty after truncation
            if not invoice_num:
                invoice_num = f"INV-{timezone.now().strftime('%y%m%d%H%M')}"[:21]
            validated['invoice_number'] = invoice_num
        
        # Notes
        if invoice_data.get('notes'):
            validated['notes'] = self._truncate_string(
                invoice_data['notes'], 
                self.MAX_PRIVATE_NOTE, 
                'Notes'
            )
        
        # Items
        validated['items'] = []
        for idx, item in enumerate(invoice_data.get('items', [])):
            description = item.get('description', '')
            if not description:
                description = f"Item {idx + 1}"
            
            validated_item = {
                'description': self._truncate_string(
                    description, 
                    self.MAX_DESCRIPTION, 
                    f'Item {idx + 1} Description'
                ),
                'quantity': float(item.get('quantity', 1)),
                'unit_price': float(item.get('unit_price', 0)),
                'amount': float(item.get('amount', 0)),
                'item_ref': item.get('item_ref', '1'),
                'item_name': self._truncate_string(
                    item.get('item_name', 'Services'), 
                    self.MAX_ITEM_NAME, 
                    f'Item {idx + 1} Name'
                ),
            }
            validated['items'].append(validated_item)
        
        # Total
        validated['total'] = float(invoice_data.get('total', 0))
        
        # Due date
        if invoice_data.get('due_date'):
            validated['due_date'] = invoice_data['due_date']
        else:
            validated['due_date'] = (timezone.now() + timedelta(days=30)).date().isoformat()
        
        return validated
    
    # ============ AUTHENTICATION METHODS ============
    
    def get_auth_url(self, state: Optional[str] = None) -> Tuple[Optional[str], Optional[str]]:
        """
        Get QuickBooks authorization URL
        
        Args:
            state: CSRF protection state token
            
        Returns:
            Tuple of (auth_url, error_message)
        """
        try:
            logger.info(f"Generating auth URL - Client ID: {self.client_id[:8]}...")
            logger.info(f"Environment: {self.environment}")
            logger.info(f"Redirect URI: {self.redirect_uri}")
            
            params = {
                'client_id': self.client_id,
                'response_type': 'code',
                'scope': ' '.join(settings.QUICKBOOKS_SCOPES),
                'redirect_uri': self.redirect_uri,
                'state': state or 'default',
            }
            
            auth_url = f"https://appcenter.intuit.com/connect/oauth2?{urlencode(params)}"
            
            logger.info(f"Auth URL generated successfully")
            return auth_url, None
            
        except Exception as e:
            logger.error(f"Error in get_auth_url: {str(e)}")
            return None, str(e)
    
    def exchange_code_for_tokens(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access and refresh tokens
        
        Args:
            code: Authorization code from QuickBooks
            
        Returns:
            Dictionary containing token data
            
        Raises:
            ValueError: If token exchange fails
        """
        try:
            logger.info("Exchanging code for tokens...")
            
            url = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json',
            }
            
            data = {
                'grant_type': 'authorization_code',
                'code': code,
                'redirect_uri': self.redirect_uri,
            }
            
            response = requests.post(
                url,
                data=data,
                headers=headers,
                auth=(self.client_id, self.client_secret)
            )
            
            if response.status_code != 200:
                error_data = response.json() if response.text else {}
                error_msg = error_data.get('error_description', response.text)
                logger.error(f"Token exchange failed: {error_msg}")
                logger.error(f"Response: {response.text}")
                raise ValueError(f"Token exchange failed: {error_msg}")
            
            token_data = response.json()
            
            logger.info(f"Token response keys: {token_data.keys()}")
            
            realm_id = token_data.get('realm_id')
            if not realm_id:
                realm_id = token_data.get('realmId')
            if not realm_id:
                logger.warning("realm_id not found in token response")
            
            result = {
                'access_token': token_data.get('access_token'),
                'refresh_token': token_data.get('refresh_token'),
                'realm_id': realm_id,
                'expires_in': token_data.get('expires_in', 3600),
            }
            
            logger.info(f"Token exchange successful - Realm ID: {result['realm_id']}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error during token exchange: {str(e)}")
            raise ValueError(f"Network error during token exchange: {str(e)}")
        except Exception as e:
            logger.error(f"Error during token exchange: {str(e)}")
            raise ValueError(f"QuickBooks authentication error: {str(e)}")
    
    def refresh_access_token(self) -> Dict[str, Any]:
        """
        Refresh the access token
        
        Returns:
            Dictionary containing new token data
            
        Raises:
            ValueError: If token refresh fails
        """
        try:
            logger.info("Refreshing access token...")
            
            url = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json',
            }
            
            data = {
                'grant_type': 'refresh_token',
                'refresh_token': self.refresh_token,
            }
            
            response = requests.post(
                url,
                data=data,
                headers=headers,
                auth=(self.client_id, self.client_secret)
            )
            
            if response.status_code != 200:
                error_data = response.json() if response.text else {}
                error_msg = error_data.get('error_description', response.text)
                logger.error(f"Token refresh failed: {error_msg}")
                raise ValueError(f"Token refresh failed: {error_msg}")
            
            token_data = response.json()
            
            result = {
                'access_token': token_data.get('access_token'),
                'refresh_token': token_data.get('refresh_token'),
                'expires_in': token_data.get('expires_in', 3600),
            }
            
            logger.info("Token refresh successful")
            return result
            
        except Exception as e:
            logger.error(f"Error during token refresh: {str(e)}")
            raise ValueError(f"Failed to refresh token: {str(e)}")
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers for API requests"""
        return {
            'Authorization': f'Bearer {self.access_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make authenticated request to QuickBooks API with better error handling
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            data: Request data for POST/PUT
            
        Returns:
            API response data
            
        Raises:
            ValueError: If request fails or token is invalid
        """
        if not self.access_token:
            raise ValueError("No access token available. Please authenticate first.")
        
        if not self.realm_id:
            raise ValueError("No realm_id available. Please authenticate first.")
        
        url = f"{self.api_url}/{self.realm_id}/{endpoint}"
        headers = self._get_headers()
        
        try:
            logger.debug(f"Making {method} request to: {url}")
            
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=headers, json=data)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=headers, json=data)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            # Check if token expired
            if response.status_code == 401:
                logger.warning("Token expired during request")
                raise ValueError("Token expired")
            
            # Check for other errors
            if response.status_code >= 400:
                try:
                    error_data = response.json() if response.text else {}
                    fault = error_data.get('Fault', {})
                    errors = fault.get('Error', [])
                    
                    error_messages = []
                    for err in errors:
                        error_messages.append(err.get('Message', ''))
                        if err.get('Detail'):
                            error_messages.append(f"Detail: {err.get('Detail')}")
                    
                    error_msg = '; '.join(error_messages) if error_messages else response.text
                    
                except:
                    error_msg = response.text
                
                logger.error(f"API request failed: {error_msg}")
                raise ValueError(f"QuickBooks API error: {error_msg}")
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error: {str(e)}")
            raise ValueError(f"Network error: {str(e)}")
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error in _make_request: {str(e)}")
            raise ValueError(f"Request failed: {str(e)}")
    
    # ============ CUSTOMER METHODS ============
    
    def create_customer(self, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a customer in QuickBooks with validation
        
        Args:
            customer_data: Dictionary with customer information
                - display_name: Display name for the customer
                - first_name: First name
                - last_name: Last name
                - email: Email address
                - phone: Phone number
                - address_line1: Street address
                - city: City
                - state: State/Province
                - postal_code: ZIP/Postal code
                - country: Country
            
        Returns:
            Created customer data
        """
        try:
            validated = self._validate_customer_fields(customer_data)
            response = self._make_request('POST', 'customer', validated)
            
            if response.get('Customer'):
                logger.info(f"Created customer with ID: {response['Customer']['Id']}")
                return response['Customer']
            else:
                raise ValueError("Failed to create customer: Unexpected response format")
            
        except Exception as e:
            logger.error(f"Error creating customer: {str(e)}")
            raise
    
    def find_customer_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """
        Find a customer by email address
        
        Args:
            email: Email address to search for
            
        Returns:
            Customer data if found, None otherwise
        """
        try:
            query = f"SELECT * FROM Customer WHERE PrimaryEmailAddr = '{email}'"
            response = self._make_request('GET', f'query?query={query}')
            
            customers = response.get('QueryResponse', {}).get('Customer', [])
            if customers:
                logger.info(f"Found customer by email: {email}")
                return customers[0]
            return None
            
        except Exception as e:
            logger.error(f"Error finding customer by email: {str(e)}")
            return None
    
    def find_customer_by_display_name(self, display_name: str) -> Optional[Dict[str, Any]]:
        """
        Find a customer by display name
        
        Args:
            display_name: Display name to search for
            
        Returns:
            Customer data if found, None otherwise
        """
        try:
            query = f"SELECT * FROM Customer WHERE DisplayName = '{display_name}'"
            response = self._make_request('GET', f'query?query={query}')
            
            customers = response.get('QueryResponse', {}).get('Customer', [])
            if customers:
                logger.info(f"Found customer by display name: {display_name}")
                return customers[0]
            return None
            
        except Exception as e:
            logger.error(f"Error finding customer by display name: {str(e)}")
            return None
    
    def get_or_create_customer(self, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get existing customer or create new one
        
        Args:
            customer_data: Customer information
            
        Returns:
            Customer data
        """
        # Try to find existing customer by email
        if customer_data.get('email'):
            existing = self.find_customer_by_email(customer_data['email'])
            if existing:
                logger.info(f"Found existing customer: {existing.get('Id')}")
                return existing
        
        # Try to find by display name
        if customer_data.get('display_name'):
            existing = self.find_customer_by_display_name(customer_data['display_name'])
            if existing:
                logger.info(f"Found existing customer by display name: {existing.get('Id')}")
                return existing
        
        # Create new customer
        logger.info("Creating new customer...")
        return self.create_customer(customer_data)
    
    # ============ INVOICE METHODS ============
    
    def create_invoice(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create an invoice in QuickBooks with validation
        
        Args:
            invoice_data: Invoice data including:
                - customer_id: QuickBooks customer ID
                - items: List of line items
                - total: Invoice total
                - due_date: Due date (optional)
                - invoice_number: Custom invoice number (optional) - MUST BE <= 21 chars
                - notes: Private notes
                
        Returns:
            Created invoice data
        """
        try:
            # Validate invoice data
            validated = self._validate_invoice_fields(invoice_data)
            
            # Build line items
            line_items = []
            for item in validated['items']:
                line_item = {
                    "DetailType": "SalesItemLineDetail",
                    "Amount": float(item['amount']),
                    "Description": item['description'],
                    "SalesItemLineDetail": {
                        "ItemRef": {
                            "value": item['item_ref'],
                            "name": item['item_name']
                        },
                        "Qty": float(item['quantity']),
                        "UnitPrice": float(item['unit_price'])
                    }
                }
                line_items.append(line_item)
            
            # Build invoice
            qb_invoice = {
                "Line": line_items,
                "CustomerRef": {
                    "value": validated['customer_id']
                },
                "DueDate": validated['due_date'],
                "TxnDate": timezone.now().date().isoformat(),
                "TotalAmt": float(validated['total']),
            }
            
            # Add private note if provided
            if validated.get('notes'):
                qb_invoice["PrivateNote"] = validated['notes']
            
            # Add custom invoice number if provided (CRITICAL: must be <= 21 chars)
            if validated.get('invoice_number'):
                qb_invoice["DocNumber"] = validated['invoice_number']
            
            logger.info(f"Creating invoice with DocNumber: {qb_invoice.get('DocNumber', 'auto-generated')}")
            logger.info(f"Invoice has {len(line_items)} line items, Total: {validated['total']}")
            
            # Make the request
            response = self._make_request('POST', 'invoice', qb_invoice)
            
            if response.get('Invoice'):
                logger.info(f"Created invoice with ID: {response['Invoice']['Id']}")
                return response['Invoice']
            else:
                raise ValueError("Failed to create invoice: Unexpected response format")
            
        except Exception as e:
            logger.error(f"Error creating invoice: {str(e)}")
            raise
    
    def get_invoice(self, invoice_id: str) -> Dict[str, Any]:
        """
        Get invoice by ID
        
        Args:
            invoice_id: QuickBooks invoice ID
            
        Returns:
            Invoice data
        """
        try:
            response = self._make_request('GET', f'invoice/{invoice_id}')
            
            if response.get('Invoice'):
                return response['Invoice']
            else:
                raise ValueError(f"Invoice {invoice_id} not found")
            
        except Exception as e:
            logger.error(f"Error getting invoice: {str(e)}")
            raise
    
    def void_invoice(self, invoice_id: str) -> Dict[str, Any]:
        """
        Void an invoice
        
        Args:
            invoice_id: QuickBooks invoice ID
            
        Returns:
            Updated invoice data
        """
        try:
            invoice = self.get_invoice(invoice_id)
            
            invoice_data = {
                "Id": invoice_id,
                "SyncToken": invoice.get('SyncToken'),
                "PrivateNote": "Voided - Order cancelled or refunded"
            }
            
            response = self._make_request('POST', 'invoice', invoice_data)
            
            if response.get('Invoice'):
                logger.info(f"Voided invoice with ID: {invoice_id}")
                return response['Invoice']
            else:
                raise ValueError(f"Failed to void invoice {invoice_id}")
            
        except Exception as e:
            logger.error(f"Error voiding invoice: {str(e)}")
            raise
    
    def get_invoices(self, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """
        Get list of invoices
        
        Args:
            limit: Number of invoices to return
            offset: Pagination offset
            
        Returns:
            Dictionary with invoices and pagination info
        """
        try:
            query = f"SELECT * FROM Invoice ORDER BY TxnDate DESC STARTPOSITION {offset + 1} MAXRESULTS {limit}"
            response = self._make_request('GET', f'query?query={query}')
            
            if response.get('QueryResponse'):
                return {
                    'invoices': response['QueryResponse'].get('Invoice', []),
                    'total': response['QueryResponse'].get('totalCount', 0),
                }
            return {'invoices': [], 'total': 0}
            
        except Exception as e:
            logger.error(f"Error getting invoices: {str(e)}")
            return {'invoices': [], 'total': 0}
    
    def get_invoice_by_doc_number(self, doc_number: str) -> Optional[Dict[str, Any]]:
        """
        Get invoice by document number
        
        Args:
            doc_number: Document number to search for
            
        Returns:
            Invoice data if found, None otherwise
        """
        try:
            query = f"SELECT * FROM Invoice WHERE DocNumber = '{doc_number}'"
            response = self._make_request('GET', f'query?query={query}')
            
            invoices = response.get('QueryResponse', {}).get('Invoice', [])
            if invoices:
                return invoices[0]
            return None
            
        except Exception as e:
            logger.error(f"Error getting invoice by doc number: {str(e)}")
            return None
    
    # ============ ITEM METHODS ============
    
    def create_item(self, item_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a product/service item in QuickBooks
        
        Args:
            item_data: Item information
                - name: Item name
                - description: Item description
                - type: Service, Inventory, or NonInventory
                - unit_price: Price per unit
                - taxable: Whether item is taxable
                - income_account: Income account reference
                - expense_account: Expense account reference
                
        Returns:
            Created item data
        """
        try:
            qb_item = {
                "Name": self._truncate_string(
                    item_data.get('name', ''), 
                    self.MAX_ITEM_NAME, 
                    'Item Name'
                ),
                "Description": self._truncate_string(
                    item_data.get('description', ''), 
                    self.MAX_DESCRIPTION, 
                    'Item Description'
                ),
                "Type": item_data.get('type', 'Service'),
                "IncomeAccountRef": {
                    "value": item_data.get('income_account', '1')
                },
                "ExpenseAccountRef": {
                    "value": item_data.get('expense_account', '1')
                },
                "UnitPrice": float(item_data.get('unit_price', 0)),
                "Taxable": item_data.get('taxable', True),
            }
            
            response = self._make_request('POST', 'item', qb_item)
            
            if response.get('Item'):
                logger.info(f"Created item with ID: {response['Item']['Id']}")
                return response['Item']
            else:
                raise ValueError("Failed to create item: Unexpected response format")
            
        except Exception as e:
            logger.error(f"Error creating item: {str(e)}")
            raise
    
    def find_item_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Find an item by name
        
        Args:
            name: Item name to search for
            
        Returns:
            Item data if found, None otherwise
        """
        try:
            query = f"SELECT * FROM Item WHERE Name = '{name}'"
            response = self._make_request('GET', f'query?query={query}')
            
            items = response.get('QueryResponse', {}).get('Item', [])
            if items:
                return items[0]
            return None
            
        except Exception as e:
            logger.error(f"Error finding item by name: {str(e)}")
            return None
    
    # ============ UTILITY METHODS ============
    
    def test_connection(self) -> bool:
        """
        Test the connection to QuickBooks API
        
        Returns:
            True if connection is successful
        """
        try:
            response = self._make_request('GET', 'companyinfo/1')
            company_info = response.get('CompanyInfo', {})
            logger.info(f"Connection test successful - Company: {company_info.get('CompanyName', 'Unknown')}")
            return True
            
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False
    
    def get_company_info(self) -> Dict[str, Any]:
        """
        Get company information
        
        Returns:
            Company information
        """
        response = self._make_request('GET', 'companyinfo/1')
        return response.get('CompanyInfo', {})
    
    def get_tax_rates(self) -> Dict[str, Any]:
        """
        Get tax rates
        
        Returns:
            Tax rate information
        """
        try:
            query = "SELECT * FROM TaxRate WHERE Active = true"
            response = self._make_request('GET', f'query?query={query}')
            
            return {
                'tax_rates': response.get('QueryResponse', {}).get('TaxRate', []),
                'total': response.get('QueryResponse', {}).get('totalCount', 0),
            }
            
        except Exception as e:
            logger.error(f"Error getting tax rates: {str(e)}")
            return {'tax_rates': [], 'total': 0}


# ============ CONVENIENCE FUNCTIONS ============

def create_quickbooks_invoice(order) -> Dict[str, Any]:
    """
    Create a QuickBooks invoice for a Django order with proper validation
    This is called automatically when an order is placed
    
    Args:
        order: Django Order model instance
        
    Returns:
        Dictionary with success status and message
    """
    from .models import QuickBooksToken, QuickBooksInvoice, QuickBooksSyncLog
    
    try:
        logger.info(f"Creating QuickBooks invoice for order #{order.order_number}")
        
        # Get active QuickBooks token
        token = QuickBooksToken.objects.filter(is_active=True).first()
        if not token:
            logger.warning("No active QuickBooks connection found")
            return {
                'success': False,
                'message': 'No active QuickBooks connection. Please connect first.'
            }
        
        # Check if token is expired and refresh if needed
        if token.is_expired():
            try:
                service = QuickBooksService(
                    access_token=token.access_token,
                    refresh_token=token.refresh_token,
                    realm_id=token.realm_id
                )
                new_token_data = service.refresh_access_token()
                
                token.access_token = new_token_data['access_token']
                token.refresh_token = new_token_data['refresh_token']
                token.expires_at = timezone.now() + timedelta(seconds=new_token_data['expires_in'])
                token.save()
                
                logger.info("Token refreshed successfully")
                
            except Exception as e:
                return {
                    'success': False,
                    'message': f'Failed to refresh token: {str(e)}'
                }
        
        # Initialize service with token
        service = QuickBooksService(
            access_token=token.access_token,
            refresh_token=token.refresh_token,
            realm_id=token.realm_id
        )
        
        # Prepare customer data with truncation - using correct field lengths
        customer_data = {
            'display_name': (order.user.get_full_name() or order.user.username)[:100],
            'first_name': (order.user.first_name or order.user.username)[:21],
            'last_name': (order.user.last_name or 'Customer')[:21],
            'email': (order.user.email or 'customer@example.com')[:100],
            'phone': (getattr(order, 'phone', '') or getattr(order.user, 'phone', '') or '0700000000')[:30],
            'address_line1': (getattr(order, 'shipping_address', '') or 'Nairobi, Kenya')[:500],
            'city': 'Nairobi',
            'state': 'Nairobi',
            'postal_code': '00100',
            'country': 'KE',
        }
        
        # Get or create customer in QuickBooks
        try:
            customer = service.get_or_create_customer(customer_data)
            customer_id = customer['Id']
            logger.info(f"Using customer ID: {customer_id}")
        except Exception as e:
            logger.error(f"Failed to create/get customer: {str(e)}")
            return {
                'success': False,
                'message': f'Failed to find/create customer: {str(e)}'
            }
        
        # Prepare invoice items from order items
        items = []
        order_items = order.items.all() if hasattr(order, 'items') else []
        
        if not order_items:
            logger.warning(f"Order #{order.order_number} has no items")
            items.append({
                'description': f'Order #{order.order_number} - Total'[:4000],
                'quantity': 1,
                'unit_price': float(order.total_amount),
                'amount': float(order.total_amount),
                'item_ref': '1',
                'item_name': 'Services'[:100],
            })
        else:
            for item in order_items:
                product_name = getattr(item.product, 'name', 'Product') if hasattr(item, 'product') else 'Product'
                description = f"{product_name} x {item.quantity}"[:4000]
                items.append({
                    'description': description,
                    'quantity': float(item.quantity) if hasattr(item, 'quantity') else 1,
                    'unit_price': float(item.price) if hasattr(item, 'price') else 0,
                    'amount': float((item.price * item.quantity) if hasattr(item, 'price') and hasattr(item, 'quantity') else item.price or 0),
                    'item_ref': '1',  # Default service item
                    'item_name': 'Services'[:100],
                })
        
        # Prepare invoice data - CRITICAL: invoice_number must be <= 21 chars
        # Use the order number directly (already <= 21 chars after fixing generate_order_number)
        invoice_number = order.order_number[:21]  # Ensure it's within limit
        
        invoice_data = {
            'customer_id': customer_id,
            'items': items,
            'total': float(order.total_amount),
            'due_date': (timezone.now() + timedelta(days=30)).date().isoformat(),
            'invoice_number': invoice_number,  # Must be <= 21 characters
            'notes': f"Order from Veg Galore - #{order.order_number}"[:5000],
        }
        
        logger.info(f"Creating invoice with number: {invoice_number}")
        
        # Create invoice in QuickBooks
        try:
            invoice = service.create_invoice(invoice_data)
            invoice_id = invoice['Id']
            invoice_doc_number = invoice.get('DocNumber', invoice_number)
            
            # Save invoice record to database
            qb_invoice, created = QuickBooksInvoice.objects.update_or_create(
                order=order,
                defaults={
                    'invoice_id': invoice_id,
                    'invoice_number': invoice_doc_number,
                    'customer_id': customer_id,
                    'sync_status': 'success',
                }
            )
            
            # Log success
            QuickBooksSyncLog.objects.create(
                order=order,
                action='create_invoice',
                status='success',
                message=f"Invoice {invoice_doc_number} created successfully",
            )
            
            logger.info(f"Invoice {invoice_doc_number} created for order #{order.order_number}")
            
            return {
                'success': True,
                'message': f"Invoice {invoice_doc_number} created successfully",
                'invoice_id': invoice_id,
                'invoice_number': invoice_doc_number,
            }
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to create invoice: {error_msg}")
            
            # Log error
            QuickBooksSyncLog.objects.create(
                order=order,
                action='create_invoice',
                status='error',
                message=f"Failed to create invoice",
                error_details=error_msg,
            )
            
            return {
                'success': False,
                'message': f'Failed to create invoice: {error_msg}'
            }
            
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Unexpected error in create_quickbooks_invoice: {error_msg}")
        return {
            'success': False,
            'message': f'Unexpected error: {error_msg}'
        }


def sync_order_status_to_quickbooks(order) -> Dict[str, Any]:
    """
    Update QuickBooks invoice status when order status changes
    
    Args:
        order: Django Order model instance
        
    Returns:
        Dictionary with success status and message
    """
    try:
        # Check if order has QuickBooks invoice
        if not hasattr(order, 'quickbooks_invoice') or not order.quickbooks_invoice:
            return {
                'success': False,
                'message': 'No QuickBooks invoice found for this order'
            }
        
        qb_invoice = order.quickbooks_invoice
        
        # If order is cancelled or refunded, void the invoice
        if order.status in ['cancelled', 'refunded']:
            from .models import QuickBooksToken
            
            token = QuickBooksToken.objects.filter(is_active=True).first()
            if not token:
                return {
                    'success': False,
                    'message': 'No active QuickBooks connection'
                }
            
            if token.is_expired():
                service = QuickBooksService(
                    access_token=token.access_token,
                    refresh_token=token.refresh_token,
                    realm_id=token.realm_id
                )
                new_token_data = service.refresh_access_token()
                token.access_token = new_token_data['access_token']
                token.refresh_token = new_token_data['refresh_token']
                token.expires_at = timezone.now() + timedelta(seconds=new_token_data['expires_in'])
                token.save()
            
            service = QuickBooksService(
                access_token=token.access_token,
                refresh_token=token.refresh_token,
                realm_id=token.realm_id
            )
            
            service.void_invoice(qb_invoice.invoice_id)
            
            qb_invoice.sync_status = 'voided'
            qb_invoice.save()
            
            return {
                'success': True,
                'message': f'Invoice {qb_invoice.invoice_number} voided successfully'
            }
        
        return {
            'success': True,
            'message': 'No action needed'
        }
        
    except Exception as e:
        logger.error(f"Error syncing order status: {str(e)}")
        return {
            'success': False,
            'message': f'Error syncing status: {str(e)}'
        }


def check_quickbooks_connection() -> Dict[str, Any]:
    """
    Check if QuickBooks is properly connected and token is valid
    
    Returns:
        Dictionary with connection status
    """
    from .models import QuickBooksToken
    
    try:
        token = QuickBooksToken.objects.filter(is_active=True).first()
        
        if not token:
            return {
                'connected': False,
                'message': 'No active QuickBooks connection found'
            }
        
        if token.is_expired():
            return {
                'connected': False,
                'message': 'Token is expired. Please reconnect.',
                'expires_at': token.expires_at
            }
        
        service = QuickBooksService(
            access_token=token.access_token,
            refresh_token=token.refresh_token,
            realm_id=token.realm_id
        )
        
        if service.test_connection():
            return {
                'connected': True,
                'message': 'Connection is active',
                'expires_at': token.expires_at,
                'realm_id': token.realm_id
            }
        else:
            return {
                'connected': False,
                'message': 'Connection test failed. Please reconnect.'
            }
            
    except Exception as e:
        logger.error(f"Error checking connection: {str(e)}")
        return {
            'connected': False,
            'message': f'Error checking connection: {str(e)}'
        }


def create_order_with_quickbooks_invoice(order) -> Dict[str, Any]:
    """
    Create an order and automatically generate a QuickBooks invoice
    
    This is the main function to call when an order is placed.
    It handles the entire process:
    1. Creates the order (already done)
    2. Generates the QuickBooks invoice
    3. Links the invoice to the order
    
    Args:
        order: Django Order model instance (already created)
        
    Returns:
        Dictionary with success status and invoice details
    """
    logger.info(f"Processing order #{order.order_number} for QuickBooks invoice")
    
    # Create the invoice in QuickBooks
    result = create_quickbooks_invoice(order)
    
    if result.get('success'):
        logger.info(f"✅ Order #{order.order_number} synced to QuickBooks")
        return {
            'success': True,
            'message': result.get('message'),
            'invoice_number': result.get('invoice_number'),
            'invoice_id': result.get('invoice_id'),
        }
    else:
        logger.warning(f"⚠️ Order #{order.order_number} not synced to QuickBooks: {result.get('message')}")
        return {
            'success': False,
            'message': result.get('message'),
            'warning': 'Order created but QuickBooks invoice failed'
        }