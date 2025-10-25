{
    'name': 'Genexpert Arrival Notes',
    'version': '1.0',
    'summary': 'Manage arrival notes for Genexpert items',
    'description': 'Custom module to track inventory arrivals based on Excel data.',
    'category': 'Inventory',
    'author': 'Your Name',
    'depends': ['base', 'stock','uom'],  # Depend on base and stock modules
    'data': [
        'security/ir.model.access.csv',
        'views/gene_expert_stock_views.xml',
        'views/gene_expert_delivery_views.xml',
        'views/gene_product_views.xml',
        'views/gene_expert_views.xml',
        'views/gene_expert_defective.xml',
        'data/sequence.xml',
        'report/gene_expert_delivery_report.xml',
        'report/gene_expert_defective_report.xml',
        'report/gene_expert_arrival_report.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}