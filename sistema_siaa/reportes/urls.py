from django.urls import path
from . import views

urlpatterns = [
    path('', views.lista_reportes, name='lista_reportes'),
    path('docente/', views.panel_docente, name='panel_docente'),
    path('alumno/', views.panel_alumno, name='panel_alumno'),
    path('nuevo/', views.crear_reporte, name='crear_reporte'),
    path('alumno/nuevo/', views.crear_alumno, name='crear_alumno'),
    path('alumno/<int:alumno_id>/', views.detalle_alumno, name='detalle_alumno'),
    path('alumno/eliminar/<int:alumno_id>/', views.eliminar_alumno, name='eliminar_alumno'),
    path('eliminar/<int:id>/', views.eliminar_reporte, name='eliminar_reporte'),
    path('justificar-faltas/', views.justificar_faltas_masivas, name='justificar_faltas_masivas'),
]