{
    "name": 'KG Expense',
    "version": '15.0.1.0.0',
    "installable": True,
    'author': "Klystron Global",
    'depends': [
        'base','mail',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/expense_data.xml',
        'views/kg_expense_category.xml',
        'views/kg_expense_views.xml',
    ],
}
