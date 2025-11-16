# principal.py - Aplicación Principal en Español (CORREGIDO)

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, Blueprint
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from functools import wraps
from datetime import date, datetime
from config import Configuracion
from models import (bd, Usuario, Ciclo, Carrera, Curso, Alumno, Preceptor, Profesor,
                     AsignacionPreceptor, AsignacionProfesor, Asistencia, inicializar_datos_base)
# Importamos el Blueprint de reportes
from reportes import reporte_bp 

aplicacion = Flask(__name__)
aplicacion.config.from_object(Configuracion)
bd.init_app(aplicacion)

gestor_login = LoginManager(aplicacion)
gestor_login.login_view = 'login'

# REGISTRO DEL BLUEPRINT DE REPORTES
aplicacion.register_blueprint(reporte_bp, url_prefix='/reportes')

@gestor_login.user_loader
def cargar_usuario(id_usuario):
    return Usuario.query.get(int(id_usuario))

# ============================================
# DECORADORES DE ROLES
# ============================================

def rol_requerido(*roles):
    """Decorador para requerir roles específicos"""
    def decorador(f):
        @wraps(f)
        def funcion_decorada(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            if current_user.rol not in roles:
                flash('No tienes permisos para acceder a esta sección.', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return funcion_decorada
    return decorador

def jefe_requerido(f):
    """Solo para jefe de preceptores"""
    return rol_requerido('jefe_preceptores')(f)

def jefe_o_preceptor(f):
    """Para jefe o preceptor"""
    return rol_requerido('jefe_preceptores', 'preceptor')(f)

# ============================================
# INICIALIZACIÓN
# ============================================

with aplicacion.app_context():
    bd.create_all()
    inicializar_datos_base()

# ============================================
# AUTENTICACIÓN
# ============================================

@aplicacion.route('/registrar', methods=['GET', 'POST'])
@jefe_requerido
def register():
    if request.method == 'POST':
        nombre_usuario = request.form['username'].strip()
        email = request.form['email'].strip()
        contrasenia = request.form['password']
        rol = request.form['rol']
        
        if not nombre_usuario or not email or not contrasenia:
            flash('Completa todos los campos', 'error')
            return redirect(url_for('register'))
        
        if Usuario.query.filter((Usuario.nombre_usuario==nombre_usuario)|(Usuario.email==email)).first():
            flash('Usuario o email ya registrado', 'error')
            return redirect(url_for('register'))
        
        usuario = Usuario(nombre_usuario=nombre_usuario, email=email, rol=rol)
        usuario.establecer_contrasenia(contrasenia)
        
        if rol == 'preceptor':
            preceptor_id = request.form.get('preceptor_id')
            if preceptor_id:
                usuario.preceptor_id = int(preceptor_id)
        elif rol == 'profesor':
            profesor_id = request.form.get('profesor_id')
            if profesor_id:
                usuario.profesor_id = int(profesor_id)
        
        bd.session.add(usuario)
        bd.session.commit()
        flash('Usuario registrado exitosamente.', 'success')
        return redirect(url_for('dashboard'))
    
    preceptores = Preceptor.query.filter(~Preceptor.id.in_(
        bd.session.query(Usuario.preceptor_id).filter(Usuario.preceptor_id.isnot(None))
    )).all()
    profesores = Profesor.query.filter(~Profesor.id.in_(
        bd.session.query(Usuario.profesor_id).filter(Usuario.profesor_id.isnot(None))
    )).all()
    
    return render_template('register.html', preceptores=preceptores, profesores=profesores)

@aplicacion.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        contrasenia = request.form.get('password')
        usuario = Usuario.query.filter_by(email=email).first()
        
        if email and usuario and usuario.verificar_contrasenia(contrasenia):
            if not usuario.activo:
                flash('Tu cuenta está desactivada. Contacta al administrador.', 'error')
                return redirect(url_for('login'))
            
            usuario.ultimo_acceso = datetime.now()
            bd.session.commit()
            login_user(usuario)
            return redirect(url_for('dashboard'))
        
        flash('Credenciales inválidas', 'error')
    return render_template('login.html')

@aplicacion.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ============================================
# PANEL PRINCIPAL
# ============================================

@aplicacion.route('/')
@login_required
def dashboard():
    ciclos = Ciclo.query.all()
    carreras = Carrera.query.all()
    
    contexto = {
        'cycles': ciclos,
        'careers': carreras,
        'assigned_courses': current_user.obtener_cursos_asignados()
    }
    
    if current_user.es_jefe():
        contexto.update({
            'total_students': Alumno.query.count(),
            'total_preceptors': Preceptor.query.filter_by(estado='Activo').count(),
            'total_teachers': Profesor.query.filter_by(estado='Activo').count()
        })
    
    return render_template('dashboard.html', **contexto)

# ============================================
# API AUXILIARES
# ============================================

@aplicacion.route('/api/cursos')
@login_required
def api_cursos():
    ciclo_id = request.args.get('ciclo_id', type=int)
    carrera_id = request.args.get('carrera_id', type=int) 
    
    if not ciclo_id:
        return jsonify({'error': 'Falta el ciclo_id'}), 400
    
    # Consulta base: siempre por ciclo_id y activo
    consulta = Curso.query.filter_by(activo=True, ciclo_id=ciclo_id)

    # Si el usuario no es jefe, se restringe a sus cursos asignados.
    if current_user.es_jefe():
        pass # El jefe puede ver todos los cursos.
    else:
        # Filtra solo por los cursos que el usuario tiene asignados
        asignados = [c.id for c in current_user.obtener_cursos_asignados()]
        consulta = consulta.filter(Curso.id.in_(asignados))

    # Lógica de filtrado por carrera (se aplica a todos los roles)
    if ciclo_id != 1 and carrera_id is not None:
        consulta = consulta.filter_by(carrera_id=carrera_id)
    elif ciclo_id == 1:
        consulta = consulta.filter(Curso.carrera_id.is_(None))

    cursos = consulta.order_by(Curso.anio, Curso.division).all()

    return jsonify([
        {
            'id': c.id,
            'etiqueta': f"{c.anio}º {c.division}ª ({c.carrera.nombre if c.carrera else 'Básico'})", # Mejor etiqueta
            'anio': c.anio,
            'division': c.division
        } for c in cursos
    ])

@aplicacion.route('/api/carreras')
@login_required
def api_carreras():
    """Devuelve una lista de todas las carreras activas."""
    carreras = Carrera.query.filter_by(activo=True).all()
    return jsonify([
        {
            'id': c.id,
            'nombre': c.nombre
        } for c in carreras
    ])

@aplicacion.route('/api/preceptores')
@login_required
def api_preceptores():
    preceptores = Preceptor.query.order_by(Preceptor.apellido, Preceptor.nombre).all()
    return jsonify([
        {
            'id': p.id,
            'nombre': f"{p.apellido}, {p.nombre}",
            'turno_maniana': p.turno_maniana,
            'turno_tarde': p.turno_tarde,
            'dni': p.dni,
            'estado': p.estado
        } for p in preceptores
    ])

@aplicacion.route('/api/preceptores/<int:preceptor_id>')
@jefe_requerido
def api_preceptor_detalle(preceptor_id):
    """Devuelve los datos de un preceptor específico."""
    preceptor = Preceptor.query.get_or_404(preceptor_id)
    return jsonify({
        'id': preceptor.id, 'dni': preceptor.dni, 'nombre': preceptor.nombre,
        'apellido': preceptor.apellido, 'turno_maniana': preceptor.turno_maniana,
        'turno_tarde': preceptor.turno_tarde, 'estado': preceptor.estado
    })

@aplicacion.route('/api/profesores')
@login_required
def api_profesores():
    profesores = Profesor.query.order_by(Profesor.apellido, Profesor.nombre).all()
    return jsonify([
        {
            'id': p.id,
            'nombre': f"{p.apellido}, {p.nombre}",
            'dni': p.dni,
            'materia': p.materia_principal,
            'estado': p.estado
        } for p in profesores
    ])

@aplicacion.route('/api/profesores/<int:profesor_id>')
@jefe_requerido
def api_profesor_detalle(profesor_id):
    """Devuelve los datos de un profesor específico."""
    profesor = Profesor.query.get_or_404(profesor_id)
    return jsonify({
        'id': profesor.id, 
        'dni': profesor.dni, 
        'nombre': profesor.nombre,
        'apellido': profesor.apellido, 
        'materia': profesor.materia_principal,
        'email': profesor.email, # Aseguramos que el email se envía
        'estado': profesor.estado
    })

@aplicacion.route('/api/profesores/<int:profesor_id>/asignaciones')
@jefe_requerido
def api_profesor_asignaciones(profesor_id):
    """Devuelve el nombre del profesor y sus cursos asignados."""
    profesor = Profesor.query.get_or_404(profesor_id)
    asignaciones = AsignacionProfesor.query.filter_by(profesor_id=profesor.id).all()
    
    cursos_asignados = []
    for a in asignaciones:
        cursos_asignados.append({
            'asignacion_id': a.id,
            'ciclo': a.curso.ciclo.nombre,
            'carrera': a.curso.carrera.nombre if a.curso.carrera else 'N/A',
            'curso': f"{a.curso.anio}º {a.curso.division}ª",
            'materia': a.materia # Único para profesores
        })
    
    return jsonify({
        'profesor_nombre': f"{profesor.apellido}, {profesor.nombre}",
        'asignaciones': cursos_asignados
    })
# ============================================
# GESTIÓN DE ALUMNOS - CARGA MASIVA
# ============================================

@aplicacion.route('/alumnos/preparar-carga', methods=['POST'])
@jefe_requerido
def preparar_carga_alumnos():
    """Paso 1: Preparar la carga masiva de alumnos"""
    datos = request.form
    
    # Guardar datos en sesión
    session['carga_masiva'] = {
        'ciclo_id': int(datos.get('ciclo_id')),
        'carrera_id': int(datos.get('carrera_id')) if datos.get('carrera_id') else None,
        'curso_id': int(datos.get('curso_id')),
        'turno': datos.get('turno'),
        'preceptor_id': int(datos.get('preceptor_id')) if datos.get('preceptor_id') else None,
        'cantidad': int(datos.get('cantidad')),
        'indice_actual': 0,
        'alumnos_guardados': []
    }
    
    flash(f'Se registrarán {session["carga_masiva"]["cantidad"]} alumnos. Completa los datos de cada uno.', 'info')
    return redirect(url_for('formulario_carga_alumno'))

@aplicacion.route('/alumnos/formulario-carga')
@jefe_requerido
def formulario_carga_alumno():
    """Muestra el formulario para cada alumno"""
    if 'carga_masiva' not in session:
        flash('No hay carga masiva en proceso', 'error')
        return redirect(url_for('dashboard'))
    
    datos_carga = session['carga_masiva']
    indice = datos_carga['indice_actual']
    total = datos_carga['cantidad']
    
    if indice >= total:
        flash(f'✅ ¡Carga completada! Se registraron {total} alumnos.', 'success')
        session.pop('carga_masiva', None)
        return redirect(url_for('dashboard'))
    
    # Obtener datos del curso para mostrar
    curso = Curso.query.get(datos_carga['curso_id'])
    ciclo = Ciclo.query.get(datos_carga['ciclo_id'])
    carrera = Carrera.query.get(datos_carga['carrera_id']) if datos_carga['carrera_id'] else None
    
    contexto = {
        'indice_actual': indice + 1,
        'total': total,
        'porcentaje': int((indice / total) * 100),
        'ciclo': ciclo.nombre,
        'carrera': carrera.nombre if carrera else 'N/A',
        'curso': f"{curso.anio}º {curso.division}ª",
        'turno': datos_carga['turno'],
        'datos_carga': datos_carga
    }
    
    return render_template('formulario_alumno_masivo.html', **contexto)

@aplicacion.route('/alumnos/registrar-uno', methods=['POST'])
@jefe_requerido
def registrar_alumno_carga():
    """Registra un alumno dentro de la carga masiva"""
    if 'carga_masiva' not in session:
        flash('No hay carga masiva en proceso', 'error')
        return redirect(url_for('dashboard'))
    
    datos = request.form
    datos_carga = session['carga_masiva']
    
    # Validar DNI único
    dni = datos.get('dni').strip()
    if Alumno.query.filter_by(dni=dni).first():
        flash(f'⚠️ Ya existe un alumno con DNI {dni}. Ingresa otro DNI.', 'error')
        return redirect(url_for('formulario_carga_alumno'))
    
    # Crear alumno
    alumno = Alumno(
        dni=dni,
        nombre=datos.get('nombre').strip(),
        apellido=datos.get('apellido').strip(),
        fecha_nacimiento=datos.get('fecha_nacimiento') if datos.get('fecha_nacimiento') else None,
        telefono=datos.get('telefono', '').strip(),
        email=datos.get('email', '').strip(),
        direccion=datos.get('direccion', '').strip(),
        nombre_tutor=datos.get('nombre_tutor', '').strip(),
        telefono_tutor=datos.get('telefono_tutor', '').strip(),
        ciclo_id=datos_carga['ciclo_id'],
        carrera_id=datos_carga['carrera_id'],
        curso_id=datos_carga['curso_id'],
        turno=datos_carga['turno'],
        preceptor_id=datos_carga['preceptor_id'],
        observaciones=datos.get('observaciones', '').strip()
    )
    
    bd.session.add(alumno)
    bd.session.commit()
    
    # Actualizar sesión
    datos_carga['indice_actual'] += 1
    datos_carga['alumnos_guardados'].append(alumno.id)
    session['carga_masiva'] = datos_carga
    
    flash(f'✓ Alumno {alumno.apellido}, {alumno.nombre} registrado ({datos_carga["indice_actual"]}/{datos_carga["cantidad"]})', 'success')
    
    return redirect(url_for('formulario_carga_alumno'))

@aplicacion.route('/alumnos/cancelar-carga')
@jefe_requerido
def cancelar_carga_alumnos():
    """Cancela la carga masiva"""
    if 'carga_masiva' in session:
        cantidad_guardados = len(session['carga_masiva']['alumnos_guardados'])
        session.pop('carga_masiva', None)
        flash(f'Carga cancelada. Se guardaron {cantidad_guardados} alumnos.', 'info')
    return redirect(url_for('dashboard'))

# ============================================
# GESTIÓN INDIVIDUAL DE ALUMNOS
# ============================================

@aplicacion.route('/alumnos/crear', methods=['POST'])
@jefe_requerido
def crear_alumno():
    """Crea un alumno individual"""
    datos = request.form
    dni = datos.get('dni').strip()
    
    if Alumno.query.filter_by(dni=dni).first():
        flash('Ya existe un alumno con ese DNI.', 'error')
        return redirect(url_for('dashboard'))
    
    # Manejar los datos de carrera y preceptor que pueden ser None o cadenas vacías
    carrera_id = int(datos.get('carrera_id')) if datos.get('carrera_id') else None
    preceptor_id = int(datos.get('preceptor_id')) if datos.get('preceptor_id') else None
    
    alumno = Alumno(
        dni=dni,
        nombre=datos.get('nombre').strip(),
        apellido=datos.get('apellido').strip(),
        fecha_nacimiento=datos.get('fecha_nacimiento') if datos.get('fecha_nacimiento') else None,
        ciclo_id=int(datos.get('ciclo_id')),
        carrera_id=carrera_id,
        curso_id=int(datos.get('curso_id')),
        turno=datos.get('turno'),
        preceptor_id=preceptor_id
        # ... (Otros campos del alumno)
    )
    
    bd.session.add(alumno)
    bd.session.commit()
    flash('Alumno registrado correctamente.', 'success')
    return redirect(url_for('dashboard'))

@aplicacion.route('/alumnos/por-curso')
@login_required
def alumnos_por_curso():
    curso_id = request.args.get('curso_id', type=int)
    
    # Verificar permisos
    if not current_user.es_jefe():
        asignados = [c.id for c in current_user.obtener_cursos_asignados()]
        if curso_id not in asignados:
            return jsonify({'error': 'No tienes acceso a este curso'}), 403
    
    alumnos = Alumno.query.filter_by(curso_id=curso_id).order_by(Alumno.apellido, Alumno.nombre).all()
    return jsonify([
        {
            'id': a.id,
            'dni': a.dni,
            'nombre': a.nombre,
            'apellido': a.apellido,
            'turno': a.turno
            # Faltan datos de Curso y Preceptor para la tabla, se asume que JS los maneja
        } for a in alumnos
    ])

# ============================================
# GESTIÓN DE PRECEPTORES
# ============================================

@aplicacion.route('/preceptores/crear', methods=['POST'])
@jefe_requerido
def crear_preceptor():
    datos = request.form
    try:
        dni = datos.get('dni').strip()
        
        if Preceptor.query.filter_by(dni=dni).first():
            return jsonify({'error': f'Ya existe un preceptor con el DNI {dni}.'}), 400
        
        preceptor = Preceptor(
            dni=dni,
            nombre=datos.get('nombre').strip(),
            apellido=datos.get('apellido').strip(),
            turno_maniana=datos.get('turno_maniana') == 'on',
            turno_tarde=datos.get('turno_tarde') == 'on',
            estado='Activo'
        )
        
        bd.session.add(preceptor)
        bd.session.commit()
        return jsonify({'success': 'Preceptor registrado correctamente.'}), 200
    except Exception as e:
        bd.session.rollback()
        return jsonify({'error': str(e)}), 500

@aplicacion.route('/preceptores/update', methods=['POST'])
@jefe_requerido
def actualizar_preceptor():
    """Actualiza los datos de un preceptor."""
    preceptor_id = request.form.get('id')
    preceptor = Preceptor.query.get_or_404(preceptor_id)
    
    datos = request.form
    preceptor.dni = datos.get('dni').strip()
    preceptor.nombre = datos.get('nombre').strip()
    preceptor.apellido = datos.get('apellido').strip()
    
    # Manejo de checkboxes: Si no están en el formulario, son 'off' (False)
    preceptor.turno_maniana = datos.get('turno_maniana') == 'on'
    preceptor.turno_tarde = datos.get('turno_tarde') == 'on'
    
    preceptor.estado = datos.get('estado', 'Activo')
    
    try:
        bd.session.commit()
        return jsonify({'success': 'Preceptor actualizado correctamente.'}), 200
    except Exception as e:
        bd.session.rollback()
        return jsonify({'error': str(e)}), 500

@aplicacion.route('/preceptores/eliminar/<int:preceptor_id>', methods=['POST'])
@jefe_requerido
def eliminar_preceptor(preceptor_id):
    """Elimina un preceptor."""
    try:
        preceptor = Preceptor.query.get_or_404(preceptor_id)
        
        bd.session.delete(preceptor)
        bd.session.commit()
        return jsonify({'success': 'Preceptor eliminado correctamente.'})
    
    except Exception as e:
        bd.session.rollback()
        return jsonify({'error': str(e)}), 500

@aplicacion.route('/preceptores/asignar', methods=['POST'])
@jefe_requerido
def asignar_preceptor():
    datos = request.form
    
    try:
        # Asegúrate de que estos campos existen y se convierten
        preceptor_id = int(datos['preceptor_id'])
        curso_id = int(datos['course_id']) # Corregido: 'course_id' en el HTML
        turno = datos['turno']
        
        # 1. Buscar si la asignación ya existe
        existe = AsignacionPreceptor.query.filter_by(
            preceptor_id=preceptor_id, curso_id=curso_id, turno=turno
        ).first()
        
        if existe:
            return jsonify({'info': 'Ese curso ya está asignado a ese preceptor en ese turno.'}), 400
        
        # 2. Crear nueva asignación
        bd.session.add(AsignacionPreceptor(
            preceptor_id=preceptor_id, curso_id=curso_id, turno=turno
        ))
        
        bd.session.commit()
        return jsonify({'success': 'Curso asignado al preceptor.'}), 200
        
    except (ValueError, KeyError):
        # Esto captura errores si los IDs no son números o no existen en el form
        bd.session.rollback()
        return jsonify({'error': 'Error de datos: ID de curso o preceptor inválido o faltante.'}), 400
    except Exception as e:
        # Esto captura otros errores de la BD (IntegrityError, etc.)
        bd.session.rollback()
        return jsonify({'error': f'Error fatal al guardar asignación: {str(e)}'}), 500

@aplicacion.route('/api/preceptores/<int:preceptor_id>/asignaciones')
@jefe_requerido
def api_preceptor_asignaciones(preceptor_id):
    """Devuelve el nombre del preceptor y sus cursos asignados."""
    preceptor = Preceptor.query.get_or_404(preceptor_id)
    asignaciones = AsignacionPreceptor.query.filter_by(preceptor_id=preceptor.id).all()
    
    cursos_asignados = []
    for a in asignaciones:
        cursos_asignados.append({
            'asignacion_id': a.id,
            'ciclo': a.curso.ciclo.nombre,
            'carrera': a.curso.carrera.nombre if a.curso.carrera else 'N/A',
            'curso': f"{a.curso.anio}º {a.curso.division}ª",
            'turno': a.turno
        })
    
    return jsonify({
        'preceptor_nombre': f"{preceptor.apellido}, {preceptor.nombre}",
        'asignaciones': cursos_asignados
    })

@aplicacion.route('/preceptores/desasignar/<int:asignacion_id>', methods=['POST'])
@jefe_requerido
def desasignar_preceptor(asignacion_id):
    """Elimina una asignación de curso de un preceptor."""
    try:
        asignacion = AsignacionPreceptor.query.get_or_404(asignacion_id)
        
        bd.session.delete(asignacion)
        bd.session.commit()
        return jsonify({'success': 'Asignación eliminada correctamente.'})
    
    except Exception as e:
        bd.session.rollback()
        return jsonify({'error': str(e)}), 500

# ============================================
# GESTIÓN DE PROFESORES
# ============================================

@aplicacion.route('/profesores/crear', methods=['POST'])
@jefe_requerido
def crear_profesor():
    datos = request.form
    dni = datos.get('dni').strip()
    
    if Profesor.query.filter_by(dni=dni).first():
        flash('Ya existe un profesor con ese DNI.', 'error')
        return redirect(url_for('dashboard'))
    
    profesor = Profesor(
        dni=dni,
        nombre=datos.get('nombre').strip(),
        apellido=datos.get('apellido').strip(),
        email=datos.get('email').strip(),
        materia_principal=datos.get('materia_principal', '').strip()
    )
    
    bd.session.add(profesor)
    bd.session.commit()
    flash('Profesor registrado.', 'success')
    return redirect(url_for('dashboard'))

@aplicacion.route('/profesores/update', methods=['POST'])
@jefe_requerido
def actualizar_profesor():
    """Actualiza los datos de un profesor."""
    profesor_id = request.form.get('id')
    profesor = Profesor.query.get_or_404(profesor_id)
    
    datos = request.form
    profesor.dni = datos.get('dni').strip()
    profesor.nombre = datos.get('nombre').strip()
    profesor.apellido = datos.get('apellido').strip()
    profesor.email = datos.get('email').strip()
    profesor.materia_principal = datos.get('materia_principal', '').strip()
    profesor.estado = datos.get('estado', 'Activo')
    
    try:
        bd.session.commit()
        return jsonify({'success': 'Profesor actualizado correctamente.'}), 200
    except Exception as e:
        bd.session.rollback()
        return jsonify({'error': str(e)}), 500

@aplicacion.route('/profesores/eliminar/<int:profesor_id>', methods=['POST'])
@jefe_requerido
def eliminar_profesor(profesor_id):
    """Elimina un profesor."""
    try:
        profesor = Profesor.query.get_or_404(profesor_id)
        
        bd.session.delete(profesor)
        bd.session.commit()
        return jsonify({'success': 'Profesor eliminado correctamente.'}), 200
    
    except Exception as e:
        bd.session.rollback()
        return jsonify({'error': str(e)}), 500

@aplicacion.route('/profesores/asignar', methods=['POST'])
@jefe_requerido
def asignar_profesor():
    profesor_id = int(request.form['profesor_id'])
    curso_id = int(request.form['curso_id'])
    materia = request.form.get('materia', '')
    
    existe = AsignacionProfesor.query.filter_by(
        profesor_id=profesor_id, curso_id=curso_id, materia=materia
    ).first()
    
    if not existe:
        bd.session.add(AsignacionProfesor(
            profesor_id=profesor_id, curso_id=curso_id, materia=materia
        ))
        bd.session.commit()
        flash('Curso asignado al profesor.', 'success')
    else:
        flash('Ese curso ya está asignado a ese profesor para esa materia.', 'info')
    
    return redirect(url_for('dashboard'))

@aplicacion.route('/profesores/desasignar/<int:asignacion_id>', methods=['POST'])
@jefe_requerido
def desasignar_profesor(asignacion_id):
    """Elimina una asignación de curso de un profesor."""
    try:
        asignacion = AsignacionProfesor.query.get_or_404(asignacion_id)
        
        bd.session.delete(asignacion)
        bd.session.commit()
        return jsonify({'success': 'Asignación de curso eliminada correctamente.'}), 200
    
    except Exception as e:
        bd.session.rollback()
        return jsonify({'error': str(e)}), 500

# ============================================
# TOMAR ASISTENCIA
# ============================================

@aplicacion.route('/asistencia/tomar', methods=['POST'])
@login_required
def tomar_asistencia():
    curso_id = int(request.form['curso_id'])
    fecha = request.form.get('date') or date.today().isoformat()
    
    # Verificar permisos
    if not current_user.es_jefe():
        asignados = [c.id for c in current_user.obtener_cursos_asignados()]
        if curso_id not in asignados:
            flash('No tienes permiso para tomar asistencia en este curso.', 'error')
            return redirect(url_for('dashboard'))
    
    for clave, valor in request.form.items():
        if clave.startswith('estado_'):
            alumno_id = int(clave.split('_', 1)[1])
            estado = valor
            con_uniforme = request.form.get(f'uniforme_{alumno_id}') == 'on'
            
            asistencia = Asistencia.query.filter_by(alumno_id=alumno_id, fecha=fecha).first()
            if not asistencia:
                asistencia = Asistencia(alumno_id=alumno_id, fecha=fecha)
            
            asistencia.estado = estado
            asistencia.con_uniforme = con_uniforme
            asistencia.tomada_por = current_user.id
            asistencia.tipo_registro = current_user.rol
            bd.session.add(asistencia)
    
    bd.session.commit()
    flash('Asistencia guardada correctamente.', 'success')
    return redirect(url_for('dashboard'))

@aplicacion.route('/asistencia/listar')
@login_required
def listar_asistencia():
    curso_id = request.args.get('curso_id', type=int)
    fecha = request.args.get('fecha') or date.today().isoformat()
    
    # Verificar permisos
    if not current_user.es_jefe():
        asignados = [c.id for c in current_user.obtener_cursos_asignados()]
        if curso_id not in asignados:
            return jsonify({'error': 'No tienes acceso a este curso'}), 403
    
    alumnos = Alumno.query.filter_by(curso_id=curso_id).order_by(Alumno.apellido, Alumno.nombre).all()
    previas = {a.alumno_id: a for a in Asistencia.query.filter_by(fecha=fecha).all()}
    
    salida = []
    for alumno in alumnos:
        asist = previas.get(alumno.id)
        salida.append({
            'id': alumno.id,
            'etiqueta': f"{alumno.apellido}, {alumno.nombre}",
            'estado': asist.estado if asist else 'Presente',
            'uniforme': bool(asist.con_uniforme) if asist else False
        })
    
    return jsonify(salida)

# ============================================
# HISTORIAL
# ============================================

@aplicacion.route('/asistencia/historial')
@login_required
def historial_asistencia():
    dni = request.args.get('dni')
    if not dni:
        return jsonify({'error': 'DNI requerido'}), 400
    
    alumno = Alumno.query.filter_by(dni=dni).first()
    if not alumno:
        return jsonify({'error': 'No existe alumno con ese DNI.'}), 404
    
    # Verificar permisos
    if not current_user.es_jefe():
        asignados = [c.id for c in current_user.obtener_cursos_asignados()]
        if alumno.curso_id not in asignados:
            return jsonify({'error': 'No tienes acceso a este alumno'}), 403
    
    mes = request.args.get('mes', type=int)
    anio = request.args.get('anio', type=int)
    consulta = Asistencia.query.filter_by(alumno_id=alumno.id)
    
    if anio:
        consulta = consulta.filter(bd.extract('year', Asistencia.fecha)==anio)
    if mes:
        consulta = consulta.filter(bd.extract('month', Asistencia.fecha)==mes)
    
    asistencias = consulta.order_by(Asistencia.fecha.desc()).all()
    total_faltas = sum(1 for a in asistencias if a.estado == 'Ausente')
    total_uniforme = sum(1 for a in asistencias if a.con_uniforme)
    
    detalle = []
    for a in asistencias:
        tomada_por_nombre = "Sistema" # Un valor por defecto

        # 'usuario_registro' es la relación que definiste en models.py
        if a.usuario_registro:
            tomada_por_nombre = a.usuario_registro.nombre_usuario

        detalle.append({
            'fecha': a.fecha.isoformat(),
            'estado': a.estado,
            'uniforme': 'Sí' if a.con_uniforme else 'No',
            'tomada_por': tomada_por_nombre,  # <-- Dato nuevo
            'rol': a.tipo_registro          # <-- Dato nuevo
        })
    
    return jsonify({
        'alumno': {
            'dni': alumno.dni,
            'nombre': alumno.nombre,
            'apellido': alumno.apellido,
            'curso': f"{alumno.curso.anio}º {alumno.curso.division}ª",
        },
        'totales': {
            'faltas': total_faltas,
            'uniforme_si': total_uniforme
        },
        'detalle': detalle,
        'porcentaje': round((sum(1 for a in asistencias if a.estado in ['Presente','Tardanza'])/len(asistencias))*100,2) if len(asistencias)>0 else None
    })

# ============================================
# ALERTAS
# ============================================

@aplicacion.route('/alertas')
@login_required
def alertas():
    # 1. Obtener IDs de alumnos de cursos asignados
    if current_user.es_jefe():
        # Jefe ve todos los alumnos
        alumnos_asignados = Alumno.query.all()
        alumnos_ids = [a.id for a in alumnos_asignados]
    else:
        # Preceptor o Profesor ve solo los suyos
        cursos_asignados_ids = [c.id for c in current_user.obtener_cursos_asignados()]
        alumnos_asignados = Alumno.query.filter(Alumno.curso_id.in_(cursos_asignados_ids)).all()
        alumnos_ids = [a.id for a in alumnos_asignados]

    if not alumnos_ids:
        return jsonify({'alertas_graves': [], 'top_riesgo': [], 'top_mejores': []})

    # 2. Obtener conteo de faltas (Ausente) para esos alumnos
    # Usamos un query más eficiente para agrupar y contar
    conteo_faltas_query = bd.session.query(
        Asistencia.alumno_id,
        bd.func.count(Asistencia.id).label('total_faltas')
    ).filter(
        Asistencia.alumno_id.in_(alumnos_ids),
        Asistencia.estado == 'Ausente'
    ).group_by(Asistencia.alumno_id).subquery()

    # 3. Vincular conteo con datos del alumno
    alumnos_con_faltas = bd.session.query(
        Alumno,
        conteo_faltas_query.c.total_faltas
    ).outerjoin(
        conteo_faltas_query, Alumno.id == conteo_faltas_query.c.alumno_id
    ).filter(
        Alumno.id.in_(alumnos_ids)
    ).all()

    # 4. Procesar y clasificar
    lista_completa = []
    for alumno, faltas in alumnos_con_faltas:
        faltas_count = faltas or 0 # Si no tiene faltas (None), lo convertimos a 0
        lista_completa.append({
            'id': alumno.id,
            'nombre': alumno.nombre,
            'apellido': alumno.apellido,
            'curso': f"{alumno.curso.anio}º {alumno.curso.division}ª",
            'dni': alumno.dni,
            'faltas': faltas_count
        })

    # 5. Ordenar y filtrar
    
    # Alertas Graves (>= 25 faltas)
    alertas_graves = sorted(
        [a for a in lista_completa if a['faltas'] >= 25],
        key=lambda x: x['faltas'],
        reverse=True
    )

    # Top 5 Riesgo (10 a 24 faltas)
    top_riesgo = sorted(
        [a for a in lista_completa if 10 <= a['faltas'] < 25],
        key=lambda x: x['faltas'],
        reverse=True
    )[:5]

    # Top 5 Mejores (0 a 5 faltas)
    top_mejores = sorted(
        [a for a in lista_completa if a['faltas'] <= 5],
        key=lambda x: x['faltas']
    )[:5]
    
    return jsonify({
        'alertas_graves': alertas_graves,
        'top_riesgo': top_riesgo,
        'top_mejores': top_mejores
    })

if __name__ == '__main__':
    aplicacion.run(debug=True)
