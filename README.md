# YouSign Integration Module

## 📋 Overview

This module integrates YouSign electronic signature service with Odoo, enabling automated document signing workflows directly from Sales Orders. It provides a complete solution for sending sales quotations and contracts for electronic signature through YouSign's API.

**Version:** 1.0.0  
**Author:** Blackswantechnology  
**License:** LGPL-3  
**Odoo Version:** 18.0  
**Category:** Sales/YouSign

---

## 🎯 Features

### Core Features
- ✅ **YouSign API Integration** - Connect to YouSign sandbox or production environment
- ✅ **Template Management** - Fetch and use YouSign document templates
- ✅ **Dynamic Field Mapping** - Map Odoo fields to YouSign template placeholders with visual field selector
- ✅ **Sales Order Integration** - Send quotations for signature directly from Sales Orders
- ✅ **Signature Tracking** - Real-time status updates (draft, ongoing, done, expired, etc.)
- ✅ **Automated Status Checks** - Scheduled task to check signature status automatically
- ✅ **Manual Status Updates** - One-click status refresh from the UI

### Configuration Features
- 🔧 API Key management (sandbox/production)
- 🔧 Base URL configuration for different environments
- 🔧 Template selection via dropdown
- 🔧 Custom field mappings per template
- 🔧 User access groups and permissions

---

## 📊 Database Tables

### Main Models

#### 1. `yousign.signature`
Stores signature requests sent to YouSign.

**Table Name:** `yousign_signature`

**Fields:**
| Field Name | Type | Description |
|------------|------|-------------|
| `id` | Integer | Primary key |
| `firstname` | Char | Signer's first name |
| `lastname` | Char | Signer's last name |
| `email` | Char | Signer's email address |
| `phone` | Char | Signer's phone number (optional) |
| `sale_order_id` | Many2one | Link to Sales Order (`sale.order`) |
| `template_id` | Selection | YouSign template ID |
| `yousign_id` | Char | YouSign signature request ID |
| `status` | Selection | Signature status (draft, ongoing, done, etc.) |
| `signature_link` | Char | Link to signature page |
| `signer_id` | Char | YouSign signer ID |
| `document_id` | Char | YouSign document ID |
| `created_at` | Datetime | Creation timestamp |
| `expiration_date` | Date | Signature expiration date |

**Relationships:**
- `sale_order_id` → `sale.order.id` (Many2one)

---

#### 2. `yousign.field.mapping`
Stores mappings between Odoo fields and YouSign template placeholders.

**Table Name:** `yousign_field_mapping`

**Fields:**
| Field Name | Type | Description |
|------------|------|-------------|
| `id` | Integer | Primary key |
| `template_id` | Selection | YouSign template ID |
| `template_name` | Char | Template display name (computed) |
| `model_name` | Char | Source Odoo model (default: `sale.order`) |
| `odoo_field` | Char | Odoo field path (e.g., `partner_id.name`) |
| `yousign_field` | Char | YouSign template field name |
| `sequence` | Integer | Display order |
| `active` | Boolean | Active/Inactive status |
| `display_name` | Char | Computed display name |

**Indexes:**
- `template_id, sequence` (for ordering)

---

#### 3. Extended: `sale.order`
Adds YouSign integration to Sales Orders.

**New Fields:**
| Field Name | Type | Description |
|------------|------|-------------|
| `yousign_signature_id` | Many2one | Link to `yousign.signature` |
| `yousign_status` | Selection | Related signature status |
| `yousign_signature_link` | Char | Related signature link |

---

#### 4. Extended: `res.config.settings`
Adds YouSign configuration settings.

**New Fields:**
| Field Name | Type | Description |
|------------|------|-------------|
| `yousign_api_key` | Char | YouSign API key |
| `yousign_base_url` | Char | API base URL (sandbox/production) |

**Storage:** Stored in `ir.config_parameter`

---

## 🚀 Installation

### Prerequisites
- Odoo 18.0 or later
- Python 3.10+
- `requests` library (for API calls)
- YouSign account (sandbox or production)

### Steps

1. **Copy the module** to your Odoo addons directory:
   ```bash
   cp -r yousign_integration /path/to/odoo/addons/
   ```

2. **Update Odoo Apps List:**
   - Go to Apps menu
   - Click "Update Apps List"
   - Search for "YouSign Integration"

3. **Install the module:**
   - Click "Install" button

4. **Configure API credentials:**
   - Go to Settings → General Settings
   - Scroll to "YouSign Integration" section
   - Enter your YouSign API key
   - Set Base URL:
     - Sandbox: `https://api-sandbox.yousign.app/v3`
     - Production: `https://api.yousign.app/v3`
   - Click "Save"

---

## 📖 How to Use

### Step 1: Configure Field Mappings

1. **Navigate to YouSign → Field Mappings**

2. **Create a new mapping:**
   - Click "Nouveau" (New)
   - Select YouSign Template
   - Click "Odoo Field" input to open the field selector
   - Navigate through fields (e.g., Sales Order → Customer → Name)
   - Enter YouSign Field name (e.g., `client_information`)
   - Save

3. **Example Mappings:**

| Odoo Field | YouSign Field | Description |
|------------|---------------|-------------|
| `partner_id.name` | `client_information` | Customer name |
| `name` | `invoice_number` | Sale order number |
| `order_line.name` | `item_description` | Product description |
| `date_order` | `quotation_date` | Order date |
| `validity_date` | `due_date` | Validity date |
| `partner_id.firstname` | `firstname` | Signer first name |
| `partner_id.lastname` | `lastname` | Signer last name |

### Step 2: Send a Quotation for Signature

1. **Open a Sales Order**
   - Go to Sales → Orders → Sales Orders
   - Open or create a sale order

2. **Fill Required Information:**
   - Ensure customer has an email address
   - Ensure customer has firstname/lastname (for signing)

3. **Send to YouSign:**
   - Click "Send to YouSign" button
   - System creates signature request automatically
   - Customer receives signature email

4. **Track Status:**
   - Status appears on the sale order
   - Click "Check YouSign Status" to update manually
   - Or wait for automated check (runs every 30 minutes)

### Step 3: Monitor Signatures

1. **View All Signature Requests:**
   - Go to YouSign → Signature Requests
   - See all signatures with their status

2. **Status Meanings:**
   - **Draft** - Created but not sent yet
   - **Ongoing** - Sent, waiting for signature
   - **Done** - Successfully signed
   - **Expired** - Signature period expired
   - **Canceled** - Manually canceled
   - **Failed** - Error occurred

3. **Actions Available:**
   - View signature link
   - Check status (manual refresh)
   - View related sale order
   - Resend if needed

---

## 🔧 Technical Details

### Module Structure

```
yousign_integration/
├── __init__.py
├── __manifest__.py
├── README.md
├── models/
│   ├── __init__.py
│   ├── yousign_signature.py          # Main signature model
│   ├── yousign_field_mapping.py      # Field mapping model
│   ├── sale_order.py                 # Sales order extension
│   └── res_config_settings.py        # Configuration settings
├── views/
│   ├── yousign_signature_views.xml   # Signature request views
│   ├── yousign_field_mapping_views.xml  # Field mapping views
│   ├── sale_order_views.xml          # Sale order customizations
│   ├── res_config_settings.xml       # Settings view
│   └── menu.xml                      # Menu structure
├── security/
│   ├── ir.model.access.csv          # Access rights
│   └── groups.xml                    # User groups
├── data/
│   └── ir_actions_server.xml         # Automated actions
├── static/
│   ├── description/
│   │   └── icon.png                  # Module icon
│   └── src/
│       └── css/
│           └── yousign_settings.css  # Custom styles
```

### Key Methods

#### `yousign.signature`

**`action_send_to_yousign()`**
- Validates data (email, firstname, lastname)
- Fetches field mappings
- Prepares template data
- Creates signature request via API
- Stores YouSign IDs and links

**`action_check_signature_status()`**
- Fetches current status from YouSign
- Updates local record
- Manual trigger from UI

**`cron_check_signature_status()`**
- Automated scheduled action
- Checks all ongoing signatures
- Runs every 30 minutes

**`_prepare_user_data()`**
- Gathers data from sale order and partner
- Includes custom NELY fields
- Returns comprehensive data dictionary

**`_build_template_fields()`**
- Uses field mappings to build template data
- Fetches values using field paths
- Filters out empty values

**`_get_field_value(field_path, user_data)`**
- Resolves complex field paths (e.g., `partner_id.name`)
- Handles related models
- Returns field value

#### `yousign.field.mapping`

**`_get_yousign_templates()`**
- Fetches available templates from YouSign API
- Returns list of (id, name) tuples for dropdown

**`_get_available_odoo_fields()`**
- Returns available fields from sale.order model
- Used as base for field selector

**`get_related_fields(field_path)`**
- Returns fields from related model
- Enables drilling down into relationships

---

## 🔄 Workflow

### Signature Request Flow

```
1. User clicks "Send to YouSign" on Sale Order
         ↓
2. System validates required data
   - Customer email
   - Customer firstname/lastname
         ↓
3. System fetches field mappings for selected template
         ↓
4. System gathers data from Sale Order using field paths
   - partner_id.name → "John Doe"
   - date_order → "2025-01-15"
   - etc.
         ↓
5. API Call 1: Create signature request
   POST /signature_requests
   - Returns: signature_request_id
         ↓
6. API Call 2: Update signer information
   PATCH /signature_requests/{id}/signers/{signer_id}
   - Sets: firstname, lastname, email
         ↓
7. API Call 3: Activate signature request
   POST /signature_requests/{id}/activate
   - Sends email to signer
   - Returns: signature_link
         ↓
8. System stores:
   - yousign_id (signature request ID)
   - signer_id
   - signature_link
   - status = 'ongoing'
         ↓
9. Customer receives email → clicks link → signs document
         ↓
10. Automated check (every 30 min) or manual check
    GET /signature_requests/{id}
         ↓
11. Status updated in Odoo:
    - ongoing → done (when signed)
    - ongoing → expired (if timeout)
```

---

## 🛠️ Configuration

### API Endpoints

**Sandbox:**
- Base URL: `https://api-sandbox.yousign.app/v3`
- Used for testing

**Production:**
- Base URL: `https://api.yousign.app/v3`
- Used for real signatures

### Automated Actions

**Scheduled Action: Check Signature Status**
- **Frequency:** Every 30 minutes
- **Purpose:** Update signature statuses automatically
- **Model:** `yousign.signature`
- **Method:** `cron_check_signature_status`

### Access Rights

**Groups:**
- `yousign_integration.group_yousign_user` - Basic user
- `yousign_integration.group_yousign_manager` - Manager (full access)

---

## 📝 Changelog

### Version 1.0.0 (2025-01-15)
- ✅ Initial release
- ✅ YouSign API v3 integration
- ✅ Template selection and management
- ✅ Dynamic field mapping with visual field selector
- ✅ Sales Order integration
- ✅ Signature status tracking
- ✅ Automated status checks
- ✅ Configuration interface
- ✅ Access control and security

---

## 🐛 Troubleshooting

### Issue: "No API key configured"
**Solution:** Go to Settings → General Settings → YouSign Integration and enter your API key.

### Issue: "Customer doesn't have an email"
**Solution:** Add an email address to the customer's contact record.

### Issue: "Firstname/Lastname required"
**Solution:** Ensure the customer has firstname and lastname fields filled in the partner record.

### Issue: "Template fields not replaced"
**Solution:** 
1. Check field mappings in YouSign → Field Mappings
2. Ensure Odoo field paths are correct
3. Verify data exists in the sale order

### Issue: "Activation failed"
**Solution:** Check Odoo logs for detailed error message. Common causes:
- Invalid template ID
- Missing required template fields
- API authentication error

---

## 📞 Support

For issues or questions:
1. Check this README
2. Review Odoo logs: `/path/to/odoo.log`
3. Contact Blackswantechnology support team

---

## 📄 License

LGPL-3

---

**Built with ❤️ by Blackswantechnology**

