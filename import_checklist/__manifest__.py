{
    'name': 'Import Process Checklist',
    'version': '1.0',
    'depends': ['base', 'purchase'],  # Link to Purchases for integration
    'data': [
        'security/import_checklist_security.xml',
        'security/ir.model.access.csv',
        #'views/import_views.xml',
        'views/imports_views.xml',
        #'data/demo.xml',
        'data/import_cheklist_sequance.xml',
        'data/import_checklist_data.xml',
        #'report/report_import_process_checklist.xml',
        'report/report_import_process_cheklists.xml',
    ],

    'installable': True,
    'application': True,
}