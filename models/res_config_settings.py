# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    yousign_api_key = fields.Char(
        string='YouSign API Key',
        config_parameter='yousign_integration.api_key',
        help='API key for YouSign integration'
    )
    
    yousign_base_url = fields.Char(
        string='YouSign Base URL',
        config_parameter='yousign_integration.base_url',
        default='https://api-sandbox.yousign.app/v3',
        help='Base URL for YouSign API (sandbox or production)'
    )
    
    yousign_environment = fields.Selection([
        ('sandbox', 'Sandbox'),
        ('production', 'Production'),
    ], string='Environment', default='sandbox', config_parameter='yousign_integration.environment')

    @api.model
    def get_yousign_config(self):
        """Get YouSign configuration"""
        return {
            'api_key': self.env['ir.config_parameter'].sudo().get_param('yousign_integration.api_key'),
            'base_url': self.env['ir.config_parameter'].sudo().get_param('yousign_integration.base_url', 'https://api-sandbox.yousign.app/v3'),
            'environment': self.env['ir.config_parameter'].sudo().get_param('yousign_integration.environment', 'sandbox'),
        }
    
    def test_yousign_connection(self):
        """Test YouSign API connection"""
        import requests
        import logging
        _logger = logging.getLogger(__name__)
        
        config = self.get_yousign_config()
        api_key = config.get('api_key')
        base_url = config.get('base_url')
        
        if not api_key:
            raise UserError(_('Please configure your YouSign API key first.'))
        
        try:
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            _logger.info(f"🔍 Testing YouSign API connection...")
            _logger.info(f"🔍 API Key: {api_key[:10]}...")
            _logger.info(f"🔍 Base URL: {base_url}")
            
            # Test API connection by fetching templates
            response = requests.get(f'{base_url}/templates', headers=headers, timeout=10)
            
            _logger.info(f"🔍 Response status: {response.status_code}")
            _logger.info(f"🔍 Response headers: {dict(response.headers)}")
            _logger.info(f"🔍 Response text: {response.text[:500]}...")
            
            if response.status_code == 200:
                templates = response.json()
                _logger.info(f"🔍 Parsed templates: {templates}")
                
                template_count = len(templates.get('data', [])) if isinstance(templates, dict) else len(templates)
                _logger.info(f"✅ YouSign API connection successful! Found {template_count} templates.")
                
                # Show template details
                template_names = []
                if isinstance(templates, dict) and 'data' in templates:
                    for template in templates['data']:
                        template_names.append(f"- {template.get('name', 'Unnamed')} (ID: {template.get('id', 'N/A')})")
                elif isinstance(templates, list):
                    for template in templates:
                        template_names.append(f"- {template.get('name', 'Unnamed')} (ID: {template.get('id', 'N/A')})")
                
                message = f"YouSign API connection successful!\nFound {template_count} templates:\n" + "\n".join(template_names)
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Success!',
                        'message': message,
                        'type': 'success',
                        'sticky': True,
                    }
                }
            else:
                error_msg = f"API Error {response.status_code}: {response.text}"
                _logger.error(f"❌ YouSign API connection failed: {error_msg}")
                raise UserError(_('YouSign API connection failed: %s') % error_msg)
                
        except requests.exceptions.RequestException as e:
            error_msg = f"Connection error: {str(e)}"
            _logger.error(f"❌ YouSign API connection error: {error_msg}")
            raise UserError(_('YouSign API connection error: %s') % error_msg)
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            _logger.error(f"❌ YouSign API unexpected error: {error_msg}")
            raise UserError(_('YouSign API error: %s') % error_msg)