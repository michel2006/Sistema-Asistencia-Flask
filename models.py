# modelos.py - Modelos de la Base de Datos en Español

from datetime import date
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

bd = SQLAlchemy()

# ============================================
# TABLAS DE CATÁLOGO
# ============================================

class Ciclo(bd.Model):
    __tablename__ = "ciclos"
    id = bd.Column(bd.Integer, primary_key=True)
    nombre = bd.Column(bd.String(50), unique=True, nullable=False)
    descripcion = bd.Column(bd.Text)
    activo = bd.Column(bd.Boolean, default=True)
    fecha_creacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())

class Carrera(bd.Model):
    __tablename__ = "carreras"
    id = bd.Column(bd.Integer, primary_key=True)
    nombre = bd.Column(bd.String(150), unique=True, nullable=False)
    tiene_dos_divisiones = bd.Column(bd.Boolean, default=False)
    activo = bd.Column(bd.Boolean, default=True)
    fecha_creacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())

class Curso(bd.Model):
    __tablename__ = "cursos"
    id = bd.Column(bd.Integer, primary_key=True)
    ciclo_id = bd.Column(bd.Integer, bd.ForeignKey('ciclos.id'), nullable=False)
    carrera_id = bd.Column(bd.Integer, bd.ForeignKey('carreras.id'), nullable=True)
    anio = bd.Column(bd.Integer, nullable=False)
    division = bd.Column(bd.Integer, nullable=False)
    aula = bd.Column(bd.String(20))
    capacidad_maxima = bd.Column(bd.Integer, default=30)
    activo = bd.Column(bd.Boolean, default=True)
    fecha_creacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())

    ciclo = bd.relationship('Ciclo')
    carrera = bd.relationship('Carrera')

    __table_args__ = (
        bd.UniqueConstraint('ciclo_id', 'carrera_id', 'anio', 'division', name='uq_curso_unico'),
    )

# ============================================
# USUARIOS Y ROLES
# ============================================

class Usuario(UserMixin, bd.Model):
    __tablename__ = "usuarios"
    id = bd.Column(bd.Integer, primary_key=True)
    nombre_usuario = bd.Column(bd.String(80), unique=True, nullable=False)
    email = bd.Column(bd.String(120), unique=True, nullable=False)
    contrasenia_hash = bd.Column(bd.String(255), nullable=False)
    rol = bd.Column(bd.String(25), default="preceptor", nullable=False)
    preceptor_id = bd.Column(bd.Integer, bd.ForeignKey('preceptores.id'), nullable=True)
    profesor_id = bd.Column(bd.Integer, bd.ForeignKey('profesores.id'), nullable=True)
    activo = bd.Column(bd.Boolean, default=True)
    ultimo_acceso = bd.Column(bd.DateTime, nullable=True)
    fecha_creacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())

    preceptor = bd.relationship('Preceptor', backref='cuenta_usuario', uselist=False)
    profesor = bd.relationship('Profesor', backref='cuenta_usuario', uselist=False)

    def establecer_contrasenia(self, contrasenia: str):
        self.contrasenia_hash = generate_password_hash(contrasenia)

    def verificar_contrasenia(self, contrasenia: str) -> bool:
        return check_password_hash(self.contrasenia_hash, contrasenia)

    def es_jefe(self):
        return self.rol == "jefe_preceptores"

    def es_preceptor(self):
        return self.rol == "preceptor"

    def es_profesor(self):
        return self.rol == "profesor"

    def obtener_cursos_asignados(self):
        """Retorna los cursos asignados según el rol"""
        if self.es_jefe():
            return Curso.query.all()
        elif self.es_preceptor() and self.preceptor:
            return [a.curso for a in self.preceptor.asignaciones]
        elif self.es_profesor() and self.profesor:
            return [a.curso for a in self.profesor.asignaciones]
        return []

# ============================================
# PERSONAL DOCENTE
# ============================================

class Preceptor(bd.Model):
    __tablename__ = "preceptores"
    id = bd.Column(bd.Integer, primary_key=True)
    dni = bd.Column(bd.String(20), unique=True, nullable=False)
    nombre = bd.Column(bd.String(120), nullable=False)
    apellido = bd.Column(bd.String(120), nullable=False)
    fecha_nacimiento = bd.Column(bd.Date, nullable=True)
    telefono = bd.Column(bd.String(50))
    email = bd.Column(bd.String(120))
    direccion = bd.Column(bd.Text)
    turno_maniana = bd.Column(bd.Boolean, default=False)
    turno_tarde = bd.Column(bd.Boolean, default=False)
    estado = bd.Column(bd.String(20), default='Activo')
    fecha_ingreso = bd.Column(bd.Date)
    observaciones = bd.Column(bd.Text)
    fecha_creacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())

class Profesor(bd.Model):
    __tablename__ = "profesores"
    id = bd.Column(bd.Integer, primary_key=True)
    dni = bd.Column(bd.String(20), unique=True, nullable=False)
    nombre = bd.Column(bd.String(120), nullable=False)
    apellido = bd.Column(bd.String(120), nullable=False)
    fecha_nacimiento = bd.Column(bd.Date, nullable=True)
    telefono = bd.Column(bd.String(50))
    email = bd.Column(bd.String(120), nullable=False)
    direccion = bd.Column(bd.Text)
    titulo = bd.Column(bd.String(150))
    materia_principal = bd.Column(bd.String(120))
    estado = bd.Column(bd.String(20), default='Activo')
    fecha_ingreso = bd.Column(bd.Date)
    observaciones = bd.Column(bd.Text)
    fecha_creacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())

# ============================================
# ASIGNACIONES
# ============================================

class AsignacionPreceptor(bd.Model):
    __tablename__ = "asignaciones_preceptores"
    id = bd.Column(bd.Integer, primary_key=True)
    preceptor_id = bd.Column(bd.Integer, bd.ForeignKey('preceptores.id'), nullable=False)
    curso_id = bd.Column(bd.Integer, bd.ForeignKey('cursos.id'), nullable=False)
    turno = bd.Column(bd.String(10), nullable=False)
    fecha_asignacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())
    activo = bd.Column(bd.Boolean, default=True)

    preceptor = bd.relationship('Preceptor', backref='asignaciones')
    curso = bd.relationship('Curso', backref='asignaciones_preceptores')

    __table_args__ = (
        bd.UniqueConstraint('preceptor_id', 'curso_id', 'turno', name='uq_prec_curso_turno'),
    )

class AsignacionProfesor(bd.Model):
    __tablename__ = "asignaciones_profesores"
    id = bd.Column(bd.Integer, primary_key=True)
    profesor_id = bd.Column(bd.Integer, bd.ForeignKey('profesores.id'), nullable=False)
    curso_id = bd.Column(bd.Integer, bd.ForeignKey('cursos.id'), nullable=False)
    materia = bd.Column(bd.String(120))
    fecha_asignacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())
    activo = bd.Column(bd.Boolean, default=True)

    profesor = bd.relationship('Profesor', backref='asignaciones')
    curso = bd.relationship('Curso', backref='asignaciones_profesores')

    __table_args__ = (
        bd.UniqueConstraint('profesor_id', 'curso_id', 'materia', name='uq_prof_curso_materia'),
    )

# ============================================
# ALUMNOS
# ============================================

class Alumno(bd.Model):
    __tablename__ = "alumnos"
    id = bd.Column(bd.Integer, primary_key=True)
    dni = bd.Column(bd.String(20), unique=True, nullable=False)
    nombre = bd.Column(bd.String(120), nullable=False)
    apellido = bd.Column(bd.String(120), nullable=False)
    fecha_nacimiento = bd.Column(bd.Date, nullable=True)
    telefono = bd.Column(bd.String(50))
    email = bd.Column(bd.String(120))
    direccion = bd.Column(bd.Text)
    nombre_tutor = bd.Column(bd.String(200))
    telefono_tutor = bd.Column(bd.String(50))
    ciclo_id = bd.Column(bd.Integer, bd.ForeignKey('ciclos.id'), nullable=False)
    carrera_id = bd.Column(bd.Integer, bd.ForeignKey('carreras.id'), nullable=True)
    curso_id = bd.Column(bd.Integer, bd.ForeignKey('cursos.id'), nullable=False)
    turno = bd.Column(bd.String(10), nullable=False)
    preceptor_id = bd.Column(bd.Integer, bd.ForeignKey('preceptores.id'), nullable=True)
    estado = bd.Column(bd.String(20), default='Activo')
    fecha_inscripcion = bd.Column(bd.Date, default=date.today)
    observaciones = bd.Column(bd.Text)
    foto_url = bd.Column(bd.String(255))
    fecha_creacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp())
    fecha_actualizacion = bd.Column(bd.DateTime, default=bd.func.current_timestamp(), onupdate=bd.func.current_timestamp())

    ciclo = bd.relationship('Ciclo')
    carrera = bd.relationship('Carrera')
    curso = bd.relationship('Curso')
    preceptor = bd.relationship('Preceptor')

# ============================================
# ASISTENCIAS
# ============================================

class Asistencia(bd.Model):
    __tablename__ = "asistencias"
    id = bd.Column(bd.Integer, primary_key=True)
    alumno_id = bd.Column(bd.Integer, bd.ForeignKey('alumnos.id'), nullable=False)
    fecha = bd.Column(bd.Date, default=date.today, nullable=False)
    estado = bd.Column(bd.String(15), nullable=False)
    con_uniforme = bd.Column(bd.Boolean, default=False)
    observaciones = bd.Column(bd.Text)
    tomada_por = bd.Column(bd.Integer, bd.ForeignKey('usuarios.id'), nullable=True)
    tipo_registro = bd.Column(bd.String(20))
    fecha_registro = bd.Column(bd.DateTime, default=bd.func.current_timestamp())

    alumno = bd.relationship('Alumno', backref='asistencias')
    usuario_registro = bd.relationship('Usuario')

    __table_args__ = (
        bd.UniqueConstraint('alumno_id', 'fecha', name='uq_asistencia_alumno_fecha'),
    )

# ============================================
# FUNCIONES AUXILIARES
# ============================================

def inicializar_datos_base():
    """Inicializa los datos base si no existen"""
    
    # Verificar y crear ciclos
    if Ciclo.query.count() == 0:
        bd.session.add_all([
            Ciclo(nombre="Ciclo Básico", descripcion="Primero y segundo año"),
            Ciclo(nombre="Ciclo Superior", descripcion="De tercero a sexto año")
        ])
        bd.session.commit()
        print("✅ Ciclos creados")

    # Verificar y crear carreras
    if Carrera.query.count() == 0:
        carreras = [
            Carrera(nombre="Técnico en Informática Profesional y Personal", tiene_dos_divisiones=True),
            Carrera(nombre="Maestro Mayor de Obras", tiene_dos_divisiones=True),
            Carrera(nombre="Técnico Químico", tiene_dos_divisiones=False),
            Carrera(nombre="Técnico Electromecánico", tiene_dos_divisiones=False)
        ]
        bd.session.add_all(carreras)
        bd.session.commit()
        print("✅ Carreras creadas")

    # Verificar y crear cursos
    if Curso.query.count() == 0:
        ciclo_basico = Ciclo.query.filter_by(nombre="Ciclo Básico").first()
        ciclo_superior = Ciclo.query.filter_by(nombre="Ciclo Superior").first()

        cursos = []

        # CICLO BÁSICO: 1º y 2º, divisiones 1-8
        for anio in [1, 2]:
            for division in range(1, 9):
                cursos.append(Curso(ciclo_id=ciclo_basico.id, carrera_id=None, anio=anio, division=division))

        # CICLO SUPERIOR
        carreras_dict = {c.nombre: c for c in Carrera.query.all()}

        # Informática y MMO: 3º a 6º, 2 divisiones
        for carrera_nombre in ["Técnico en Informática Profesional y Personal", "Maestro Mayor de Obras"]:
            carrera = carreras_dict[carrera_nombre]
            for anio in range(3, 7):
                for division in [1, 2]:
                    cursos.append(Curso(ciclo_id=ciclo_superior.id, carrera_id=carrera.id, anio=anio, division=division))

        # Química: 3º a 6º, 1 división
        carrera_quimica = carreras_dict["Técnico Químico"]
        for anio in range(3, 7):
            cursos.append(Curso(ciclo_id=ciclo_superior.id, carrera_id=carrera_quimica.id, anio=anio, division=1))

        # Electromecánica: 3º a 6º, 1 división
        carrera_electro = carreras_dict["Técnico Electromecánico"]
        for anio in range(3, 7):
            cursos.append(Curso(ciclo_id=ciclo_superior.id, carrera_id=carrera_electro.id, anio=anio, division=1))

        bd.session.add_all(cursos)
        bd.session.commit()
        print(f"✅ {len(cursos)} cursos creados")

    """#Crear usuario jefe si no existe
    if not Usuario.query.filter_by(rol='jefe_preceptores').first():
        jefe = Usuario(
            nombre_usuario='jefe',
            email='jefe@escuela.edu.ar',
            rol='jefe_preceptores',
            activo=True
        )
        jefe.establecer_contrasenia('jefe123')
        bd.session.add(jefe)
        bd.session.commit()
        print("✅ Usuario jefe creado (email: jefe@escuela.edu.ar, contraseña: jefe123)")"""

    # Crear un nuevo usuario admin si no existe (para pruebas o alternativa)
    if not Usuario.query.filter_by(email='admin@escuela.edu.ar').first():
        admin_user = Usuario(
            nombre_usuario='admin', # Nombre de usuario interno, el login es por email
            email='admin@escuela.edu.ar',
            rol='jefe_preceptores',
            activo=True
        )
        admin_user.establecer_contrasenia('admin123')
        bd.session.add(admin_user)
        bd.session.commit()
        print("✅ Nuevo usuario administrador 'admin' creado (email: admin@escuela.edu.ar, contraseña: admin123)")