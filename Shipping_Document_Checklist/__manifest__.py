{
    'name': 'Shipping Document Checklist',
    'version': '1.0',
    'summary': 'Custom checklist for Shiping Document',
    'depends': ['base', 'import_checklist','custom_purchase_order'],  # Minimal dependency
    'data': [
        'security/shipping_document_security.xml',
        'security/ir.model.access.csv',
        'views/shipping_document_views.xml',
        'data/shipping_document_sequence.xml',
        'data/shipping_document_data.xml',
        'report/shipping_document_checklist_report.xml',
        # 'report/proforma_checklist_report.xml',
       # 'report/proforma_checklist_template.xml',

    ],
    'installable': True,
    'application': True,
}