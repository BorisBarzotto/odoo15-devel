{
    'name': 'Catálogo Visual de Productos',
    'version': '15.0.1.0.0',
    'category': 'Inventory',
    'summary': 'Bloque de catálogo de productos del inventario para el sitio web',
    'depends': ['base', 'web', 'website', 'product'],
    'data': [
        'views/snippets.xml',
        'views/producto_detalle.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'catalogo_productos/static/src/css/estilo.css',
            'catalogo_productos/static/src/js/snippet_catalogo.js',
        ],
        'web.assets_editor': [
            'catalogo_productos/static/src/js/snippet_catalogo.js',
        ],
    },
    'application': False,
}