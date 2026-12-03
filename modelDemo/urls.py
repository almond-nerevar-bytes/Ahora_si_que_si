"""
URL configuration for modelDemo project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from modelApp import views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


core_patterns = ([
    path('', views.inicio, name='inicio'),
    path('nosotros/', views.nosotros, name='nosotros'),
], 'core')

catalogo_patterns = ([
    path('', views.catalogo_lista, name='lista'),
    path('gestion/', views.catalogo_gestion, name='gestion'),
    path('api/', views.catalogo_api, name='api'),
    path('crear/', views.index, name='crear'),
    path('editar/<int:id>/', views.editar_figura, name='editar'),
    path('eliminar/<int:id>/', views.eliminar_figura, name='eliminar'),
    path('<slug:slug>/', views.catalogo_detalle, name='detalle'),
], 'catalogo')

pedidos_patterns = ([
    path('', views.carrito, name='ver'),
    path('agregar/<int:id>/', views.agregar_carrito, name='agregar'),
    path('restar/<int:id>/', views.restar_carrito, name='restar'),
    path('eliminar/<int:id>/', views.eliminar_carrito, name='eliminar'),
    path('limpiar/', views.limpiar_carrito, name='limpiar'),
    path('checkout/', views.checkout, name='checkout'),
    path('exito/', views.checkout_exito, name='exito'),
], 'pedidos')

usuarios_patterns = ([
    path('login/', views.login_usuario, name='login'),
    path('logout/', LogoutView.as_view(next_page='/'), name='logout'),
    path('registro/', views.registro_usuario, name='registro'),
    path('perfil/', views.perfil_usuario, name='perfil'),
], 'usuarios')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include(core_patterns, namespace='core')),
    path('catalogo/', include(catalogo_patterns, namespace='catalogo')),
    path('pedidos/', include(pedidos_patterns, namespace='pedidos')),
    path('usuarios/', include(usuarios_patterns, namespace='usuarios')),
    path('figuras/', include('modelApp.urls')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/figuras/', views.figura_list_create, name='api_figura_list_create'),
    path('api/figuras/<int:pk>/', views.figura_detail, name='api_figura_detail'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
