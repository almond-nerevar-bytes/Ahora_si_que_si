from decimal import Decimal, ROUND_HALF_UP
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from . import forms
from .ModelSerializer import FiguraSerializer
from .models import FiguraFumo, Pedido, PedidoItem


CART_SESSION_KEY = 'carrito'
IVA_RATE = Decimal('0.19')
PESO = Decimal('1')


def _es_superusuario(user):
    return user.is_authenticated and user.is_superuser


def superusuario_requerido(view_func):
    @wraps(view_func)
    @login_required
    def comprobar_permiso(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return comprobar_permiso


def _redondear_pesos(valor):
    return valor.quantize(PESO, rounding=ROUND_HALF_UP)


def _obtener_carrito(request):
    carrito = request.session.get(CART_SESSION_KEY, {})
    if not isinstance(carrito, dict):
        carrito = {}
    normalizado = {}
    for figura_id, cantidad in carrito.items():
        try:
            figura_id, cantidad = str(int(figura_id)), int(cantidad)
        except (TypeError, ValueError):
            continue
        if int(figura_id) > 0 and cantidad > 0:
            normalizado[figura_id] = cantidad
    if normalizado != carrito:
        request.session[CART_SESSION_KEY] = normalizado
    return normalizado


def _resumen_carrito(request):
    carrito = _obtener_carrito(request)
    figuras = FiguraFumo.objects.filter(pk__in=carrito.keys()).order_by('pk')
    items = []
    subtotal_bruto = Decimal('0')
    ids_validos = set()
    for figura in figuras:
        ids_validos.add(str(figura.pk))
        cantidad = carrito[str(figura.pk)]
        subtotal_item = figura.precio * cantidad
        subtotal_bruto += subtotal_item
        items.append({
            'id': figura.pk,
            'slug': figura.slug,
            'nombre': figura.nombre,
            'fabricante': figura.fabricante,
            'precio': figura.precio,
            'cantidad': cantidad,
            'subtotal': subtotal_item,
            'imagen_url': figura.imagen.url if figura.imagen else '',
            'stock': figura.stock,
            'disponible': figura.activo and figura.stock >= cantidad,
        })
    if set(carrito) != ids_validos:
        request.session[CART_SESSION_KEY] = {
            figura_id: cantidad
            for figura_id, cantidad in carrito.items()
            if figura_id in ids_validos
        }
        request.session.modified = True
    subtotal = _redondear_pesos(subtotal_bruto)
    iva = _redondear_pesos(subtotal * IVA_RATE)
    total = subtotal + iva
    cantidad_total = sum(item['cantidad'] for item in items)
    return {
        'items_carrito': items,
        'subtotal': subtotal,
        'iva': iva,
        'total': total,
        'carrito_total_items': cantidad_total,
        'esta_vacio': not items,
        'hay_stock_suficiente': all(item['disponible'] for item in items),
    }


@superusuario_requerido
def index(request):
    form = forms.FiguraFumoForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Figura creada correctamente.')
        return redirect('catalogo:gestion')
    return render(request, 'catalogo/FUMO_form.html', {
        'form': form,
        'titulo_accion': 'Registrar figura',
        'boton_texto': 'Crear figura',
    })


@superusuario_requerido
def listar_figuras(request):
    return redirect('catalogo:gestion')


@superusuario_requerido
def editar_figura(request, id):
    figura = get_object_or_404(FiguraFumo, pk=id)
    form = forms.FiguraFumoForm(request.POST or None, request.FILES or None, instance=figura)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Figura actualizada correctamente.')
        return redirect('catalogo:gestion')
    return render(request, 'catalogo/FUMO_form.html', {
        'form': form,
        'fumo': figura,
        'titulo_accion': 'Editar figura',
        'boton_texto': 'Guardar cambios',
    })


@superusuario_requerido
def eliminar_figura(request, id):
    figura = get_object_or_404(FiguraFumo, pk=id)
    if request.method == 'POST':
        figura.delete()
        messages.success(request, 'Figura eliminada correctamente.')
        return redirect('catalogo:gestion')
    return render(request, 'catalogo/FUMO_confirmar_eliminar.html', {'fumo': figura})


def inicio(request):
    return render(request, 'core/index.html', {
        'destacadas': FiguraFumo.objects.filter(activo=True, destacado=True),
        'franquicias': FiguraFumo._meta.get_field('franquicia').choices,
    })


def nosotros(request):
    return render(request, 'core/nosotres.html')


def catalogo_lista(request):
    fumos = FiguraFumo.objects.filter(activo=True)
    query = request.GET.get('q', '').strip()
    if query:
        fumos = fumos.filter(
            Q(nombre__icontains=query)
            | Q(personaje__icontains=query)
            | Q(fabricante__icontains=query)
            | Q(franquicia__icontains=query)
        )
    franquicia = request.GET.get('franquicia', '').strip()
    if franquicia in dict(FiguraFumo._meta.get_field('franquicia').choices):
        fumos = fumos.filter(franquicia=franquicia)

    orden = request.GET.get('orden', 'recientes')
    ordenamientos = {
        'recientes': '-id',
        'precio_asc': 'precio',
        'precio_desc': '-precio',
        'nombre_asc': 'nombre',
    }
    fumos = fumos.order_by(ordenamientos.get(orden, '-id'))
    paginator = Paginator(fumos, 12)
    pagina = paginator.get_page(request.GET.get('page'))
    return render(request, 'catalogo/FUMO_lista.html', {
        'fumos': pagina,
        'query_actual': query,
        'franquicia_seleccionada': franquicia,
        'orden_actual': orden,
        'total_resultados': paginator.count,
        'franquicias': FiguraFumo._meta.get_field('franquicia').choices,
    })


@superusuario_requerido
def catalogo_gestion(request):
    fumos = FiguraFumo.objects.all()
    query = request.GET.get('q', '').strip()
    if query:
        fumos = fumos.filter(
            Q(nombre__icontains=query)
            | Q(personaje__icontains=query)
            | Q(fabricante__icontains=query)
            | Q(franquicia__icontains=query)
        )
    return render(request, 'catalogo/gestion_FUMO.html', {
        'fumos': fumos.order_by('nombre'),
        'query': query,
    })


@superusuario_requerido
def catalogo_api(request):
    return render(request, 'catalogo/api_crud.html')


def catalogo_detalle(request, slug):
    figura = get_object_or_404(FiguraFumo, slug=slug, activo=True)
    return render(request, 'catalogo/FUMO_detalle.html', {'fumo': figura})


def carrito(request):
    return render(request, 'pedidos/carrito.html', _resumen_carrito(request))


@require_POST
def agregar_carrito(request, id):
    figura = get_object_or_404(FiguraFumo, pk=id, activo=True)
    carrito = _obtener_carrito(request)
    clave = str(figura.pk)
    cantidad_actual = carrito.get(clave, 0)
    if figura.stock <= cantidad_actual:
        messages.warning(request, 'No hay más unidades disponibles para agregar.')
    else:
        carrito[clave] = cantidad_actual + 1
        request.session[CART_SESSION_KEY] = carrito
        request.session.modified = True
        messages.success(request, 'El producto se agregó al carrito.')
    return redirect('pedidos:ver')


@require_POST
def restar_carrito(request, id):
    carrito = _obtener_carrito(request)
    clave = str(id)
    if clave in carrito:
        carrito[clave] -= 1
        if carrito[clave] <= 0:
            carrito.pop(clave)
        request.session[CART_SESSION_KEY] = carrito
        request.session.modified = True
    return redirect('pedidos:ver')


@require_POST
def eliminar_carrito(request, id):
    carrito = _obtener_carrito(request)
    carrito.pop(str(id), None)
    request.session[CART_SESSION_KEY] = carrito
    request.session.modified = True
    return redirect('pedidos:ver')


@require_POST
def limpiar_carrito(request):
    request.session[CART_SESSION_KEY] = {}
    request.session.modified = True
    return redirect('pedidos:ver')


@login_required
def checkout(request):
    contexto = _resumen_carrito(request)
    if contexto['esta_vacio']:
        messages.info(request, 'Agrega productos al carrito antes de confirmar la compra.')
        return redirect('pedidos:ver')
    if request.method != 'POST':
        return render(request, 'pedidos/checkout_confirmar.html', contexto)
    try:
        with transaction.atomic():
            carrito = _obtener_carrito(request)
            figuras = []
            for figura_id, cantidad in sorted(carrito.items(), key=lambda item: int(item[0])):
                figura = FiguraFumo.objects.select_for_update().filter(
                    pk=figura_id, activo=True
                ).first()
                if figura is None:
                    raise ValueError('Uno de los productos ya no está disponible.')
                if figura.stock < cantidad:
                    raise ValueError(f'Stock insuficiente para {figura.nombre}. Disponible: {figura.stock}.')
                figuras.append((figura, cantidad))

            subtotal_bruto = sum((figura.precio * cantidad for figura, cantidad in figuras), Decimal('0'))
            subtotal = _redondear_pesos(subtotal_bruto)
            iva = _redondear_pesos(subtotal * IVA_RATE)
            pedido = Pedido.objects.create(
                usuario=request.user,
                subtotal=subtotal,
                iva=iva,
                total=subtotal + iva,
            )
            for figura, cantidad in figuras:
                importe = figura.precio * cantidad
                PedidoItem.objects.create(
                    pedido=pedido,
                    figura=figura,
                    nombre=figura.nombre,
                    fabricante=figura.fabricante,
                    precio=figura.precio,
                    cantidad=cantidad,
                    subtotal=importe,
                )
                figura.stock -= cantidad
                figura.save(update_fields=['stock'])
    except ValueError as error:
        messages.error(request, str(error))
        return redirect('pedidos:ver')

    request.session[CART_SESSION_KEY] = {}
    request.session['ultimo_pedido_id'] = pedido.pk
    request.session.modified = True
    messages.success(request, 'Tu pedido fue procesado correctamente.')
    return redirect('pedidos:exito')


@login_required
def checkout_exito(request):
    pedido_id = request.session.get('ultimo_pedido_id')
    pedido = Pedido.objects.filter(pk=pedido_id, usuario=request.user).first()
    if pedido is None:
        messages.info(request, 'No hay una compra reciente para mostrar.')
        return redirect('pedidos:ver')
    return render(request, 'pedidos/checkout_exito.html', {
        'orden': pedido,
        'orden_id': pedido.codigo,
        'items': pedido.items.all(),
        'subtotal': pedido.subtotal,
        'iva': pedido.iva,
        'total': pedido.total,
    })


def login_usuario(request):
    if request.method == 'POST':
        form = forms.LoginColeccionistaForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect(request.POST.get('next') or 'core:inicio')
    else:
        form = forms.LoginColeccionistaForm(request)
    return render(request, 'usuarios/login.html', {'form': form, 'next': request.GET.get('next', '')})


def registro_usuario(request):
    if request.method == 'POST':
        form = forms.RegistroColeccionistaForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            grupo, _ = Group.objects.get_or_create(name='Coleccionistas')
            grupo.permissions.clear()
            usuario.groups.add(grupo)
            login(request, usuario)
            messages.success(request, 'Cuenta creada. Ya puedes comprar en la tienda.')
            return redirect('usuarios:perfil')
    else:
        form = forms.RegistroColeccionistaForm()
    return render(request, 'usuarios/registro.html', {'form': form})


@login_required
def perfil_usuario(request):
    return render(request, 'usuarios/perfil.html', {
        'usuario': request.user,
        'pedidos': Pedido.objects.filter(usuario=request.user).prefetch_related('items'),
    })


class IsAdminUserOrReadOnly(BasePermission):
    """Lectura pública; las operaciones que modifican requieren una cuenta staff."""

    def has_permission(self, request, view):
        if request.method in ('GET', 'HEAD', 'OPTIONS'):
            return True
        permiso_por_metodo = {
            'POST': 'modelApp.add_figurafumo',
            'PUT': 'modelApp.change_figurafumo',
            'PATCH': 'modelApp.change_figurafumo',
            'DELETE': 'modelApp.delete_figurafumo',
        }
        permiso = permiso_por_metodo.get(request.method)
        return bool(
            permiso
            and request.user
            and request.user.is_authenticated
            and request.user.is_staff
            and request.user.has_perm(permiso)
        )


@api_view(['GET', 'POST'])
@permission_classes([IsAdminUserOrReadOnly])
def figura_list_create(request):
    if request.method == 'GET':
        figuras = FiguraFumo.objects.all().order_by('id')
        return Response(FiguraSerializer(figuras, many=True).data, status=status.HTTP_200_OK)

    serializer = FiguraSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAdminUserOrReadOnly])
def figura_detail(request, pk):
    figura = get_object_or_404(FiguraFumo, pk=pk)
    if request.method == 'GET':
        return Response(FiguraSerializer(figura).data, status=status.HTTP_200_OK)

    if request.method in ('PUT', 'PATCH'):
        serializer = FiguraSerializer(
            figura,
            data=request.data,
            partial=request.method == 'PATCH',
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    figura.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
