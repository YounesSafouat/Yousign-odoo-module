# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class YouSignFieldMapping(models.Model):
    _name = 'yousign.field.mapping'
    _description = 'YouSign Field Mapping'
    _rec_name = 'display_name'
    _order = 'template_id, sequence'

    # Template information
    template_id = fields.Selection(selection='_get_yousign_templates', string='YouSign Template', required=True)
    template_name = fields.Char(string='Template Name', compute='_compute_template_name', store=True)
    
    # Field mapping
    model_name = fields.Char(string='Model', default='sale.order', help='The Odoo model to select fields from')
    odoo_field = fields.Char(string='Odoo Field', required=True, 
                            help='Field path in Odoo (e.g., partner_id.name, amount_total)')
    yousign_field = fields.Char(string='YouSign Field', required=True,
                              help='Field label in YouSign template (e.g., client_information, invoice_number)')
    
    # Display and organization
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(string='Active', default=True)
    
    # Computed fields
    display_name = fields.Char(string='Display Name', compute='_compute_display_name', store=True)
    
    @api.depends('template_id', 'odoo_field', 'yousign_field')
    def _compute_display_name(self):
        for record in self:
            template_name = dict(record._get_yousign_templates()).get(record.template_id, 'Unknown')
            record.display_name = f"{template_name}: {record.odoo_field} → {record.yousign_field}"
    
    @api.depends('template_id')
    def _compute_template_name(self):
        for record in self:
            template_name = dict(record._get_yousign_templates()).get(record.template_id, 'Unknown')
            record.template_name = template_name
    
    def _get_yousign_templates(self):
        """Get available YouSign templates"""
        try:
            config = self.env['res.config.settings'].get_yousign_config()
            api_key = config.get('api_key')
            base_url = config.get('base_url', 'https://api-sandbox.yousign.app/v3')
            
            if not api_key:
                return [('', 'No API key configured')]
            
            import requests
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            # Try multiple endpoints and parameters
            endpoints_to_try = [
                f'{base_url}/templates',
                f'{base_url}/templates?status=active',
                f'{base_url}/templates?limit=10',
                f'{base_url}/templates?status=active&limit=10',
            ]
            
            for endpoint in endpoints_to_try:
                _logger.info(f"🔍 Trying endpoint: {endpoint}")
                response = requests.get(endpoint, headers=headers, timeout=10)
                _logger.info(f"🔍 Response status: {response.status_code}")
                _logger.info(f"🔍 Response text: {response.text[:200]}...")
                
                if response.status_code == 200:
                    try:
                        response_data = response.json()
                        _logger.info(f"🔍 Parsed response: {response_data}")
                        
                        # Handle YouSign API response format: {"meta": {...}, "data": [...]}
                        if isinstance(response_data, dict) and 'data' in response_data:
                            templates = response_data['data']
                        else:
                            templates = response_data
                        
                        # Handle case where response might be a string
                        if isinstance(templates, str):
                            import json
                            templates = json.loads(templates)
                        
                        # Ensure templates is a list
                        if not isinstance(templates, list):
                            _logger.warning(f"Unexpected template response format: {type(templates)}")
                            continue  # Try next endpoint
                        
                        if templates:  # If we found templates, use them
                            template_list = []
                            for template in templates:
                                if isinstance(template, dict):
                                    template_id = template.get('id')
                                    template_name = template.get('name', 'Unnamed')
                                    template_status = template.get('status', 'unknown')
                                    template_list.append((template_id, f"{template_name} ({template_status})"))
                                else:
                                    _logger.warning(f"Unexpected template item format: {type(template)}")
                            
                            if template_list:
                                _logger.info(f"✅ Found {len(template_list)} templates!")
                                return template_list
                    except (ValueError, TypeError) as e:
                        _logger.error(f"Error parsing template response: {e}")
                        continue  # Try next endpoint
                else:
                    _logger.warning(f"Failed to fetch YouSign templates from {endpoint}: {response.status_code} - {response.text}")
            
            # If all endpoints failed or returned empty
            _logger.warning("All template endpoints returned empty or failed")
            return [('', 'No templates found - check YouSign dashboard')]
                
        except Exception as e:
            _logger.error(f"Error fetching YouSign templates: {e}")
            return [('', 'Error fetching templates')]
    
    @api.model
    def get_field_mappings(self, template_id):
        """Get field mappings for a specific template"""
        mappings = self.search([
            ('template_id', '=', template_id),
            ('active', '=', True)
        ], order='sequence')
        
        result = {}
        for mapping in mappings:
            result[mapping.yousign_field] = mapping.odoo_field
        
        return result
    
    def _get_available_odoo_fields(self):
        """Get basic fields for initial selection - relational fields will be handled dynamically"""
        return [
            # Direct sale order fields
            ('name', 'Sale Order Number'),
            ('date_order', 'Order Date'),
            ('validity_date', 'Validity Date'),
            ('amount_total', 'Total Amount'),
            ('amount_untaxed', 'Untaxed Amount'),
            ('amount_tax', 'Tax Amount'),
            ('note', 'Notes'),
            ('state', 'State'),
            ('sum_kwh', 'Total kWh'),
            ('amount_without_prime', 'Amount without Prime'),
            ('amount_ttc_without_prime', 'Amount TTC without Prime'),
            
            # Relational fields (these will trigger dynamic loading)
            ('partner_id', 'Customer (Partner) →'),
            ('user_id', 'Salesperson →'),
            ('team_id', 'Sales Team →'),
            ('payment_term_id', 'Payment Terms →'),
            ('order_line', 'Order Lines →'),
            ('invoice_ids', 'Invoices →'),
            ('picking_ids', 'Pickings →'),
        ]
    
    @api.model
    def get_field_details(self, field_path):
        """Get field details for a given field path"""
        try:
            if '.' in field_path:
                parts = field_path.split('.')
                model_name = 'sale.order'
                current_model = self.env[model_name]
                
                for part in parts:
                    if hasattr(current_model, part):
                        field_obj = current_model._fields[part]
                        if field_obj.type == 'many2one':
                            current_model = self.env[field_obj.comodel_name]
                        elif field_obj.type == 'one2many':
                            current_model = self.env[field_obj.comodel_name]
                        elif field_obj.type == 'many2many':
                            current_model = self.env[field_obj.comodel_name]
                        else:
                            # It's a regular field, return its details
                            return {
                                'field_name': part,
                                'field_label': field_obj.string or part,
                                'field_type': field_obj.type,
                                'model_name': current_model._name,
                                'model_label': current_model._description or current_model._name,
                                'is_relational': False
                            }
                
                # If we get here, it's a relational field
                return {
                    'field_name': parts[-1],
                    'field_label': current_model._fields[parts[-1]].string or parts[-1],
                    'field_type': current_model._fields[parts[-1]].type,
                    'model_name': current_model._name,
                    'model_label': current_model._description or current_model._name,
                    'is_relational': current_model._fields[parts[-1]].type in ['many2one', 'one2many', 'many2many']
                }
            else:
                # Direct field on sale.order
                field_obj = self.env['sale.order']._fields[field_path]
                return {
                    'field_name': field_path,
                    'field_label': field_obj.string or field_path,
                    'field_type': field_obj.type,
                    'model_name': 'sale.order',
                    'model_label': 'Sale Order',
                    'is_relational': field_obj.type in ['many2one', 'one2many', 'many2many']
                }
        except Exception as e:
            return {
                'error': str(e),
                'field_name': field_path,
                'is_relational': False
            }
    
    @api.model
    def get_related_fields(self, field_path):
        """Get fields available for a relational field"""
        try:
            if '.' in field_path:
                parts = field_path.split('.')
                model_name = 'sale.order'
                current_model = self.env[model_name]
                
                for part in parts:
                    if hasattr(current_model, part):
                        field_obj = current_model._fields[part]
                        if field_obj.type in ['many2one', 'one2many', 'many2many']:
                            current_model = self.env[field_obj.comodel_name]
                        else:
                            return {'error': f'Field {part} is not relational'}
                
                # Get fields from the target model
                fields_list = []
                for field_name, field_obj in current_model._fields.items():
                    if not field_obj.readonly and field_obj.store:
                        field_label = field_obj.string or field_name
                        fields_list.append({
                            'field_name': field_name,
                            'field_label': field_label,
                            'field_type': field_obj.type,
                            'is_relational': field_obj.type in ['many2one', 'one2many', 'many2many']
                        })
                
                return {
                    'model_name': current_model._name,
                    'model_label': current_model._description or current_model._name,
                    'fields': fields_list
                }
            else:
                # Direct relational field on sale.order
                field_obj = self.env['sale.order']._fields[field_path]
                if field_obj.type in ['many2one', 'one2many', 'many2many']:
                    target_model = self.env[field_obj.comodel_name]
                    fields_list = []
                    for field_name, field_obj in target_model._fields.items():
                        if not field_obj.readonly and field_obj.store:
                            field_label = field_obj.string or field_name
                            fields_list.append({
                                'field_name': field_name,
                                'field_label': field_label,
                                'field_type': field_obj.type,
                                'is_relational': field_obj.type in ['many2one', 'one2many', 'many2many']
                            })
                    
                    return {
                        'model_name': target_model._name,
                        'model_label': target_model._description or target_model._name,
                        'fields': fields_list
                    }
                else:
                    return {'error': f'Field {field_path} is not relational'}
        except Exception as e:
            return {'error': str(e)}

    @api.model
    def get_available_yousign_fields(self, template_id):
        """Get available YouSign fields for a template"""
        # This would ideally fetch from YouSign API, but for now return common fields
        return [
            'client_information',
            'invoice_number',
            'item_description',
            'quotation_date',
            'due_date',
            'amount',
            'customer_name',
            'customer_email',
            'customer_phone',
            'customer_address',
            'sale_representative',
            'total_kwh',
            'prime_amount',
        ]
