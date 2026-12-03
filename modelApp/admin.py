from django.contrib import admin

from .models import FiguraFumo, Pedido, PedidoItem

admin.site.site_header = 'Administración FUMOFUMO Chile'
admin.site.site_title = 'Administración FUMOFUMO'
admin.site.index_title = 'Gestión de figuras, pedidos y usuarios'


@admin.register(FiguraFumo)
class FiguraFumoAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'personaje', 'franquicia', 'precio', 'stock', 'activo', 'destacado')
    list_filter = ('franquicia', 'activo', 'destacado')
    search_fields = ('nombre', 'personaje', 'fabricante')
    prepopulated_fields = {'slug': ('nombre',)}
    ordering = ('nombre',)


class PedidoItemInline(admin.TabularInline):
    model = PedidoItem
    extra = 0
    can_delete = False
    readonly_fields = ('figura', 'nombre', 'fabricante', 'precio', 'cantidad', 'subtotal')


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'usuario', 'fecha', 'subtotal', 'iva', 'total')
    list_filter = ('fecha',)
    search_fields = ('usuario__username', 'usuario__email')
    readonly_fields = ('usuario', 'fecha', 'subtotal', 'iva', 'total')
    inlines = (PedidoItemInline,)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
