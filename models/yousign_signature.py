# -*- coding: utf-8 -*-

import requests
import json
import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class YouSignSignature(models.Model):
    _name = 'yousign.signature'
    _description = 'YouSign Electronic Signature Request'
    _rec_name = 'display_name'
    _order = 'create_date desc'

    # Basic fields
    firstname = fields.Char(string='First Name')
    lastname = fields.Char(string='Last Name')
    email = fields.Char(string='Email', required=True)
    
    # Document integration
    sale_order_id = fields.Many2one('sale.order', string='Sale Order', 
                                   help='Link to the associated sale order')
    
    # YouSign configuration
    template_id = fields.Selection(selection='_get_yousign_templates', string='YouSign Template', required=False)
    
    # YouSign API fields
    signature_request_id = fields.Char(string='Signature Request ID', readonly=True)
    signature_status = fields.Selection([
        ('draft', 'Draft'),
        ('approval', 'Approval'),
        ('rejected', 'Rejected'),
        ('ongoing', 'Ongoing'),
        ('declined', 'Declined'),
        ('expired', 'Expired'),
        ('deleted', 'Deleted'),
        ('canceled', 'Canceled'),
        ('done', 'Done')
    ], string='Signature Status', default='draft', readonly=True)
    signature_link = fields.Char(string='Signature Link', readonly=True)
    
    # Date tracking fields
    signature_date = fields.Datetime(string='Signature Date', readonly=True, 
                                   help='Date when the document was signed')
    completion_date = fields.Datetime(string='Completion Date', readonly=True,
                                     help='Date when the signature process was completed')
    refusal_date = fields.Datetime(string='Refusal Date', readonly=True,
                                  help='Date when the document was refused')
    expiration_date = fields.Datetime(string='Expiration Date', readonly=True,
                                    help='Date when the document expired')
    
    # Signed document fields
    signed_document = fields.Binary(string='Signed Document', readonly=True,
                                  help='The signed PDF document')
    signed_document_name = fields.Char(string='Signed Document Name', readonly=True,
                                     help='Name of the signed document file')
    
    # YouSign API response fields
    yousign_request_name = fields.Char(string='YouSign Request Name', readonly=True,
                                      help='Name of the signature request in YouSign')
    created_at = fields.Datetime(string='Created At', readonly=True,
                                help='When the signature request was created in YouSign')
    updated_at = fields.Datetime(string='Updated At', readonly=True,
                                help='When the signature request was last updated in YouSign')
    time_zone = fields.Char(string='Time Zone', readonly=True,
                           help='Time zone of the signature request')
    delivery_mode = fields.Selection([
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('in_app', 'In App')
    ], string='Delivery Mode', readonly=True, help='How the signature request is delivered')
    
    # Signers information
    signers_info = fields.Text(string='Signers Information', readonly=True,
                              help='Information about all signers')
    signers_count = fields.Integer(string='Signers Count', readonly=True,
                                  help='Number of signers')
    signers_completed = fields.Integer(string='Signers Completed', readonly=True,
                                     help='Number of signers who have completed signing')
    
    # Approvers information
    approvers_info = fields.Text(string='Approvers Information', readonly=True,
                                help='Information about all approvers')
    approvers_count = fields.Integer(string='Approvers Count', readonly=True,
                                    help='Number of approvers')
    approvers_completed = fields.Integer(string='Approvers Completed', readonly=True,
                                       help='Number of approvers who have completed approval')
    
    # Documents information
    documents_info = fields.Text(string='Documents Information', readonly=True,
                               help='Information about all documents in the signature request')
    documents_count = fields.Integer(string='Documents Count', readonly=True,
                                    help='Number of documents')
    
    # Audit trail
    audit_trail_locale = fields.Char(string='Audit Trail Locale', readonly=True,
                                    help='Locale for audit trail')
    audit_trail_url = fields.Char(string='Audit Trail URL', readonly=True,
                                 help='URL to download the audit trail')
    
    # Reminder settings
    reminder_settings = fields.Text(string='Reminder Settings', readonly=True,
                                  help='Reminder settings for the signature request')
    
    # Workspace information
    workspace_id = fields.Char(string='Workspace ID', readonly=True,
                              help='YouSign workspace ID')
    
    # External reference
    external_id = fields.Char(string='External ID', readonly=True,
                             help='External reference ID')
    
    # Branding
    branding_id = fields.Char(string='Branding ID', readonly=True,
                             help='YouSign branding ID')
    
    # Custom experience
    custom_experience_id = fields.Char(string='Custom Experience ID', readonly=True,
                                     help='YouSign custom experience ID')
    
    # Computed fields
    display_name = fields.Char(string='Name', compute='_compute_display_name', store=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    
    # Template analysis fields
    template_required_fields = fields.Text(string='Required Fields', readonly=True, 
                                          help='Fields required by the selected template')

    @api.depends('firstname', 'lastname')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.firstname or ''} {record.lastname or ''}".strip()

    @api.model
    def _get_template_required_fields(self, template_id):
        """Get required fields for a specific template by testing API creation"""
        try:
            # Get YouSign configuration
            config = self.env['res.config.settings'].get_yousign_config()
            if not config.get('api_key'):
                return []
            
            base_url = config.get('base_url', 'https://api-sandbox.yousign.app/v3')
            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }
            
            # Try to create a signature request without placeholders to get required fields
            test_payload = {
                "name": "Template Field Detection Test",
                "delivery_mode": "email",
                "template_id": template_id
            }
            
            response = requests.post(f"{base_url}/signature_requests", json=test_payload, headers=headers, timeout=10)
            
            if response.status_code in [200, 201]:
                # Template has no required fields
                return []
            elif response.status_code == 400:
                error_data = response.json()
                error_detail = error_data.get('detail', '')
                
                # Parse error message to extract required fields
                if 'all_placeholders_not_replaced' in error_data.get('type', ''):
                    # Extract field names from error message
                    import re
                    # Look for field names in quotes
                    field_matches = re.findall(r'"([^"]+)"', error_detail)
                    required_fields = []
                    
                    for field in field_matches:
                        if field not in ['read_only_text', 'signature', 'text', 'checkbox', 'radio']:
                            required_fields.append(field)
                    
                    _logger.info(f"✅ Template {template_id} requires fields: {required_fields}")
                    return required_fields
                else:
                    _logger.warning(f"Template {template_id} error: {error_detail}")
                    return []
            else:
                _logger.error(f"Failed to test template {template_id}: {response.status_code} - {response.text}")
                return []
                
        except requests.exceptions.RequestException as e:
            _logger.error(f"Network error testing template {template_id}: {str(e)}")
            return []
        except Exception as e:
            _logger.error(f"Error testing template {template_id}: {str(e)}")
            return []

    @api.model
    def _get_yousign_templates(self):
        """Fetch all YouSign templates from API and return as selection options"""
        try:
            # Get YouSign configuration
            config = self.env['res.config.settings'].get_yousign_config()
            if not config.get('api_key'):
                return [('', 'No API key configured')]
            
            # Use configured base URL (sandbox or production)
            base_url = config.get('base_url', 'https://api-sandbox.yousign.app/v3')
            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }
            
            # Fetch templates from YouSign API
            response = requests.get(f"{base_url}/templates", headers=headers, timeout=10)
            
            if response.status_code == 200:
                templates_data = response.json()
                templates = templates_data.get('data', [])
                
                # Format as selection options: (template_id, template_name)
                selection_options = []
                for template in templates:
                    template_id = template.get('id')
                    template_name = template.get('name', f'Template {template_id[:8]}...')
                    status = template.get('status', 'unknown')
                    # Add status to the display name for better identification
                    display_name = f"{template_name} ({status})"
                    selection_options.append((template_id, display_name))
                
                _logger.info(f"✅ Fetched {len(selection_options)} YouSign templates from {base_url}")
                return selection_options
            else:
                _logger.error(f"Failed to fetch YouSign templates: {response.status_code} - {response.text}")
                return [('', f'Error fetching templates: {response.status_code}')]
                
        except requests.exceptions.RequestException as e:
            _logger.error(f"Network error fetching YouSign templates: {str(e)}")
            return [('', f'Network error: {str(e)}')]
        except Exception as e:
            _logger.error(f"Error fetching YouSign templates: {str(e)}")
            return [('', f'Error: {str(e)}')]

    def action_analyze_template(self):
        """Analyze the selected template to get required fields"""
        self.ensure_one()
        
        if not self.template_id:
            raise UserError(_('Please select a template first.'))
        
        required_fields = self._get_template_required_fields(self.template_id)
        
        if required_fields:
            fields_text = "Required fields for this template:\n" + "\n".join([f"• {field}" for field in required_fields])
        else:
            fields_text = "This template has no required placeholder fields."
        
        self.template_required_fields = fields_text
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Template Analysis'),
                'message': f'Found {len(required_fields)} required fields for template',
                'type': 'success',
                'sticky': False,
            }
        }

    def action_send_to_yousign(self):
        """Send document to YouSign for electronic signature"""
        self.ensure_one()
        
        _logger.info(f"Sending YouSign record: firstname='{self.firstname}', lastname='{self.lastname}', email='{self.email}'")
        
        # Only validate that we have a sale order linked
        if not self.sale_order_id:
            raise UserError(_('Please link a sale order to this record'))
        
        # Check if customer has email (needed for YouSign signer)
        if not self.email:
            raise UserError(_('Customer email is required for YouSign signature'))
        
        # Check if template is selected
        if not self.template_id:
            raise UserError(_('Please select a YouSign template before sending'))
        
        # Get YouSign configuration
        config = self.env['res.config.settings'].get_yousign_config()
        if not config.get('api_key'):
            raise UserError(_('YouSign API key is not configured. Please configure it in Settings > YouSign Configuration.'))
        
        # Prepare user data from sale order
        user_data = self._prepare_user_data()
        
        # Send template to client
        success, message, signature_id = self._send_template_to_client(
            self.template_id, user_data, self.email, f"{self.firstname} {self.lastname}", config['api_key']
        )
        
        if success:
            self.signature_request_id = signature_id
            self.signature_status = 'ongoing'
            self.signature_link = f"https://app-sandbox.yousign.app/procedures/{signature_id}"
            
            # Post message to sale order
            self.sale_order_id.message_post(
                body=f"YouSign signature request sent to {self.email}. Request ID: {signature_id}",
                message_type='notification'
            )
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': message,
                    'type': 'success',
                    'sticky': False,
                }
            }
        else:
            raise UserError(_('Error sending to YouSign: %s') % message)

    def _prepare_user_data(self):
        """Prepare clean, structured data for YouSign template fields"""
        sale_order = self.sale_order_id
        partner = sale_order.partner_id
        
        # Calculate KWh total from order lines
        total_kwh = sum(line.product_uom_qty * line.product_id.kwh for line in sale_order.order_line if line.product_id.kwh)
        
        # Calculate amounts without prime products
        amount_without_prime = sum(line.price_subtotal for line in sale_order.order_line if not line.product_id.prime_product)
        amount_ttc_without_prime = sum(line.price_total for line in sale_order.order_line if not line.product_id.prime_product)
        
        # Format client information - clean, structured data
        client_info_parts = []
        
        # Company name
        if partner.name:
            client_info_parts.append(f"Société: {partner.name}")
        
        # Contact person
        if self.firstname or self.lastname:
            client_info_parts.append(f"Contact: {self.firstname} {self.lastname}")
        
        # Address
        address_parts = []
        if partner.street:
            address_parts.append(partner.street)
        if partner.street2:
            address_parts.append(partner.street2)
        if partner.zip and partner.city:
            address_parts.append(f"{partner.zip} {partner.city}")
        elif partner.city:
            address_parts.append(partner.city)
        if partner.state_id:
            address_parts.append(partner.state_id.name)
        if partner.country_id:
            address_parts.append(partner.country_id.name)
        
        if address_parts:
            client_info_parts.append(f"Adresse: {', '.join(address_parts)}")
        
        # Contact information
        if partner.phone:
            client_info_parts.append(f"Téléphone: {partner.phone}")
        if partner.mobile:
            client_info_parts.append(f"Mobile: {partner.mobile}")
        if self.email:
            client_info_parts.append(f"Email: {self.email}")
        
        # Legal information (Pappers data)
        if partner.siret_pappers:
            client_info_parts.append(f"SIRET: {partner.siret_pappers}")
        if partner.siren_pappers:
            client_info_parts.append(f"SIREN: {partner.siren_pappers}")
        if partner.vat:
            client_info_parts.append(f"TVA: {partner.vat}")
        if partner.legal_form_pappers:
            client_info_parts.append(f"Forme juridique: {partner.legal_form_pappers}")
        if partner.business_activity_pappers:
            client_info_parts.append(f"Activité: {partner.business_activity_pappers}")
        
        # Format dates
        quotation_date = sale_order.date_order.strftime('%d/%m/%Y') if sale_order.date_order else ''
        due_date = sale_order.validity_date.strftime('%d/%m/%Y') if sale_order.validity_date else ''
        
        # Prepare item descriptions from order lines
        item_descriptions = []
        for line in sale_order.order_line:
            if line.product_id and not line.display_type:
                item_desc = f"• {line.product_id.name}"
                if line.product_uom_qty > 0:
                    item_desc += f" - Quantité: {line.product_uom_qty}"
                if line.price_unit > 0:
                    item_desc += f" - Prix unitaire: {line.price_unit:.2f} €"
                item_descriptions.append(item_desc)
        
        item_description = '\n'.join(item_descriptions) if item_descriptions else "Aucun article spécifié"
        
        # Prepare clean, structured data for YouSign template
        user_data = {
            # Clean template fields
            'client_information': '\n'.join(client_info_parts),
            'invoice_number': sale_order.name,
            'item_description': item_description,
            'quotation_date': quotation_date,
            'due_date': due_date,
            
            # Order lines - HTML table and text versions
            'order_lines_html': self._generate_order_lines_html(sale_order),
            'order_lines_text': self._generate_order_lines_text(sale_order),
            
            # Additional data for comprehensive mapping
            'firstname': self.firstname,
            'lastname': self.lastname,
            'email': self.email,
            'company': partner.name or '',
            'phone': partner.phone or '',
            'mobile': partner.mobile or '',
            'address': partner.street or '',
            'address2': partner.street2 or '',
            'city': partner.city or '',
            'zip': partner.zip or '',
            'state': partner.state_id.name if partner.state_id else '',
            'country': partner.country_id.name if partner.country_id else '',
            'devis_number': sale_order.name,
            'devis_date': quotation_date,
            'devis_amount': f"{sale_order.amount_total:.2f} €",
            'devis_amount_ht': f"{sale_order.amount_untaxed:.2f} €",
            'devis_amount_ttc': f"{sale_order.amount_total:.2f} €",
            'sale_representative': sale_order.sale_representative_id.name if sale_order.sale_representative_id else '',
            'total_kwh': f"{total_kwh:.0f} kWh",
            'amount_without_prime': f"{amount_without_prime:.2f} €",
            'amount_ttc_without_prime': f"{amount_ttc_without_prime:.2f} €",
            'siret': partner.siret_pappers or '',
            'siren': partner.siren_pappers or '',
            'legal_form': partner.legal_form_pappers or '',
            'legal_type': partner.legal_type_pappers or '',
            'capital_amount': f"{partner.capital_amount_pappers:.2f} €" if partner.capital_amount_pappers else '',
            'company_creation_date': partner.company_creation_date_pappers.strftime('%d/%m/%Y') if partner.company_creation_date_pappers else '',
            'business_activity': partner.business_activity_pappers or '',
            'workforce_size': partner.workforce_size_pappers or '',
            'rcs_status': partner.rcs_status_pappers or '',
            'vat': partner.vat or '',
            'website': partner.website or '',
            'comment': partner.comment or '',
            'user_id': sale_order.user_id.name if sale_order.user_id else '',
            'team_id': sale_order.team_id.name if sale_order.team_id else '',
            'payment_term': sale_order.payment_term_id.name if sale_order.payment_term_id else '',
            'validity_date': due_date,
        }
        
        return user_data

    def _build_template_fields(self, user_data):
        """Build template fields list using field mappings"""
        template_fields = []
        
        # Get field mappings for this template
        field_mappings = self.env['yousign.field.mapping'].get_field_mappings(self.template_id)
        
        if not field_mappings:
            _logger.warning(f"No field mappings found for template {self.template_id}")
            return []
        
        # Build template fields using mappings
        for yousign_field, odoo_field_path in field_mappings.items():
            try:
                # Get value from Odoo field path
                value = self._get_field_value(odoo_field_path, user_data)
                
                if value and str(value).strip():  # Only add non-empty values
                    template_fields.append({
                        "label": yousign_field,
                        "text": str(value).strip()
                    })
                    _logger.info(f"✅ Mapped {odoo_field_path} → {yousign_field}: {value}")
                else:
                    _logger.debug(f"⚠️ Skipped empty field: {odoo_field_path} → {yousign_field}")
                    
            except Exception as e:
                _logger.error(f"❌ Error mapping {odoo_field_path} → {yousign_field}: {e}")
        
        _logger.info(f"✅ Built {len(template_fields)} template fields using field mappings")
        return template_fields
    
    def _get_field_value(self, field_path, user_data):
        """Get value from Odoo field path"""
        if field_path in user_data:
            return user_data[field_path]
        
        # Handle complex field paths like 'partner_id.name' or 'order_line.name'
        if '.' in field_path:
            parts = field_path.split('.')
            current_obj = self.sale_order_id
            
            try:
                for i, part in enumerate(parts):
                    if hasattr(current_obj, part):
                        current_obj = getattr(current_obj, part)
                        
                        # Special handling for order_line fields
                        if part == 'order_line' and isinstance(current_obj, models.Model):
                            # For order_line fields, get the first line
                            if current_obj and len(current_obj) > 0:
                                current_obj = current_obj[0]
                            else:
                                return None
                    else:
                        return None
                
                return current_obj
            except Exception as e:
                _logger.error(f"Error getting field value for {field_path}: {e}")
                return None
        
        # Handle direct field access
        if hasattr(self.sale_order_id, field_path):
            return getattr(self.sale_order_id, field_path)
        
        return None

    def _send_template_to_client(self, template_id, user_data, signer_email, signer_name, api_key):
        """Send YouSign template to client with field pre-filling"""
        # Get YouSign configuration for base URL
        config = self.env['res.config.settings'].get_yousign_config()
        base_url = config.get('base_url', 'https://api-sandbox.yousign.app/v3')
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            # Step 1: Create signature request from template with placeholder replacement
            payload = {
                "name": f"Signature Request - {signer_name}",
                "delivery_mode": "email",
                "template_id": template_id,
                "template_placeholders": {
                    "read_only_text_fields": self._build_template_fields(user_data)
                }
            }
            
            response = requests.post(f"{base_url}/signature_requests", json=payload, headers=headers)
            
            if response.status_code in [200, 201]:
                result = response.json()
                signature_id = result.get('id')
                _logger.info(f"✅ Signature request created: {signature_id}")
                
                # Step 2: Get the signature request to find signer ID
                status_response = requests.get(f"{base_url}/signature_requests/{signature_id}", headers=headers)
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    signers = status_data.get('signers', [])
                    
                    if signers:
                        signer_id = signers[0].get('id')
                        _logger.info(f"📝 Found signer ID: {signer_id}")
                        
                        # Step 3: Update the existing signer's email and info
                        signer_update_payload = {
                            "info": {
                                "first_name": signer_name.split()[0] if signer_name.split() else signer_name,
                                "last_name": " ".join(signer_name.split()[1:]) if len(signer_name.split()) > 1 else "",
                                "email": signer_email,
                                "locale": "fr"
                            },
                            "delivery_mode": "email"
                        }
                        
                        signer_update_response = requests.patch(
                            f"{base_url}/signature_requests/{signature_id}/signers/{signer_id}",
                            json=signer_update_payload,
                            headers=headers
                        )
                        
                        if signer_update_response.status_code in [200, 204]:
                            _logger.info(f"✅ Signer updated successfully")
                            
                            # Step 4: Activate the signature request
                            activate_response = requests.post(
                                f"{base_url}/signature_requests/{signature_id}/activate",
                                headers=headers
                            )
                            
                            if activate_response.status_code in [200, 204]:
                                _logger.info(f"✅ Signature request activated successfully")
                                return True, f"Document sent successfully to {signer_email} with template placeholder replacement", signature_id
                            else:
                                _logger.error(f"❌ Activation failed: {activate_response.status_code} - {activate_response.text}")
                                return True, f"Signature request created successfully! Document sent to {signer_email}. Please check YouSign dashboard for activation status.", signature_id
                        else:
                            _logger.error(f"❌ Signer update failed: {signer_update_response.status_code} - {signer_update_response.text}")
                            return True, f"Signature request created successfully! Please check YouSign dashboard for signer configuration.",
                    else:
                        return True, f"Signature request created successfully! Please add signers in YouSign dashboard.", signature_id
                else:
                    return True, f"Signature request created successfully! Please check YouSign dashboard for status.", signature_id
            else:
                return False, f"Failed to create signature request: {response.text}", None
                
        except Exception as e:
            return False, f"Error: {str(e)}", None

    def action_check_signature_status(self):
        """Check and update signature status"""
        self.ensure_one()
        
        if not self.signature_request_id:
            return
        
        config = self.env['res.config.settings'].get_yousign_config()
        if not config.get('api_key'):
            raise UserError(_('YouSign API key is not configured.'))
        
        base_url = config.get('base_url', 'https://api-sandbox.yousign.app/v3')
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.get(f"{base_url}/signature_requests/{self.signature_request_id}", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'draft')
                
                # Update basic status
                self.signature_status = status
                
                # Update comprehensive information from YouSign API response
                self._update_signature_info_from_api(data)
                
                _logger.info(f"✅ Status updated for {self.signature_request_id}: {status}")
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Status Updated'),
                        'message': f'Signature status updated to: {status}',
                        'type': 'success',
                        'sticky': False,
                    }
                }
                
        except Exception as e:
            _logger.error(f"Error checking signature status: {str(e)}")
            raise UserError(_('Error checking signature status: %s') % str(e))
    
    def _update_signature_info_from_api(self, data):
        """Update signature information from YouSign API response"""
        self.ensure_one()
        
        try:
            # Basic information
            self.yousign_request_name = data.get('name', '')
            self.time_zone = data.get('time_zone', '')
            self.delivery_mode = data.get('delivery_mode', 'email')
            self.workspace_id = data.get('workspace_id', '')
            self.external_id = data.get('external_id', '')
            self.branding_id = data.get('branding_id', '')
            self.custom_experience_id = data.get('custom_experience_id', '')
            self.audit_trail_locale = data.get('audit_trail_locale', '')
            
            # Dates
            if data.get('created_at'):
                self.created_at = self._parse_yousign_datetime(data['created_at'])
            if data.get('updated_at'):
                self.updated_at = self._parse_yousign_datetime(data['updated_at'])
            if data.get('expiration_date'):
                self.expiration_date = self._parse_yousign_datetime(data['expiration_date'])
            
            # Signers information
            signers = data.get('signers', [])
            self.signers_count = len(signers)
            self.signers_completed = len([s for s in signers if s.get('status') == 'signed'])
            self.signers_info = self._format_signers_info(signers)
            
            # Approvers information
            approvers = data.get('approvers', [])
            self.approvers_count = len(approvers)
            self.approvers_completed = len([a for a in approvers if a.get('status') == 'approved'])
            self.approvers_info = self._format_approvers_info(approvers)
            
            # Documents information
            documents = data.get('documents', [])
            self.documents_count = len(documents)
            self.documents_info = self._format_documents_info(documents)
            
            # Reminder settings
            reminder_settings = data.get('reminder_settings', {})
            self.reminder_settings = json.dumps(reminder_settings, indent=2) if reminder_settings else ''
            
            # Status-specific updates
            status = data.get('status', 'draft')
            if status == 'done' and not self.signature_date:
                self.signature_date = fields.Datetime.now()
                self.completion_date = fields.Datetime.now()
            elif status == 'declined' and not self.refusal_date:
                self.refusal_date = fields.Datetime.now()
            elif status == 'expired' and not self.expiration_date:
                self.expiration_date = fields.Datetime.now()
            
            # Get signed document URL if available
            if documents and status == 'done':
                for doc in documents:
                    if doc.get('file', {}).get('url'):
                        self.signature_link = doc['file']['url']
                        break
            
            _logger.info(f"✅ Comprehensive signature info updated for {self.signature_request_id}")
            
        except Exception as e:
            _logger.error(f"❌ Error updating signature info: {str(e)}")
    
    def _parse_yousign_datetime(self, datetime_str):
        """Parse YouSign datetime string to Odoo datetime"""
        try:
            from datetime import datetime
            # YouSign uses ISO format: 2025-10-03T10:58:05+00:00
            dt = datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
            return dt
        except Exception as e:
            _logger.error(f"❌ Error parsing datetime {datetime_str}: {str(e)}")
            return False
    
    def _format_signers_info(self, signers):
        """Format signers information for display"""
        if not signers:
            return ''
        
        info_lines = []
        for signer in signers:
            name = signer.get('first_name', '') + ' ' + signer.get('last_name', '')
            email = signer.get('email', '')
            status = signer.get('status', '')
            info_lines.append(f"• {name} ({email}) - Status: {status}")
        
        return '\n'.join(info_lines)
    
    def _format_approvers_info(self, approvers):
        """Format approvers information for display"""
        if not approvers:
            return ''
        
        info_lines = []
        for approver in approvers:
            name = approver.get('first_name', '') + ' ' + approver.get('last_name', '')
            email = approver.get('email', '')
            status = approver.get('status', '')
            info_lines.append(f"• {name} ({email}) - Status: {status}")
        
        return '\n'.join(info_lines)
    
    def _format_documents_info(self, documents):
        """Format documents information for display"""
        if not documents:
            return ''
        
        info_lines = []
        for doc in documents:
            name = doc.get('name', 'Unknown')
            nature = doc.get('nature', '')
            info_lines.append(f"• {name} ({nature})")
        
        return '\n'.join(info_lines)

    def action_view_sale_order(self):
        """Redirect to the associated sale order"""
        self.ensure_one()
        
        if not self.sale_order_id:
            raise UserError(_('No sale order associated with this signature request.'))
        
        return {
            'name': _('Sale Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': self.sale_order_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.model
    def cron_check_signature_status(self):
        """Cron job to check signature status for all pending requests"""
        pending_records = self.search([
            ('signature_status', 'in', ['sent']),
            ('signature_request_id', '!=', False)
        ])
        
        config = self.env['res.config.settings'].get_yousign_config()
        if not config.get('api_key'):
            _logger.warning("YouSign API key not configured, skipping status check")
            return
        
        base_url = config.get('base_url', 'https://api-sandbox.yousign.app/v3')
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json"
        }
        
        for record in pending_records:
            try:
                response = requests.get(f"{base_url}/signature_requests/{record.signature_request_id}", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    status = data.get('status', 'draft')
                    
                    if status != record.signature_status:
                        record.signature_status = status
                        
                        if status == 'signed':
                            record.signature_date = fields.Datetime.now()
                            
                            # Post message to sale order
                            record.sale_order_id.message_post(
                                body=f"Document signed by {record.display_name} on {record.signature_date}",
                                message_type='notification'
                            )
                            
                            # Get signed document URL
                            documents = data.get('documents', [])
                            if documents:
                                record.signature_document_url = documents[0].get('file', {}).get('url')
                
            except Exception as e:
                _logger.error(f"Error checking status for {record.signature_request_id}: {str(e)}")
    
    def _generate_order_lines_html(self, sale_order):
        """Generate HTML table of order lines for YouSign template"""
        if not sale_order.order_line:
            return ''
        
        html = '''
<table border="1" cellpadding="5" cellspacing="0" style="border-collapse: collapse; width: 100%; font-family: Arial, sans-serif;">
    <thead>
        <tr style="background-color: #4CAF50; color: white;">
            <th style="text-align: left; padding: 10px;">Produit / Service</th>
            <th style="text-align: center; padding: 10px;">Quantité</th>
            <th style="text-align: right; padding: 10px;">Prix Unitaire</th>
            <th style="text-align: right; padding: 10px;">Sous-total</th>
        </tr>
    </thead>
    <tbody>
'''
        
        # Add each order line
        for line in sale_order.order_line:
            if not line.display_type:  # Skip section and note lines
                product_name = line.name or line.product_id.name or ''
                html += f'''
        <tr>
            <td style="padding: 8px;">{product_name}</td>
            <td style="text-align: center; padding: 8px;">{line.product_uom_qty} {line.product_uom.name if line.product_uom else ''}</td>
            <td style="text-align: right; padding: 8px;">{line.price_unit:.2f} €</td>
            <td style="text-align: right; padding: 8px;">{line.price_subtotal:.2f} €</td>
        </tr>
'''
        
        # Add totals
        html += f'''
    </tbody>
    <tfoot>
        <tr style="background-color: #f9f9f9;">
            <td colspan="3" style="text-align: right; padding: 10px; font-weight: bold;">Total HT:</td>
            <td style="text-align: right; padding: 10px; font-weight: bold;">{sale_order.amount_untaxed:.2f} €</td>
        </tr>
        <tr style="background-color: #f9f9f9;">
            <td colspan="3" style="text-align: right; padding: 10px;">TVA ({sale_order.amount_tax / sale_order.amount_untaxed * 100 if sale_order.amount_untaxed else 0:.1f}%):</td>
            <td style="text-align: right; padding: 10px;">{sale_order.amount_tax:.2f} €</td>
        </tr>
        <tr style="background-color: #4CAF50; color: white;">
            <td colspan="3" style="text-align: right; padding: 10px; font-weight: bold; font-size: 1.1em;">Total TTC:</td>
            <td style="text-align: right; padding: 10px; font-weight: bold; font-size: 1.1em;">{sale_order.amount_total:.2f} €</td>
        </tr>
    </tfoot>
</table>
'''
        
        return html
    
    def _generate_order_lines_text(self, sale_order):
        """Generate clean, simple order lines text for YouSign"""
        if not sale_order.order_line:
            return ''
        
        text_lines = []
        
        # Simple header
        text_lines.append("DÉTAIL DES PRESTATIONS")
        text_lines.append("")
        
        # Simple item list
        for line in sale_order.order_line:
            if not line.display_type:
                product_name = line.name or line.product_id.name or ''
                qty = line.product_uom_qty
                price = line.price_unit
                subtotal = line.price_subtotal
                
                # Simple format: Product name
                text_lines.append(f"• {product_name}")
                
                # Quantity and price on next line
                text_lines.append(f"  Quantité: {qty:.0f} × {price:.2f}€ = {subtotal:.2f}€")
                text_lines.append("")
        
        # Simple totals
        text_lines.append("RÉCAPITULATIF:")
        text_lines.append(f"Sous-total HT: {sale_order.amount_untaxed:.2f}€")
        text_lines.append(f"TVA: {sale_order.amount_tax:.2f}€")
        text_lines.append(f"TOTAL TTC: {sale_order.amount_total:.2f}€")
        
        return '\n'.join(text_lines)
    
    # Webhook handling methods
    def _handle_signed_event(self, webhook_data):
        """Handle document signed event"""
        self.ensure_one()
        
        # Update status
        self.signature_status = 'signed'
        self.signature_date = fields.Datetime.now()
        
        # Log the event
        _logger.info(f"✅ Document signed: {self.signature_request_id} at {self.signature_date}")
        
        # Add message to sale order chatter
        if self.sale_order_id:
            self.sale_order_id.message_post(
                body=f"📝 Document signed by {self.firstname} {self.lastname} ({self.email}) on {self.signature_date.strftime('%d/%m/%Y %H:%M')}",
                message_type='notification'
            )
    
    def _handle_completed_event(self, webhook_data):
        """Handle document completed event"""
        self.ensure_one()
        
        # Update status
        self.signature_status = 'completed'
        self.completion_date = fields.Datetime.now()
        
        # Download signed document
        self._download_signed_document()
        
        # Log the event
        _logger.info(f"🎉 Document completed: {self.signature_request_id} at {self.completion_date}")
        
        # Add message to sale order chatter
        if self.sale_order_id:
            self.sale_order_id.message_post(
                body=f"✅ Document signature process completed on {self.completion_date.strftime('%d/%m/%Y %H:%M')}",
                message_type='notification'
            )
    
    def _handle_refused_event(self, webhook_data):
        """Handle document refused event"""
        self.ensure_one()
        
        # Update status
        self.signature_status = 'refused'
        self.refusal_date = fields.Datetime.now()
        
        # Log the event
        _logger.info(f"❌ Document refused: {self.signature_request_id} at {self.refusal_date}")
        
        # Add message to sale order chatter
        if self.sale_order_id:
            self.sale_order_id.message_post(
                body=f"❌ Document signature was refused on {self.refusal_date.strftime('%d/%m/%Y %H:%M')}",
                message_type='notification'
            )
    
    def _handle_expired_event(self, webhook_data):
        """Handle document expired event"""
        self.ensure_one()
        
        # Update status
        self.signature_status = 'expired'
        self.expiration_date = fields.Datetime.now()
        
        # Log the event
        _logger.info(f"⏰ Document expired: {self.signature_request_id} at {self.expiration_date}")
        
        # Add message to sale order chatter
        if self.sale_order_id:
            self.sale_order_id.message_post(
                body=f"⏰ Document signature expired on {self.expiration_date.strftime('%d/%m/%Y %H:%M')}",
                message_type='notification'
            )
    
    def _download_signed_document(self):
        """Download the signed document from YouSign"""
        self.ensure_one()
        
        try:
            # Get YouSign configuration
            config = self.env['res.config.settings'].get_yousign_config()
            api_key = config.get('api_key')
            base_url = config.get('base_url', 'https://api-sandbox.yousign.app/v3')
            
            if not api_key:
                _logger.error("❌ No YouSign API key configured")
                return
            
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            # Download signed document
            response = requests.get(
                f'{base_url}/signature_requests/{self.signature_request_id}/documents',
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                documents = response.json()
                if documents and len(documents) > 0:
                    # Get the first document (usually the main document)
                    document = documents[0]
                    document_id = document.get('id')
                    
                    # Download the actual document content
                    doc_response = requests.get(
                        f'{base_url}/documents/{document_id}/download',
                        headers=headers,
                        timeout=30
                    )
                    
                    if doc_response.status_code == 200:
                        # Store the signed document
                        self.signed_document = doc_response.content
                        self.signed_document_name = f"signed_{self.sale_order_id.name if self.sale_order_id else 'document'}.pdf"
                        
                        _logger.info(f"✅ Signed document downloaded: {self.signed_document_name}")
                        
                        # Add attachment to sale order
                        if self.sale_order_id:
                            self.env['ir.attachment'].create({
                                'name': self.signed_document_name,
                                'type': 'binary',
                                'datas': doc_response.content.encode('base64'),
                                'res_model': 'sale.order',
                                'res_id': self.sale_order_id.id,
                                'mimetype': 'application/pdf'
                            })
                    else:
                        _logger.error(f"❌ Failed to download document: {doc_response.status_code}")
                else:
                    _logger.warning("⚠️ No documents found in signature request")
            else:
                _logger.error(f"❌ Failed to get documents: {response.status_code}")
                
        except Exception as e:
            _logger.error(f"❌ Error downloading signed document: {str(e)}")
    
    def action_view_signed_document(self):
        """View the signed document"""
        self.ensure_one()
        
        if not self.signed_document:
            raise UserError(_('No signed document available'))
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/yousign.signature/{self.id}/signed_document/{self.signed_document_name}',
            'target': 'new',
        }
