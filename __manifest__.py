# -*- coding: utf-8 -*-
{
    'name': "YouSign Integration",

    'summary': "Integration with YouSign electronic signature service",

    'description': """
YouSign Integration Module
==========================

This module provides integration with YouSign electronic signature service for Odoo.
It allows sending sale orders and other documents for electronic signature through YouSign API.

Features:
---------
* Send sale orders for electronic signature via YouSign
* Template-based signature requests with field pre-filling
* Signature status tracking and monitoring
* Integration with Odoo's sale order workflow
* Support for multiple YouSign templates
* Automatic signature status updates

Requirements:
-------------
* YouSign API account (sandbox or production)
* Valid YouSign API key
* Internet connection for API calls

Configuration:
--------------
1. Install the module
2. Configure YouSign API settings in Settings > YouSign Configuration
3. Set up signature templates in YouSign
4. Use the "Send for YouSign" button on sale orders
    """,

    'author': "Blackswantechnology",
    'website': "https://agence-blackswan.com/",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Sales/Sales',
    'version': '1.0.0',

    # any module necessary for this one to work correctly
    'depends': ['sale_management', 'mail', 'contacts', 'nely_signature'],

    # Assets
    'assets': {
        'web.assets_backend': [
            'yousign_integration/static/src/css/yousign_settings.css',
        ],
    },

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/groups.xml',
        'data/ir_actions_server.xml',
        'views/yousign_signature_views.xml',
        'views/sale_order_views.xml',
        'views/res_config_settings.xml',
        'views/yousign_field_mapping_views.xml',
        'views/menu.xml',
    ],
    
    # Controllers
    'controllers': [
        'controllers/yousign_webhook.py',
    ],
    
    # only loaded in demonstration mode
    'demo': [
        # 'demo/demo.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
