from odoo import http
from odoo.http import request
import math

class CatalogoWeb(http.Controller):
    @http.route('/catalogo/filtros/json', type='json', auth='public', website=False)
    def get_filtros_json(self, **kwargs):
        """Endpoint JSON para obtener categorías y tags disponibles para filtros"""
        try:
            product_env = request.env['product.template'].sudo()
            
            # Obtener todas las categorías públicas
            public_categories = request.env['product.public.category'].sudo().search([
            ], order='sequence, name asc')
            
            categorias = []
            for cat in public_categories:
                # Contar productos que tienen esta categoría
                product_count = product_env.search_count([
                    ('public_categ_ids', 'in', [cat.id])
                ])
                if product_count > 0:
                    categorias.append({
                        'id': cat.id,
                        'name': cat.name,
                        'product_count': product_count
                    })
            
            # Obtener todos los tags
            tags = request.env['product.tag'].sudo().search([
            ], order='name asc')
            
            tags_list = []
            for tag in tags:
                # Contar productos que tienen este tag
                product_count = product_env.search_count([
                    ('product_tag_ids', 'in', [tag.id])
                ])
                if product_count > 0:
                    tags_list.append({
                        'id': tag.id,
                        'name': tag.name,
                        'product_count': product_count
                    })
            
            return {
                'categorias': categorias,
                'tags': tags_list
            }
        except Exception as e:
            return {'categorias': [], 'tags': []}
    
    @http.route('/catalogo/productos/json', type='json', auth='public', website=False)
    def get_productos_json(self, limit=12, page=1, order='id desc', search='', destacados=False, categoria_id=None, tag_ids=None, **kwargs):
        """Endpoint JSON para obtener productos del inventario con paginación y filtros"""
        try:
            env = request.env['product.template'].sudo()
            
            # Validar y preparar parámetros
            limit = min(int(limit) if limit else 12, 50)
            page = max(int(page) if page else 1, 1)
            offset = (page - 1) * limit
            
            # Manejar parámetro destacados (puede venir como string 'true'/'false' o boolean)
            destacados_param = kwargs.get('destacados', destacados)
            if isinstance(destacados_param, str):
                destacados = destacados_param.lower() in ('true', '1', 'yes')
            else:
                destacados = bool(destacados_param)
            
            # Validar orden
            allowed_orders = ['id desc', 'id asc', 'name asc', 'name desc', 
                            'create_date desc', 'create_date asc', 'write_date desc', 'write_date asc']
            if order not in allowed_orders:
                order = 'id desc'
            
            # Construir dominio de búsqueda
            domain = []
            if search:
                domain.append(('name', 'ilike', search))
            
            # Filtro de destacados - productos con imagen (considerados destacados)
            if destacados:
                domain.append(('image_1920', '!=', False))
            
            # Filtro por categoría pública
            if categoria_id:
                try:
                    categoria_id = int(categoria_id)
                    domain.append(('public_categ_ids', 'in', [categoria_id]))
                except (ValueError, TypeError):
                    pass
            
            # Filtro por tags
            if tag_ids:
                try:
                    # tag_ids puede venir como lista o string separado por comas
                    if isinstance(tag_ids, str):
                        tag_list = [int(t.strip()) for t in tag_ids.split(',') if t.strip().isdigit()]
                    elif isinstance(tag_ids, list):
                        tag_list = [int(t) for t in tag_ids if t]
                    else:
                        tag_list = [int(tag_ids)]
                    
                    if tag_list:
                        domain.append(('product_tag_ids', 'in', tag_list))
                except (ValueError, TypeError):
                    pass
            
            # Contar total de productos
            total_count = env.search_count(domain)
            total_pages = math.ceil(total_count / limit) if limit > 0 else 0
            
            # Buscar productos con paginación
            productos_data = env.search_read(
                domain, 
                ['id', 'name', 'description'],
                limit=limit,
                offset=offset,
                order=order
            )
            
            result = []
            for producto in productos_data:
                product_id = producto.get('id', 0)
                try:
                    product_record = env.browse(product_id)
                    image_url = '/web/image/product.template/%s/image_1920' % product_id if product_record.image_1920 else '/web/static/img/placeholder.png'
                except:
                    image_url = '/web/static/img/placeholder.png'
                
                # Limpiar HTML de la descripción
                description = producto.get('description') or ''
                if description:
                    import re
                    description = re.sub(r'<[^>]+>', '', description)
                    description = ' '.join(description.split())
                
                result.append({
                    'id': product_id,
                    'name': producto.get('name', 'Sin nombre'),
                    'description': description[:150] + '...' if len(description) > 150 else description,
                    'image_url': image_url,
                    'url': '/catalogo/producto/%s' % product_id,
                })
            
            return {
                'productos': result,
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total': total_count,
                    'total_pages': total_pages,
                    'has_prev': page > 1,
                    'has_next': page < total_pages,
                }
            }
        except Exception:
            return {'productos': [], 'pagination': {'page': 1, 'limit': 12, 'total': 0, 'total_pages': 0, 'has_prev': False, 'has_next': False}}
    
    @http.route(['/catalogo/producto/<int:product_id>'], type='http', auth='public', website=True)
    def producto_detalle(self, product_id, **kwargs):
        """Página de detalle del producto"""
        try:
            producto = request.env['product.template'].sudo().browse(product_id)
            if not producto.exists():
                return request.not_found()
            
            # Limpiar descripción HTML pero mantener formato básico
            description = producto.description or ''
            description_sale = producto.description_sale or ''
            
            # Obtener todas las imágenes del producto sin duplicados
            imagenes = []
            urls_seen = set()  # Para evitar duplicados por URL
            attachment_ids_seen = set()  # Para evitar duplicados por ID de attachment
            
            # Imagen principal del template (alta resolución)
            if producto.image_1920:
                main_image_url = '/web/image/product.template/%s/image_1920' % product_id
                imagenes.append({
                    'id': producto.id,
                    'url': main_image_url,
                    'is_main': True
                })
                urls_seen.add(main_image_url)
            
            # Buscar medios adicionales (ir.attachment) relacionados con el producto
            # En Odoo, los medios adicionales se almacenan como attachments
            # Filtrar solo imágenes reales (jpg, png, gif, webp, etc.)
            valid_image_mimetypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp', 'image/bmp', 'image/svg+xml']
            attachments = request.env['ir.attachment'].sudo().search([
                ('res_model', '=', 'product.template'),
                ('res_id', '=', product_id),
                ('mimetype', 'in', valid_image_mimetypes),
                ('datas', '!=', False)
            ], order='id asc')
            
            for attachment in attachments:
                if attachment.datas and attachment.id not in attachment_ids_seen:
                    # Usar la URL del attachment directamente para máxima calidad
                    attachment_url = '/web/content/%s?download=false' % attachment.id
                    # Evitar duplicados usando el set de URLs vistas y IDs de attachments
                    if attachment_url not in urls_seen:
                        imagenes.append({
                            'id': attachment.id,
                            'url': attachment_url,
                            'is_main': False
                        })
                        urls_seen.add(attachment_url)
                        attachment_ids_seen.add(attachment.id)
            
            # También buscar en las variantes del producto (product.product)
            product_variants = request.env['product.product'].sudo().search([
                ('product_tmpl_id', '=', product_id)
            ])
            
            # Preparar información de variantes y atributos
            variantes_info = []
            atributos_info = []
            
            # Obtener líneas de atributos del template
            if producto.attribute_line_ids:
                for attr_line in producto.attribute_line_ids:
                    valores = []
                    valores_names = []
                    for value in attr_line.value_ids:
                        valores.append({
                            'id': value.id,
                            'name': value.name,
                        })
                        valores_names.append(value.name)
                    # Solo agregar si tiene valores
                    if valores_names:
                        atributos_info.append({
                            'id': attr_line.attribute_id.id,
                            'name': attr_line.attribute_id.name,
                            'valores': valores,
                            'valores_str': ', '.join(valores_names)  # String con valores separados por comas
                        })
            
            # Procesar variantes
            for variant in product_variants:
                # Obtener nombre de la variante sin el código de referencia
                variant_name = variant.name or producto.name
                # Si el display_name incluye el código entre corchetes, quitarlo
                if variant.display_name and '[' in variant.display_name:
                    # Extraer solo el nombre sin el código
                    variant_name = variant.display_name.split(']', 1)[-1].strip() if ']' in variant.display_name else variant.display_name
                else:
                    variant_name = variant.display_name or variant.name or producto.name
                
                # Información de la variante
                variant_data = {
                    'id': variant.id,
                    'name': variant_name,
                    'default_code': variant.default_code or '',
                    'barcode': variant.barcode or '',
                }
                
                # Obtener valores de atributos de la variante
                variant_attributes = []
                variant_attributes_str = []
                if variant.product_template_attribute_value_ids:
                    for attr_value in variant.product_template_attribute_value_ids:
                        attr_str = '%s: %s' % (attr_value.attribute_id.name, attr_value.product_attribute_value_id.name)
                        variant_attributes_str.append(attr_str)
                        variant_attributes.append({
                            'attribute_id': attr_value.attribute_id.id,
                            'attribute_name': attr_value.attribute_id.name,
                            'value_id': attr_value.product_attribute_value_id.id,
                            'value_name': attr_value.product_attribute_value_id.name,
                        })
                variant_data['atributos'] = variant_attributes
                variant_data['atributos_str'] = ' | '.join(variant_attributes_str)  # String con atributos separados por |
                variantes_info.append(variant_data)
                
                # Si la variante tiene imagen propia y es diferente a la del template
                if variant.image_1920:
                    variant_image_url = '/web/image/product.product/%s/image_1920' % variant.id
                    # Evitar duplicados - verificar que no sea la misma imagen que el template
                    if variant_image_url not in urls_seen:
                        # Verificar que la imagen de la variante sea diferente a la del template
                        # comparando los datos binarios si es posible
                        try:
                            variant_image_data = variant.image_1920
                            template_image_data = producto.image_1920
                            # Solo agregar si son diferentes o si el template no tiene imagen
                            if not template_image_data or variant_image_data != template_image_data:
                                imagenes.append({
                                    'id': variant.id,
                                    'url': variant_image_url,
                                    'is_main': False,
                                    'variant_id': variant.id
                                })
                                urls_seen.add(variant_image_url)
                        except:
                            # Si hay error al comparar, agregar de todas formas
                            imagenes.append({
                                'id': variant.id,
                                'url': variant_image_url,
                                'is_main': False,
                                'variant_id': variant.id
                            })
                            urls_seen.add(variant_image_url)
                
                # Buscar attachments relacionados con la variante (solo imágenes reales)
                variant_attachments = request.env['ir.attachment'].sudo().search([
                    ('res_model', '=', 'product.product'),
                    ('res_id', '=', variant.id),
                    ('mimetype', 'in', valid_image_mimetypes),
                    ('datas', '!=', False)
                ], order='id asc')
                
                for attachment in variant_attachments:
                    if attachment.datas and attachment.id not in attachment_ids_seen:
                        attachment_url = '/web/content/%s?download=false' % attachment.id
                        if attachment_url not in urls_seen:
                            imagenes.append({
                                'id': attachment.id,
                                'url': attachment_url,
                                'is_main': False,
                                'variant_id': variant.id
                            })
                            urls_seen.add(attachment_url)
                            attachment_ids_seen.add(attachment.id)
            
            # Si no hay imágenes, usar placeholder
            if not imagenes:
                imagenes.append({
                    'id': producto.id,
                    'url': '/web/static/img/placeholder.png',
                    'is_main': True
                })
            
            values = {
                'producto': producto,
                'description': description,
                'description_sale': description_sale,
                'imagenes': imagenes,
                'variantes': variantes_info,
                'atributos': atributos_info,
            }
            return request.render('catalogo_productos.producto_detalle_template', values)
        except Exception:
            return request.not_found()