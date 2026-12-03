from django.conf import settings
from django.db import models


class FiguraFumo(models.Model):
    franquicia = models.CharField(
        max_length=20,
        choices=[
            ('Touhou', 'Touhou Project'),
            ('Uma Musume', 'Uma Musume'),
        ],
        default='Touhou',
    )
    nombre = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    personaje = models.CharField(max_length=100)
    fabricante = models.CharField(max_length=100, default='Gift')
    escala = models.CharField(max_length=30, blank=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stock = models.PositiveIntegerField(default=0)
    descripcion = models.TextField(blank=True)
    imagen = models.ImageField(upload_to='figuras/', blank=True, null=True)
    activo = models.BooleanField(default=True)
    destacado = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify

            base_slug = slugify(self.nombre)
            slug = base_slug
            contador = 2
            while FiguraFumo.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{contador}'
                contador += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def en_stock(self):
        return self.activo and self.stock > 0

    @property
    def precio_formateado(self):
        return f"${self.precio:,.0f}"

    def __str__(self):
        return f"{self.nombre} ({self.personaje})"


class Pedido(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='pedidos',
        verbose_name='usuario',
    )
    fecha = models.DateTimeField(auto_now_add=True, verbose_name='fecha')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='subtotal neto')
    iva = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='IVA')
    total = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='total')

    class Meta:
        ordering = ('-fecha',)
        verbose_name = 'pedido'
        verbose_name_plural = 'pedidos'

    @property
    def codigo(self):
        return f'FUMO-{self.pk:06d}'

    def __str__(self):
        return self.codigo


class PedidoItem(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='items', verbose_name='pedido')
    figura = models.ForeignKey(
        FiguraFumo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items_vendidos',
        verbose_name='figura',
    )
    nombre = models.CharField(max_length=100, verbose_name='nombre')
    fabricante = models.CharField(max_length=100, verbose_name='fabricante')
    precio = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='precio unitario')
    cantidad = models.PositiveIntegerField(verbose_name='cantidad')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='subtotal')

    class Meta:
        verbose_name = 'ítem de pedido'
        verbose_name_plural = 'ítems de pedido'

    def __str__(self):
        return f'{self.nombre} x {self.cantidad}'
