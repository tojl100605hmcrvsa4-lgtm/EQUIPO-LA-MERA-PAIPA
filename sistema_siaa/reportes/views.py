from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from .models import Alumno, Reporte


def _es_admin(user):
    return user.is_superuser or user.is_staff or user.username == 'dev'


def crear_usuarios_base():
    if not User.objects.filter(username='dev').exists():
        User.objects.create_superuser('dev', 'dev@siaa.com', 'dev123')
    if not User.objects.filter(username='profe').exists():
        User.objects.create_user('profe', 'profe@siaa.com', 'profe123')
    if not User.objects.filter(username='alumno').exists():
        User.objects.create_user('alumno', 'alumno@siaa.com', 'alumno123')


def iniciar_sesion(request):
    crear_usuarios_base()
    error = None

    if request.method == 'POST':
        rol = request.POST.get('rol')
        usuario = request.POST.get('username')
        contrasena = request.POST.get('password')

        user = authenticate(request, username=usuario, password=contrasena)

        if user is not None:
            if rol == 'desarrollador' and usuario == 'dev':
                login(request, user)
                return redirect('lista_reportes')

            elif rol == 'profesor' and usuario == 'profe':
                login(request, user)
                return redirect('panel_docente')

            elif rol == 'alumno' and usuario == 'alumno':
                login(request, user)
                return redirect('panel_alumno')

            else:
                error = f"El usuario '{usuario}' no corresponde al perfil de {rol}."
        else:
            error = "Usuario o contraseña incorrectos."

    return render(request, 'registration/login.html', {'error': error})


@login_required
def panel_docente(request):
    if request.user.username == 'alumno':
        messages.error(request, 'No tienes permiso para acceder al panel docente.')
        return redirect('panel_alumno')

    reportes = Reporte.objects.all().order_by('-fecha')
    alumnos = Alumno.objects.all().order_by('nombre_completo')
    return render(request, 'reportes/panel_docente.html', {
        'reportes': reportes,
        'alumnos': alumnos
    })


@login_required
def panel_alumno(request):
    if request.user.username == 'profe':
        messages.error(request, 'No tienes permiso para acceder al panel del alumno.')
        return redirect('panel_docente')

    query = request.GET.get('q', '').strip()

    alumno_actual = Alumno.objects.filter(matricula=request.user.username).first()

    if alumno_actual:
        reportes = Reporte.objects.filter(alumno=alumno_actual).order_by('-fecha')
    elif query:
        # Si entró con el usuario genérico 'alumno' y busca por matrícula o nombre
        reportes = Reporte.objects.filter(
            alumno__matricula__icontains=query
        ) | Reporte.objects.filter(
            alumno__nombre_completo__icontains=query
        )
        reportes = reportes.order_by('-fecha')
    else:
        reportes = Reporte.objects.all().order_by('-fecha')

    inasistencias = reportes.filter(tipo__iexact='INASISTENCIA').count()

    return render(request, 'alumno/alumno.html', {
        'reportes': reportes,
        'inasistencias': inasistencias,
        'permitidas': 3,
        'query': query,
    })


@login_required
def lista_alumnos(request):
    if request.user.username == 'alumno':
        messages.error(request, 'No tienes permiso para ver la lista general de alumnos.')
        return redirect('panel_alumno')

    query = request.GET.get('q')

    if query:
        alumnos = Alumno.objects.filter(
            matricula__icontains=query
        ) | Alumno.objects.filter(
            nombre_completo__icontains=query
        )
    else:
        alumnos = Alumno.objects.all().order_by('grupo', 'nombre_completo')

    return render(request, 'reportes/lista_alumnos.html', {
        'alumnos': alumnos,
        'query': query
    })


@login_required
def detalle_alumno(request, alumno_id):
    if request.user.username == 'alumno':
        messages.error(request, 'No tienes permiso para acceder a esta vista.')
        return redirect('panel_alumno')

    alumno = get_object_or_404(Alumno, id=alumno_id)
    reportes = alumno.reportes.all().order_by('-fecha')

    return render(request, 'reportes/detalle_alumno.html', {
        'alumno': alumno,
        'reportes': reportes
    })


@login_required
def crear_alumno(request):
    if not _es_admin(request.user):
        messages.error(request, 'Solo administración puede registrar nuevos alumnos.')
        return redirect('panel_docente' if request.user.username == 'profe' else 'panel_alumno')

    if request.method == 'POST':
        matricula = request.POST.get('matricula', '').strip()
        nombre_completo = request.POST.get('nombre_completo', '').strip()
        grupo = request.POST.get('grupo', '').strip()
        semestre = request.POST.get('semestre', '').strip()

        if not matricula or not nombre_completo or not grupo or not semestre:
            messages.error(request, 'Todos los campos son obligatorios.')

        elif Alumno.objects.filter(matricula=matricula).exists():
            messages.error(request, 'Ya existe un alumno con esa matrícula.')

        else:
            Alumno.objects.create(
                matricula=matricula,
                nombre_completo=nombre_completo,
                grupo=grupo,
                semestre=semestre
            )

            messages.success(request, 'Alumno registrado correctamente.')
            return redirect('lista_reportes')

    return render(request, 'reportes/crear_alumno.html')


@login_required
def eliminar_alumno(request, alumno_id):
    if not _es_admin(request.user):
        messages.error(request, 'Solo administración puede eliminar alumnos.')
        return redirect('panel_docente' if request.user.username == 'profe' else 'panel_alumno')

    alumno = get_object_or_404(Alumno, id=alumno_id)

    if request.method == 'POST':
        alumno.delete()
        messages.success(request, 'Alumno eliminado correctamente.')

    return redirect('lista_reportes')


@login_required
def lista_reportes(request):
    if not _es_admin(request.user):
        messages.error(request, 'Solo administración puede acceder al panel general.')
        return redirect('panel_docente' if request.user.username == 'profe' else 'panel_alumno')

    tipo_filtro = request.GET.get('tipo')

    if tipo_filtro:
        reportes = Reporte.objects.filter(tipo=tipo_filtro).order_by('-fecha')
    else:
        reportes = Reporte.objects.all().order_by('-fecha')

    return render(request, 'reportes/lista_reportes.html', {
        'reportes': reportes,
        'tipos_reporte': Reporte.TIPOS_REPORTE,
        'tipo_seleccionado': tipo_filtro
    })


@login_required
def crear_reporte(request, alumno_id=None):
    if request.user.username == 'alumno':
        messages.error(request, 'No tienes permiso para registrar reportes.')
        return redirect('panel_alumno')

    alumnos = Alumno.objects.all().order_by('nombre_completo')

    alumno_seleccionado = (
        get_object_or_404(Alumno, id=alumno_id)
        if alumno_id else None
    )

    if request.method == 'POST':
        id_alumno = request.POST.get('alumno')
        tipo = request.POST.get('tipo')
        descripcion = request.POST.get('descripcion')
        registrado_por = request.POST.get('registrado_por')

        alumno_obj = get_object_or_404(Alumno, id=id_alumno)

        Reporte.objects.create(
            alumno=alumno_obj,
            tipo=tipo,
            descripcion=descripcion,
            registrado_por=registrado_por
        )

        messages.success(request, 'Reporte generado exitosamente.')

        if request.user.username == 'profe':
            return redirect('panel_docente')

        return redirect('detalle_alumno', alumno_id=alumno_obj.id)

    return render(request, 'reportes/crear_reporte.html', {
        'alumnos': alumnos,
        'alumno_seleccionado': alumno_seleccionado,
        'tipos_reporte': Reporte.TIPOS_REPORTE
    })


@login_required
def eliminar_reporte(request, id):
    if not _es_admin(request.user):
        messages.error(request, 'Solo administración puede eliminar reportes.')
        return redirect('panel_docente' if request.user.username == 'profe' else 'panel_alumno')

    reporte = get_object_or_404(Reporte, id=id)

    if request.method == 'POST':
        reporte.delete()
        messages.success(request, 'Reporte eliminado correctamente.')

    return redirect('lista_reportes')


@login_required
def justificar_faltas_masivas(request):
    if not _es_admin(request.user):
        messages.error(request, 'Solo administración puede justificar faltas masivas.')
        return redirect('panel_docente' if request.user.username == 'profe' else 'panel_alumno')

    if request.method == 'POST':
        fecha_str = request.POST.get('fecha', '').strip()
        grupo = request.POST.get('grupo', '').strip()
        motivo = request.POST.get('motivo', 'Suspensión de clases / Justificación administrativa').strip()

        if not fecha_str:
            messages.error(request, 'Selecciona una fecha para justificar faltas.')
            return redirect('lista_reportes')

        faltas = Reporte.objects.filter(
            fecha=fecha_str,
            tipo__iexact='INASISTENCIA'
        )
        if grupo:
            faltas = faltas.filter(alumno__grupo=grupo)

        cantidad = faltas.count()
        if cantidad == 0:
            messages.warning(request, 'No se encontraron inasistencias para esa fecha y grupo.')
        else:
            for falta in faltas:
                if '(Justificada)' not in falta.descripcion:
                    falta.descripcion = f"{falta.descripcion} (Justificada: {motivo})"
                falta.tipo = 'JUSTIFICADA'
                falta.save()
            messages.success(request, f'Se justificaron {cantidad} falta(s) correctamente.')

    return redirect('lista_reportes')