from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Alumno, Reporte


@login_required
def inicio_panel(request):
    user = request.user
    if user.is_superuser or user.is_staff:
        return redirect('lista_reportes')
    if user.groups.filter(name='Docente').exists():
        return redirect('panel_docente')
    if user.groups.filter(name='Alumno').exists():
        return redirect('panel_alumno')
    return redirect('lista_reportes')


@login_required
def panel_docente(request):
    if request.user.groups.filter(name='Alumno').exists() and not (request.user.is_superuser or request.user.is_staff):
        return redirect('panel_alumno')

    reportes = Reporte.objects.all().order_by('-fecha')
    return render(request, 'reportes/panel_docente.html', {
        'reportes': reportes
    })


@login_required
def panel_alumno(request):
    user = request.user
    nombre_completo = user.get_full_name().strip()

    alumno_obj = (
        Alumno.objects.filter(nombre_completo__iexact=nombre_completo).first()
        if nombre_completo else None
    )
    if not alumno_obj:
        alumno_obj = Alumno.objects.filter(nombre_completo__icontains=user.username).first()

    if alumno_obj:
        mis_reportes = Reporte.objects.filter(alumno=alumno_obj).order_by('-fecha')
    elif nombre_completo:
        mis_reportes = Reporte.objects.filter(alumno__nombre_completo__icontains=nombre_completo).order_by('-fecha')
    else:
        mis_reportes = Reporte.objects.none()

    total_faltas = mis_reportes.filter(tipo__icontains='Inasistencia').count()
    limite_faltas = 3

    return render(request, 'reportes/panel_alumno.html', {
        'reportes': mis_reportes,
        'alumno_obj': alumno_obj,
        'total_faltas': total_faltas,
        'limite_faltas': limite_faltas,
        'en_riesgo': total_faltas >= limite_faltas,
    })


@login_required
def lista_alumnos(request):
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
    alumno = get_object_or_404(Alumno, id=alumno_id)
    reportes = alumno.reportes.all().order_by('-fecha')

    return render(request, 'reportes/detalle_alumno.html', {
        'alumno': alumno,
        'reportes': reportes
    })


@login_required
def crear_alumno(request):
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
    alumno = get_object_or_404(Alumno, id=alumno_id)

    if request.method == 'POST':
        alumno.delete()
        messages.success(request, 'Alumno eliminado correctamente.')

    return redirect('lista_reportes')


@login_required
def lista_reportes(request):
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

        if request.user.groups.filter(name='Docente').exists() and not (request.user.is_superuser or request.user.is_staff):
            return redirect('panel_docente')

        return redirect('detalle_alumno', alumno_id=alumno_obj.id)

    return render(request, 'reportes/crear_reporte.html', {
        'alumnos': alumnos,
        'alumno_seleccionado': alumno_seleccionado,
        'tipos_reporte': Reporte.TIPOS_REPORTE
    })


@login_required
def eliminar_reporte(request, id):
    reporte = get_object_or_404(Reporte, id=id)

    if request.method == 'POST':
        reporte.delete()
        messages.success(request, 'Reporte eliminado correctamente.')

    return redirect('lista_reportes')