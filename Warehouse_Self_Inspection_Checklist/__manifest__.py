{
    'name': 'Warehouse Self Inspaction Checklist',
    'version': '1.0',
    'summary': 'Custom checklist for  Wearehouse self Inspaction',
    'depends': ['base', 'import_checklist', 'custom_purchase_order'],  # Minimal dependency
    'data': [
        'security/wearehouse_self_inspaction_checklist_security.xml',
        'security/ir.model.access.csv',
        'views/wearehouse_self_inspaction_checklist_views.xml',
        'data/Wearehouse_self_inspaction_checklist_sequence.xml',
        'data/wearehouse_inspaction_checklist_data.xml',
        'report/wearehouse_self_inspaction_checklist_report.xml',
        # 'report/proforma_checklist_report.xml',

        # 'report/proforma_checklist_report.xml',
        # 'report/proforma_checklist_template.xml',

    ],
    'installable': True,
    'application': True,
}
