from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .models import FiguraFumo, Pedido, PedidoItem


class TiendaFlujoTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(username='coleccionista', password='PruebaSegura-2026!')
        self.grupo, _ = Group.objects.get_or_create(name='Coleccionistas')
        self.usuario.groups.add(self.grupo)
        self.figura = FiguraFumo.objects.create(
            franquicia='Touhou',
            nombre='Fumo de prueba',
            personaje='Personaje de prueba',
            fabricante='Gift',
            precio=Decimal('10000'),
            stock=5,
            activo=True,
        )

    def test_usuario_coleccionista_no_tiene_privilegios(self):
        self.usuario.refresh_from_db()
        self.assertFalse(self.usuario.is_staff)
        self.assertFalse(self.usuario.is_superuser)
        self.assertIn(self.grupo, self.usuario.groups.all())
        self.assertEqual(self.grupo.permissions.count(), 0)

    def test_agregar_al_carrito_muestra_productos_y_totales(self):
        respuesta = self.client.post(reverse('pedidos:agregar', args=[self.figura.pk]))
        self.assertEqual(respuesta.status_code, 302)
        pagina = self.client.get(reverse('pedidos:ver'))
        self.assertEqual(pagina.status_code, 200)
        self.assertEqual(pagina.context['carrito_total_items'], 1)
        self.assertEqual(pagina.context['subtotal'], Decimal('10000'))
        self.assertEqual(pagina.context['iva'], Decimal('1900'))
        self.assertEqual(pagina.context['total'], Decimal('11900'))
        self.assertEqual(pagina.context['items_carrito'][0]['cantidad'], 1)

    def test_checkout_registra_pedido_y_descuenta_stock(self):
        self.client.post(reverse('pedidos:agregar', args=[self.figura.pk]))
        self.client.force_login(self.usuario)
        confirmar = self.client.get(reverse('pedidos:checkout'))
        self.assertEqual(confirmar.status_code, 200)
        respuesta = self.client.post(reverse('pedidos:checkout'))
        self.assertRedirects(respuesta, reverse('pedidos:exito'))
        self.assertEqual(Pedido.objects.count(), 1)
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.usuario, self.usuario)
        self.assertEqual(pedido.subtotal, Decimal('10000'))
        self.assertEqual(pedido.iva, Decimal('1900'))
        self.assertEqual(pedido.total, Decimal('11900'))
        self.assertEqual(PedidoItem.objects.filter(pedido=pedido).count(), 1)
        self.figura.refresh_from_db()
        self.assertEqual(self.figura.stock, 4)
        exito = self.client.get(reverse('pedidos:exito'))
        self.assertEqual(exito.status_code, 200)
        self.assertContains(exito, pedido.codigo)

    def test_checkout_rechaza_stock_insuficiente_sin_crear_pedido(self):
        self.client.post(reverse('pedidos:agregar', args=[self.figura.pk]))
        self.client.force_login(self.usuario)
        self.figura.stock = 0
        self.figura.save(update_fields=['stock'])
        respuesta = self.client.post(reverse('pedidos:checkout'))
        self.assertRedirects(respuesta, reverse('pedidos:ver'))
        self.assertEqual(Pedido.objects.count(), 0)

    def test_api_lectura_publica_y_escritura_restringida(self):
        api = APIClient()
        listado = api.get('/api/figuras/')
        self.assertEqual(listado.status_code, 200)
        datos = {
            'franquicia': 'Touhou',
            'nombre': 'Fumo no autorizado',
            'personaje': 'Personaje',
            'precio': '1000',
            'stock': 1,
        }
        denegado = api.post('/api/figuras/', datos, format='json')
        self.assertIn(denegado.status_code, (401, 403))
        api.force_authenticate(user=self.usuario)
        usuario_sin_permisos = api.post('/api/figuras/', datos, format='json')
        self.assertEqual(usuario_sin_permisos.status_code, 403)

    def test_api_superusuario_puede_crear_con_jwt(self):
        admin = User.objects.create_superuser(
            username='administrador',
            email='admin@example.test',
            password='PruebaSegura-2026!',
        )
        api = APIClient()
        token = api.post('/api/token/', {
            'username': admin.username,
            'password': 'PruebaSegura-2026!',
        }, format='json')
        self.assertEqual(token.status_code, 200)
        refresh = api.post('/api/token/refresh/', {'refresh': token.data['refresh']}, format='json')
        self.assertEqual(refresh.status_code, 200)
        self.assertIn('access', refresh.data)
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {token.data['access']}")
        respuesta = api.post('/api/figuras/', {
            'franquicia': 'Uma Musume',
            'nombre': 'Fumo por API',
            'personaje': 'Uma',
            'precio': '25000',
            'stock': 2,
        }, format='json')
        self.assertEqual(respuesta.status_code, 201)
        self.assertTrue(FiguraFumo.objects.filter(nombre='Fumo por API').exists())
        figura_id = respuesta.data['id']
        detalle = api.get(f'/api/figuras/{figura_id}/')
        self.assertEqual(detalle.status_code, 200)
        actualizada = api.patch(f'/api/figuras/{figura_id}/', {'stock': 3}, format='json')
        self.assertEqual(actualizada.status_code, 200)
        self.assertEqual(actualizada.data['stock'], 3)
        eliminada = api.delete(f'/api/figuras/{figura_id}/')
        self.assertEqual(eliminada.status_code, 204)
        self.assertFalse(FiguraFumo.objects.filter(pk=figura_id).exists())

    def test_usuario_sin_privilegios_no_abre_gestion(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.get(reverse('catalogo:gestion')).status_code, 403)
        self.assertEqual(self.client.get(reverse('catalogo:api')).status_code, 403)

    def test_superusuario_completa_crud_del_catalogo(self):
        admin = User.objects.create_superuser(
            username='admincatalogo',
            email='catalogo@example.test',
            password='PruebaSegura-2026!',
        )
        self.client.force_login(admin)
        self.assertEqual(self.client.get('/admin/').status_code, 200)
        self.assertEqual(self.client.get(reverse('catalogo:gestion')).status_code, 200)
        self.assertEqual(self.client.get(reverse('catalogo:api')).status_code, 200)
        self.assertEqual(self.client.get(reverse('catalogo:crear')).status_code, 200)
        creada = self.client.post(reverse('catalogo:crear'), {
            'franquicia': 'Touhou',
            'nombre': 'Fumo desde panel',
            'personaje': 'Personaje panel',
            'fabricante': 'Gift',
            'escala': '',
            'precio': '2000',
            'stock': '2',
            'descripcion': '',
            'activo': 'on',
            'destacado': 'on',
        })
        self.assertRedirects(creada, reverse('catalogo:gestion'))
        figura = FiguraFumo.objects.get(nombre='Fumo desde panel')
        editar = self.client.get(reverse('catalogo:editar', args=[figura.pk]))
        self.assertEqual(editar.status_code, 200)
        confirmar = self.client.get(reverse('catalogo:eliminar', args=[figura.pk]))
        self.assertEqual(confirmar.status_code, 200)
        eliminada = self.client.post(reverse('catalogo:eliminar', args=[figura.pk]))
        self.assertRedirects(eliminada, reverse('catalogo:gestion'))
        self.assertFalse(FiguraFumo.objects.filter(pk=figura.pk).exists())

    def test_registro_asigna_grupo_sin_privilegios(self):
        respuesta = self.client.post(reverse('usuarios:registro'), {
            'first_name': 'Persona',
            'last_name': 'Prueba',
            'email': 'persona@example.test',
            'username': 'cuentanueva',
            'password1': 'FumoSeguro-2026!x',
            'password2': 'FumoSeguro-2026!x',
        })
        self.assertRedirects(respuesta, reverse('usuarios:perfil'))
        usuario = User.objects.get(username='cuentanueva')
        grupo = Group.objects.get(name='Coleccionistas')
        self.assertIn(grupo, usuario.groups.all())
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.is_superuser)
        self.assertEqual(grupo.permissions.count(), 0)

    def test_catalogo_y_portada_renderizan_con_modelo_actual(self):
        portada = self.client.get(reverse('core:inicio'))
        catalogo = self.client.get(reverse('catalogo:lista'))
        detalle = self.client.get(reverse('catalogo:detalle', args=[self.figura.slug]))
        self.assertEqual(portada.status_code, 200)
        self.assertEqual(catalogo.status_code, 200)
        self.assertEqual(detalle.status_code, 200)
