# -*- coding: utf-8 -*-

import json
import logging
import requests
from datetime import datetime
from odoo import http, fields, api, _
from odoo.http import request
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class YouSignWebhookController(http.Controller):
    """Controller to handle YouSign webhooks"""

    @http.route('/yousign/webhook', type='http', auth='public', methods=['POST'], csrf=False)
    def yousign_webhook(self):
        """Handle YouSign webhook notifications"""
        try:
            # Get the raw request data
            data = request.httprequest.get_data()
            _logger.info(f"🔔 YouSign webhook received: {data}")
            
            # Parse JSON data
            try:
                webhook_data = json.loads(data)
            except json.JSONDecodeError:
                _logger.error("❌ Invalid JSON in webhook data")
                return "Invalid JSON", 400
            
            # Extract webhook information
            event_type = webhook_data.get('event')
            signature_request_id = webhook_data.get('signatureRequest', {}).get('id')
            
            _logger.info(f"🔔 Webhook event: {event_type} for signature request: {signature_request_id}")
            
            if not signature_request_id:
                _logger.warning("⚠️ No signature request ID in webhook")
                return "No signature request ID", 400
            
            # Find the YouSign signature record
            yousign_record = request.env['yousign.signature'].sudo().search([
                ('signature_request_id', '=', signature_request_id)
            ], limit=1)
            
            if not yousign_record:
                _logger.warning(f"⚠️ No YouSign record found for signature request ID: {signature_request_id}")
                return "Record not found", 404
            
            # Handle different event types
            if event_type == 'signature_request.signed':
                _logger.info(f"✅ Document signed: {signature_request_id}")
                yousign_record._handle_signed_event(webhook_data)
                
            elif event_type == 'signature_request.completed':
                _logger.info(f"🎉 Document completed: {signature_request_id}")
                yousign_record._handle_completed_event(webhook_data)
                
            elif event_type == 'signature_request.refused':
                _logger.info(f"❌ Document refused: {signature_request_id}")
                yousign_record._handle_refused_event(webhook_data)
                
            elif event_type == 'signature_request.expired':
                _logger.info(f"⏰ Document expired: {signature_request_id}")
                yousign_record._handle_expired_event(webhook_data)
                
            else:
                _logger.info(f"ℹ️ Unhandled event type: {event_type}")
            
            return "OK", 200
            
        except Exception as e:
            _logger.error(f"❌ Webhook error: {str(e)}")
            return "Internal Server Error", 500

    @http.route('/yousign/webhook/test', type='http', auth='public', methods=['GET'], csrf=False)
    def yousign_webhook_test(self):
        """Test webhook endpoint"""
        return "YouSign webhook endpoint is working!", 200
