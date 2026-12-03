from django.urls import path

from . import views

app_name = 'fumofumo'

urlpatterns = [
    path('', views.listar_figuras, name='listar_figuras'),
    path('agregar/', views.index, name='agregar'),
    path('editar/<int:id>/', views.editar_figura, name='editar'),
    path('eliminar/<int:id>/', views.eliminar_figura, name='eliminar'),
]