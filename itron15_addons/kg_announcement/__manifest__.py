{
    'name': 'KG Announcement',
    "version": '15.0.1.0.0',
    "installable": True,
    'author': "Klystron Global",
    'depends': [
        'base','mail',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/kg_announcement_event_type_views.xml',
        'views/kg_announcement_views.xml',
    ],
}
