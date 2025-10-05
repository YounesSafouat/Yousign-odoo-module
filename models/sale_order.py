# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'
    
    yousign_signature_id = fields.Many2one('yousign.signature', string='YouSign Signature', readonly=True)
    yousign_signature_status = fields.Selection(related='yousign_signature_id.signature_status', string='YouSign Status', readonly=True)
    
    # Order lines HTML field that auto-updates
    order_lines_html = fields.Html(
        string='Order Lines HTML',
        compute='_compute_order_lines_html',
        store=True,
        help='HTML table of order lines for YouSign templates'
    )
    
    # Order lines text field that auto-updates
    order_lines_text = fields.Text(
        string='Order Lines Text',
        compute='_compute_order_lines_text',
        store=True,
        help='Plain text table of order lines for YouSign templates'
    )
    
    @api.depends('order_line', 'order_line.product_id', 'order_line.name', 'order_line.product_uom_qty', 
                 'order_line.price_unit', 'order_line.price_subtotal', 'amount_untaxed', 'amount_tax', 'amount_total')
    def _compute_order_lines_html(self):
        """Compute HTML table of order lines"""
        for order in self:
            order.order_lines_html = self._generate_order_lines_html(order)
    
    @api.depends('order_line', 'order_line.product_id', 'order_line.name', 'order_line.product_uom_qty', 
                 'order_line.price_unit', 'order_line.price_subtotal', 'amount_untaxed', 'amount_tax', 'amount_total')
    def _compute_order_lines_text(self):
        """Compute plain text table of order lines"""
        for order in self:
            order.order_lines_text = self._generate_order_lines_text(order)
    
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
        """Generate plain text table of order lines for YouSign template"""
        if not sale_order.order_line:
            return ''
        
        text_lines = []
        text_lines.append("=" * 80)
        text_lines.append(f"{'Produit':<40} {'Qté':>8} {'Prix Unit.':>12} {'Sous-total':>12}")
        text_lines.append("=" * 80)
        
        for line in sale_order.order_line:
            if not line.display_type:
                product_name = (line.name or line.product_id.name or '')[:38]
                uom = line.product_uom.name if line.product_uom else ''
                qty_str = f"{line.product_uom_qty} {uom}"
                text_lines.append(
                    f"{product_name:<40} {qty_str:>8} {line.price_unit:>11.2f} € {line.price_subtotal:>11.2f} €"
                )
        
        text_lines.append("=" * 80)
        text_lines.append(f"{'Total HT:':>68} {sale_order.amount_untaxed:>11.2f} €")
        text_lines.append(f"{'TVA:':>68} {sale_order.amount_tax:>11.2f} €")
        text_lines.append("=" * 80)
        text_lines.append(f"{'TOTAL TTC:':>68} {sale_order.amount_total:>11.2f} €")
        text_lines.append("=" * 80)
        
        return '\n'.join(text_lines)

    def action_send_for_yousign_signature(self):
        """Redirect to YouSign signature form with pre-filled data"""
        self.ensure_one()
        
        if not self.partner_id.email:
            raise UserError(_('Customer "%s" does not have an email address. Please set an email address for the customer before sending for YouSign signature.') % self.partner_id.name)
        
        # Check if already has a YouSign signature request
        if self.yousign_signature_id:
            raise UserError(_('This sale order already has a YouSign signature request.'))
        
        # Use the dedicated firstname and lastname fields from partner
        firstname = self.partner_id.firstname or ''
        lastname = self.partner_id.lastname or ''
        
        # If no dedicated fields, fall back to name parsing
        if not firstname and not lastname:
            customer_name = self.partner_id.name or ''
            
            # Handle names with commas (e.g., "ILLOUZ ANTOINE, youness")
            if ',' in customer_name:
                parts = customer_name.split(',')
                if len(parts) >= 2:
                    # Take the part after the comma as firstname, before as lastname
                    firstname = parts[1].strip()
                    lastname = parts[0].strip()
                else:
                    firstname = customer_name
                    lastname = ''
            else:
                # Regular name splitting
                name_parts = customer_name.split()
                if len(name_parts) >= 2:
                    firstname = name_parts[0]
                    lastname = ' '.join(name_parts[1:])
                else:
                    firstname = customer_name
                    lastname = ''
            
            # Ensure we have both firstname and lastname
            if not lastname and firstname:
                # If no lastname, use firstname as lastname and set firstname to empty
                lastname = firstname
                firstname = ''
        
        # Debug logging
        _logger = logging.getLogger(__name__)
        _logger.info(f"Creating YouSign record with: firstname='{firstname}', lastname='{lastname}', email='{self.partner_id.email}'")
        
        # Create YouSign signature record with pre-filled data
        yousign_record = self.env['yousign.signature'].create({
            'firstname': firstname,
            'lastname': lastname,
            'email': self.partner_id.email,
            'sale_order_id': self.id,
            'template_id': '',  # Leave empty for user to select
            'signature_status': 'draft'  # Set as draft until user sends
        })
        
        _logger.info(f"YouSign record created with ID: {yousign_record.id}, firstname: '{yousign_record.firstname}', lastname: '{yousign_record.lastname}', email: '{yousign_record.email}'")
        
        # Link the YouSign record to this sale order
        self.yousign_signature_id = yousign_record.id
        
        # Redirect to YouSign form for user to select template and send
        return {
            'name': _('Send for YouSign Signature'),
            'type': 'ir.actions.act_window',
            'res_model': 'yousign.signature',
            'res_id': yousign_record.id,
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_sale_order_id': self.id,
                'default_firstname': firstname,
                'default_lastname': lastname,
                'default_email': self.partner_id.email,
            }
        }

    def action_view_yousign_signature(self):
        """View the YouSign signature record"""
        self.ensure_one()
        
        if not self.yousign_signature_id:
            raise UserError(_('No YouSign signature request found for this sale order.'))
        
        return {
            'name': _('YouSign Signature'),
            'type': 'ir.actions.act_window',
            'res_model': 'yousign.signature',
            'res_id': self.yousign_signature_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
