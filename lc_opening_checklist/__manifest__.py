{
    'name': 'LC Opening Document Checklist',
    'version': '1.0',
    'category': 'Accounting/Finance',
    'summary': 'Checklist for LC Opening Documents',
    'depends': ['base', 'purchase', 'import_checklist','custom_purchase_order'],  # Depends on base for partners, purchase for suppliers
    'data': [
        'security/lc_cheklist_security.xml',
        'security/ir.model.access.csv',
        'views/lc_opening_checklist_views.xml',
        'data/lc_cheklist_opening_sequence.xml',
        'data/lc_opening_checklist_data.xml',
        'report/lc_opening_checklist_report.xml',
    ],
    'installable': True,
    'application': True,
}
