odoo.define('catalogo_productos.snippet_catalogo', function (require) {
'use strict';

var publicWidget = require('web.public.widget');
var rpc = require('web.rpc');

var CatalogoProductosSnippet = publicWidget.Widget.extend({
    selector: '.s_catalogo_productos',

    start: function () {
        var self = this;
        return this._super.apply(this, arguments).then(function () {
            var $body = $(document.body);
            var isEditMode = $body.hasClass('editor_enable') || 
                           $body.hasClass('o_editable') ||
                           self.$el.closest('.o_we_customize_panel').length > 0 ||
                           window.location.search.indexOf('enable_editor') !== -1;
            
            if (!isEditMode) {
                // Inicializar estado de paginación
                self.currentPage = 1;
                self.currentSearch = '';
                self.currentOrder = 'id desc';
                self.currentLimit = 12;
                self.currentDestacados = false;
                self.currentCategoriaId = null;
                self.currentTagIds = [];
                
                // Cargar filtros disponibles
                self._loadFiltros().then(function() {
                    // Configurar eventos
                    self.$el.find('.o_catalogo_search').on('keypress', function(e) {
                        if (e.which === 13) {
                            self.currentSearch = $(this).val();
                            self.currentPage = 1;
                            self._loadProductos();
                        }
                    });
                    
                    self.$el.find('.o_catalogo_search').next().find('button').on('click', function() {
                        self.currentSearch = self.$el.find('.o_catalogo_search').val();
                        self.currentPage = 1;
                        self._loadProductos();
                    });
                    
                    self.$el.find('.o_catalogo_filter_select').on('change', function() {
                        self.currentDestacados = $(this).val() === 'destacados';
                        self.currentPage = 1;
                        self._loadProductos();
                    });
                    
                    self.$el.find('.o_catalogo_categoria_select').on('change', function() {
                        self.currentCategoriaId = $(this).val() || null;
                        self.currentPage = 1;
                        self._loadProductos();
                    });
                    
                    self.$el.find('.o_catalogo_tag_select').on('change', function() {
                        self.currentTagIds = $(this).val() || [];
                        self.currentPage = 1;
                        self._loadProductos();
                    });
                    
                    self.$el.find('.o_catalogo_order_select_frontend').on('change', function() {
                        self.currentOrder = $(this).val();
                        self.currentPage = 1;
                        self._loadProductos();
                    });
                    
                    setTimeout(function() {
                        self._loadProductos();
                    }, 100);
                });
            } else {
                var $container = self.$('.o_catalogo_productos_grid');
                if ($container.length) {
                    $container.html('<div class="col-12 text-center text-muted py-4"><p><i class="fa fa-shopping-cart fa-2x mb-2"></i><br/>Los productos se cargarán automáticamente al publicar la página</p></div>');
                }
            }
        });
    },

    _loadFiltros: function () {
        var self = this;
        return rpc.query({
            route: '/catalogo/filtros/json',
            params: {}
        }).then(function (response) {
            // Cargar categorías
            var $categoriaSelect = self.$el.find('.o_catalogo_categoria_select');
            $categoriaSelect.find('option:not(:first)').remove();
            
            if (response.categorias && response.categorias.length > 0) {
                response.categorias.forEach(function(cat) {
                    $categoriaSelect.append(
                        $('<option>', {
                            value: cat.id,
                            text: cat.name + ' (' + cat.product_count + ')'
                        })
                    );
                });
            }
            
            // Cargar tags
            var $tagSelect = self.$el.find('.o_catalogo_tag_select');
            $tagSelect.empty();
            
            if (response.tags && response.tags.length > 0) {
                response.tags.forEach(function(tag) {
                    $tagSelect.append(
                        $('<option>', {
                            value: tag.id,
                            text: tag.name + ' (' + tag.product_count + ')'
                        })
                    );
                });
            } else {
                $tagSelect.append($('<option>', {text: 'No hay tags disponibles'}));
            }
        }).catch(function () {
            console.error('Error al cargar filtros');
        });
    },

    _loadProductos: function () {
        var self = this;
        var $container = this.$('.o_catalogo_productos_grid');
        
        if (!$container.length) {
            return;
        }
        
        $container.html('<div class="col-12 text-center"><div class="spinner-border" role="status"><span class="sr-only">Cargando...</span></div></div>');
        
        var params = {
            limit: self.currentLimit,
            page: self.currentPage,
            order: self.currentOrder,
            search: self.currentSearch,
            destacados: self.currentDestacados
        };
        
        if (self.currentCategoriaId) {
            params.categoria_id = self.currentCategoriaId;
        }
        
        if (self.currentTagIds && self.currentTagIds.length > 0) {
            params.tag_ids = self.currentTagIds;
        }
        
        rpc.query({
            route: '/catalogo/productos/json',
            params: params
        }).then(function (response) {
            self._renderProductos(response.productos || [], $container);
            self._renderPagination(response.pagination || {});
        }).catch(function () {
            $container.html('<div class="col-12 text-center text-danger">Error al cargar los productos</div>');
        });
    },
    
    _renderPagination: function(pagination) {
        var self = this;
        var $pagination = this.$('.o_catalogo_pagination ul');
        
        if (!pagination || pagination.total_pages <= 1) {
            $pagination.html('');
            return;
        }
        
        var html = '';
        var currentPage = pagination.page || 1;
        var totalPages = pagination.total_pages || 1;
        
        // Botón anterior
        html += '<li class="page-item' + (pagination.has_prev ? '' : ' disabled') + '">';
        html += '<a class="page-link" href="#" data-page="' + (currentPage - 1) + '">Anterior</a>';
        html += '</li>';
        
        // Números de página
        var startPage = Math.max(1, currentPage - 2);
        var endPage = Math.min(totalPages, currentPage + 2);
        
        if (startPage > 1) {
            html += '<li class="page-item"><a class="page-link" href="#" data-page="1">1</a></li>';
            if (startPage > 2) {
                html += '<li class="page-item disabled"><span class="page-link">...</span></li>';
            }
        }
        
        for (var i = startPage; i <= endPage; i++) {
            html += '<li class="page-item' + (i === currentPage ? ' active' : '') + '">';
            html += '<a class="page-link" href="#" data-page="' + i + '">' + i + '</a>';
            html += '</li>';
        }
        
        if (endPage < totalPages) {
            if (endPage < totalPages - 1) {
                html += '<li class="page-item disabled"><span class="page-link">...</span></li>';
            }
            html += '<li class="page-item"><a class="page-link" href="#" data-page="' + totalPages + '">' + totalPages + '</a></li>';
        }
        
        // Botón siguiente
        html += '<li class="page-item' + (pagination.has_next ? '' : ' disabled') + '">';
        html += '<a class="page-link" href="#" data-page="' + (currentPage + 1) + '">Siguiente</a>';
        html += '</li>';
        
        $pagination.html(html);
        
        // Eventos de paginación
        $pagination.find('a[data-page]').on('click', function(e) {
            e.preventDefault();
            var page = parseInt($(this).attr('data-page'));
            if (page && page !== self.currentPage) {
                self.currentPage = page;
                self._loadProductos();
                $('html, body').animate({scrollTop: self.$el.offset().top - 100}, 500);
            }
        });
    },

    _renderProductos: function (productos, $container) {
        if (!productos || productos.length === 0) {
            $container.html('<div class="col-12 text-center py-5"><p class="text-muted">No se encontraron productos</p></div>');
            return;
        }

        var html = '';
        var self = this;
        productos.forEach(function (producto) {
            var imageUrl = producto.image_url || '/web/static/img/placeholder.png';
            var productUrl = producto.url || '/catalogo/producto/' + producto.id;
            
            html += '<div class="col-xl-3 col-lg-4 col-md-6 col-sm-6 col-12 mb-4">' +
                '<a href="' + _.escape(productUrl) + '" class="o_catalogo_card_link">' +
                '<div class="o_catalogo_web_card">' +
                '<div class="o_catalogo_image_wrapper">' +
                '<img src="' + _.escape(imageUrl) + '" alt="' + 
                _.escape(producto.name || '') + '" class="o_catalogo_image" loading="lazy"/>' +
                '<div class="o_catalogo_overlay"></div>' +
                '<div class="o_catalogo_decoration"></div>' +
                '</div>' +
                '<div class="o_catalogo_content">' +
                '<h3 class="o_catalogo_title">' + _.escape(producto.name || '') + '</h3>' +
                '</div>' +
                '</div></a></div>';
        });
        
        $container.html(html);
    },
});

publicWidget.registry.catalogoProductos = CatalogoProductosSnippet;


return CatalogoProductosSnippet;

});
