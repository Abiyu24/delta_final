{
    'name': 'Proforma Invoice Reviewing Checklist',
    'version': '1.0',
    'summary': 'Custom checklist for reviewing proforma invoices',
    'depends': ['base','import_checklist','custom_purchase_order'],  # Minimal dependency
    'data': [
        'security/proforma_checklist_security.xml',
        'security/ir.model.access.csv',
        'views/proforma_checklist_views.xml',
        'data/proforma_checklist_sequence.xml',
        'data/proforma_checklist_data.xml',
    
        #'report/proforma_checklist_report.xml',
        'report/proforma_checklist_template.xml',
        
    ],
    'installable': True,
    'application': True,
}