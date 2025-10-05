/** @odoo-module **/

odoo.define('yousign_integration.field_popup', function (require) {
    'use strict';

    var basicFields = require('web.basic_fields');
    var registry = require('web.field_registry');
    var rpc = require('web.rpc');
    var Dialog = require('web.Dialog');

    var FieldSelectorWidget = basicFields.FieldChar.extend({
        events: _.extend({}, basicFields.FieldChar.prototype.events, {
            'click': '_onFieldClick',
        }),

        _onFieldClick: function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            this._openFieldSelector();
        },

        _openFieldSelector: function () {
            var self = this;
            
            // Create modal HTML
            var $modal = $(
                '<div class="modal yousign-field-selector-modal" tabindex="-1">' +
                    '<div class="modal-dialog modal-lg">' +
                        '<div class="modal-content">' +
                            '<div class="modal-header">' +
                                '<h5 class="modal-title">Select Odoo Field</h5>' +
                                '<button type="button" class="close" data-dismiss="modal">&times;</button>' +
                            '</div>' +
                            '<div class="modal-body">' +
                                '<div class="field-breadcrumbs"></div>' +
                                '<div class="field-list-container">' +
                                    '<div class="loading-spinner">Loading fields...</div>' +
                                '</div>' +
                            '</div>' +
                        '</div>' +
                    '</div>' +
                '</div>'
            );

            $('body').append($modal);
            $modal.modal('show');

            // Load initial fields
            this._loadFields($modal, []);

            // Handle modal close
            $modal.on('hidden.bs.modal', function () {
                $modal.remove();
            });

            // Close button handler
            $modal.find('.close').on('click', function () {
                $modal.modal('hide');
            });
        },

        _loadFields: function ($modal, breadcrumbs) {
            var self = this;
            var $container = $modal.find('.field-list-container');
            
            $container.html('<div class="loading-spinner"><i class="fa fa-spinner fa-spin"></i> Loading fields...</div>');

            if (breadcrumbs.length === 0) {
                // Load initial fields
                rpc.query({
                    model: 'yousign.field.mapping',
                    method: '_get_available_odoo_fields',
                    args: []
                }).then(function (fields) {
                    self._renderFields($modal, fields, breadcrumbs);
                }).catch(function (error) {
                    $container.html('<div class="alert alert-danger">Error: ' + error.message + '</div>');
                });
            } else {
                // Load related fields
                var fieldPath = breadcrumbs[breadcrumbs.length - 1].value;
                rpc.query({
                    model: 'yousign.field.mapping',
                    method: 'get_related_fields',
                    args: [fieldPath]
                }).then(function (result) {
                    if (result && !result.error) {
                        var fields = result.fields.map(function (f) {
                            return [f.field_name, f.field_label, f.is_relational];
                        });
                        self._renderFields($modal, fields, breadcrumbs);
                    } else {
                        $container.html('<div class="alert alert-danger">Error: ' + (result?.error || 'Unknown error') + '</div>');
                    }
                }).catch(function (error) {
                    $container.html('<div class="alert alert-danger">Error: ' + error.message + '</div>');
                });
            }
        },

        _renderFields: function ($modal, fields, breadcrumbs) {
            var self = this;
            
            // Render breadcrumbs
            this._renderBreadcrumbs($modal, breadcrumbs);

            // Render field list
            var html = '<div class="yousign-field-list">';
            fields.forEach(function (field) {
                var fieldName = field[0];
                var fieldLabel = field[1];
                var isRelational = field[1].endsWith('→') || (field[2] === true);
                
                html += '<div class="yousign-field-item' + (isRelational ? ' relational' : '') + '" data-field="' + fieldName + '">';
                html += '<span class="field-name">' + fieldLabel + '</span>';
                if (isRelational) {
                    html += '<i class="fa fa-chevron-right"></i>';
                }
                html += '</div>';
            });
            html += '</div>';

            $modal.find('.field-list-container').html(html);

            // Add click handlers
            $modal.find('.yousign-field-item').on('click', function () {
                var fieldName = $(this).data('field');
                var fieldLabel = $(this).find('.field-name').text();
                var isRelational = $(this).hasClass('relational');

                if (isRelational) {
                    // Navigate to related fields
                    var newBreadcrumbs = breadcrumbs.slice();
                    newBreadcrumbs.push({
                        value: fieldName,
                        label: fieldLabel.replace(' →', '')
                    });
                    self._loadFields($modal, newBreadcrumbs);
                } else {
                    // Select this field
                    var fullPath = breadcrumbs.map(function (b) { return b.value; }).concat([fieldName]).join('.');
                    self._setValue(fullPath);
                    $modal.modal('hide');
                }
            });
        },

        _renderBreadcrumbs: function ($modal, breadcrumbs) {
            var self = this;
            var $breadcrumbContainer = $modal.find('.field-breadcrumbs');

            if (breadcrumbs.length === 0) {
                $breadcrumbContainer.html('<div class="breadcrumb-item active">Root</div>');
                return;
            }

            var html = '<div class="breadcrumb-item" data-index="-1">Root</div>';
            breadcrumbs.forEach(function (crumb, index) {
                html += '<i class="fa fa-chevron-right breadcrumb-separator"></i>';
                html += '<div class="breadcrumb-item" data-index="' + index + '">' + crumb.label + '</div>';
            });

            $breadcrumbContainer.html(html);

            // Add click handlers to breadcrumbs
            $breadcrumbContainer.find('.breadcrumb-item').on('click', function () {
                var index = parseInt($(this).data('index'));
                if (index === -1) {
                    // Go back to root
                    self._loadFields($modal, []);
                } else {
                    // Go back to specific level
                    var newBreadcrumbs = breadcrumbs.slice(0, index + 1);
                    self._loadFields($modal, newBreadcrumbs);
                }
            });
        },
    });

    registry.add('yousign_field_selector', FieldSelectorWidget);

    return FieldSelectorWidget;
});
