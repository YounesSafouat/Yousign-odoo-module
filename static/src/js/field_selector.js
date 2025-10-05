/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class FieldSelector extends Component {
    setup() {
        this.orm = useService("orm");
        this.dialog = useService("dialog");
        this.state = useState({
            currentPath: this.props.value || '',
            breadcrumbs: [],
            availableFields: [],
            loading: false,
            error: null
        });
    }

    async openFieldSelector() {
        await this.loadInitialFields();
        
        // Create a simple modal dialog
        const modal = document.createElement('div');
        modal.className = 'modal fade show';
        modal.style.display = 'block';
        modal.innerHTML = `
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Select Odoo Field</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div id="field-selector-content">
                            <div class="loading">Loading fields...</div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        
        // Load and display fields
        await this.displayFields(modal);
        
        // Handle close
        modal.querySelector('.btn-close').onclick = () => {
            document.body.removeChild(modal);
        };
        
        modal.querySelector('.btn-secondary').onclick = () => {
            document.body.removeChild(modal);
        };
        
        // Close on backdrop click
        modal.onclick = (e) => {
            if (e.target === modal) {
                document.body.removeChild(modal);
            }
        };
    }

    async loadInitialFields() {
        this.state.loading = true;
        this.state.error = null;
        
        try {
            const fields = await this.orm.call('yousign.field.mapping', '_get_available_odoo_fields', []);
            this.state.availableFields = fields.map(field => ({
                value: field[0],
                label: field[1],
                isRelational: field[1].endsWith('→')
            }));
        } catch (error) {
            this.state.error = error.message;
        } finally {
            this.state.loading = false;
        }
    }

    async displayFields(modal) {
        const content = modal.querySelector('#field-selector-content');
        
        if (this.state.loading) {
            content.innerHTML = '<div class="loading">Loading fields...</div>';
            return;
        }
        
        if (this.state.error) {
            content.innerHTML = `<div class="error">Error: ${this.state.error}</div>`;
            return;
        }
        
        // Display breadcrumbs
        let breadcrumbHtml = '';
        if (this.state.breadcrumbs.length > 0) {
            breadcrumbHtml = '<div class="breadcrumbs">';
            this.state.breadcrumbs.forEach((crumb, index) => {
                breadcrumbHtml += `<span class="breadcrumb" data-index="${index}">${crumb.label}</span>`;
                if (index < this.state.breadcrumbs.length - 1) {
                    breadcrumbHtml += '<span class="separator">></span>';
                }
            });
            breadcrumbHtml += '</div>';
        }
        
        // Display fields
        let fieldsHtml = '<div class="field-list">';
        this.state.availableFields.forEach(field => {
            const relationalClass = field.isRelational ? 'relational' : '';
            const arrow = field.isRelational ? '<span class="arrow">→</span>' : '';
            fieldsHtml += `
                <div class="field-item ${relationalClass}" data-field="${field.value}">
                    <span class="field-label">${field.label}</span>
                    ${arrow}
                </div>
            `;
        });
        fieldsHtml += '</div>';
        
        content.innerHTML = breadcrumbHtml + fieldsHtml;
        
        // Add event listeners
        content.querySelectorAll('.field-item').forEach(item => {
            item.onclick = () => {
                const fieldValue = item.dataset.field;
                const field = this.state.availableFields.find(f => f.value === fieldValue);
                
                if (field.isRelational) {
                    this.loadRelatedFields(field.value, modal);
                } else {
                    this.state.currentPath = field.value;
                    this.props.onFieldChange(field.value);
                    document.body.removeChild(modal);
                }
            };
        });
        
        // Add breadcrumb listeners
        content.querySelectorAll('.breadcrumb').forEach(breadcrumb => {
            breadcrumb.onclick = () => {
                const index = parseInt(breadcrumb.dataset.index);
                this.onBreadcrumbClick(index, modal);
            };
        });
    }

    async loadRelatedFields(fieldPath, modal) {
        this.state.loading = true;
        this.state.error = null;
        
        try {
            const result = await this.orm.call('yousign.field.mapping', 'get_related_fields', [fieldPath]);
            
            if (result && !result.error) {
                this.state.availableFields = result.fields.map(field => ({
                    value: field.field_name,
                    label: field.field_label,
                    isRelational: field.is_relational
                }));
                
                // Update breadcrumbs
                const currentField = this.state.availableFields.find(f => f.value === fieldPath.split('.').pop());
                if (currentField) {
                    this.state.breadcrumbs = [...this.state.breadcrumbs, currentField];
                }
            } else {
                this.state.error = result?.error || 'Failed to load related fields';
            }
        } catch (error) {
            this.state.error = error.message;
        } finally {
            this.state.loading = false;
            await this.displayFields(modal);
        }
    }

    onBreadcrumbClick(index, modal) {
        this.state.breadcrumbs = this.state.breadcrumbs.slice(0, index + 1);
        
        if (index === 0) {
            this.loadInitialFields();
        } else {
            const fieldPath = this.state.breadcrumbs.slice(0, index).map(f => f.value).join('.');
            this.loadRelatedFields(fieldPath, modal);
        }
    }
}

FieldSelector.template = "yousign_integration.FieldSelector";

registry.category("fields").add("field_selector", FieldSelector);
