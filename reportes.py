# reportes.py - Sistema de Generación de Reportes PDF

from flask import make_response, send_file, request, jsonify, Blueprint
from io import BytesIO
from datetime import datetime, timedelta
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Backend sin GUI
from models import bd, Alumno, Asistencia, Curso, Ciclo, Carrera 
from flask_login import login_required, current_user
from functools import wraps

# Definir el Blueprint para su integración en main.py
reporte_bp = Blueprint('reportes', __name__)

# ============================================
# DECORADORES DE ROLES (Necesarios para que el Blueprint funcione)
# ============================================

def jefe_requerido(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.rol != 'jefe_preceptores':
            return jsonify({'error': 'Permiso denegado'}), 403
        return f(*args, **kwargs)
    return decorated_function

def jefe_o_preceptor(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.rol not in ('jefe_preceptores', 'preceptor'):
            return jsonify({'error': 'Permiso denegado'}), 403
        return f(*args, **kwargs)
    return decorated_function

# ============================================
# CLASE PRINCIPAL DE REPORTE (COMPLETA)
# ============================================

class ReportePDF:
    def __init__(self):
        self.estilos = getSampleStyleSheet()
        self._crear_estilos_personalizados()
    
    def _crear_estilos_personalizados(self):
        # Título principal
        self.estilos.add(ParagraphStyle(
            name='TituloPrincipal',
            parent=self.estilos['Title'],
            fontSize=24,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        # Subtítulo
        self.estilos.add(ParagraphStyle(
            name='Subtitulo',
            parent=self.estilos['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#764ba2'),
            spaceAfter=12,
            spaceBefore=12
        ))
        
        # Información
        self.estilos.add(ParagraphStyle(
            name='Informacion',
            parent=self.estilos['Normal'],
            fontSize=10,
            textColor=colors.grey,
            alignment=TA_RIGHT
        ))
    
    def _crear_encabezado(self, canvas, doc):
        """Encabezado para todas las páginas"""
        canvas.saveState()
        canvas.setFont('Helvetica-Bold', 16)
        canvas.setFillColor(colors.HexColor('#667eea'))
        canvas.drawString(50, 750, "Sistema de Asistencia Escolar")
        canvas.setFont('Helvetica', 10)
        canvas.setFillColor(colors.grey)
        canvas.drawString(50, 735, f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        canvas.line(50, 725, 550, 725)
        canvas.restoreState()
    
    def _crear_pie(self, canvas, doc):
        """Pie de página"""
        canvas.saveState()
        canvas.setFont('Helvetica', 9)
        canvas.setFillColor(colors.grey)
        canvas.drawString(50, 30, "Sistema de Gestión Educativa")
        canvas.drawRightString(550, 30, f"Página {doc.page}")
        canvas.restoreState()
    
    def generar_historial_alumno(self, student_dni, mes=None, anio=None):
        """Genera reporte PDF del historial de un alumno"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=80, bottomMargin=50)
        elements = []
        
        # Buscar alumno
        student = Alumno.query.filter_by(dni=student_dni).first()
        if not student:
            return None
        
        # Título
        titulo = Paragraph(f"Reporte de Asistencia", self.estilos['TituloPrincipal'])
        elements.append(titulo)
        elements.append(Spacer(1, 20))
        
        # Información del alumno
        info_alumno = [
            ['<b>Alumno:</b>', f"{student.apellido}, {student.nombre}"],
            ['<b>DNI:</b>', student.dni],
            # Nota: Los campos course y career son relaciones, se acceden vía objeto.
            ['<b>Curso:</b>', f"{student.curso.anio}º {student.curso.division}ª"],
            ['<b>Turno:</b>', student.turno],
        ]
        
        if student.carrera:
            info_alumno.append(['<b>Carrera:</b>', student.carrera.nombre])
        
        tabla_info = Table(info_alumno, colWidths=[2*inch, 4*inch])
        tabla_info.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f5f7fa')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        
        elements.append(tabla_info)
        elements.append(Spacer(1, 30))
        
        # Consultar asistencias
        query = Asistencia.query.filter_by(alumno_id=student.id)
        if anio:
            query = query.filter(bd.extract('year', Asistencia.fecha) == anio)
        if mes:
            query = query.filter(bd.extract('month', Asistencia.fecha) == mes)
        
        asistencias = query.order_by(Asistencia.fecha.desc()).all()
        
        # Estadísticas
        total_registros = len(asistencias)
        total_presente = sum(1 for a in asistencias if a.estado == 'Presente')
        total_ausente = sum(1 for a in asistencias if a.estado == 'Ausente')
        total_tardanza = sum(1 for a in asistencias if a.estado == 'Tardanza')
        total_uniforme = sum(1 for a in asistencias if a.con_uniforme)
        
        porcentaje_asistencia = round((total_presente + total_tardanza) / total_registros * 100, 2) if total_registros > 0 else 0
        
        # Resumen estadístico
        subtitulo = Paragraph("Resumen Estadístico", self.estilos['Subtitulo'])
        elements.append(subtitulo)
        
        stats_data = [
            ['Métrica', 'Cantidad', 'Porcentaje'],
            ['Días Registrados', str(total_registros), '100%'],
            ['Presente', str(total_presente), f"{round(total_presente/total_registros*100, 1) if total_registros > 0 else 0}%"],
            ['Ausente', str(total_ausente), f"{round(total_ausente/total_registros*100, 1) if total_registros > 0 else 0}%"],
            ['Tardanza', str(total_tardanza), f"{round(total_tardanza/total_registros*100, 1) if total_registros > 0 else 0}%"],
            ['Con Uniforme', str(total_uniforme), f"{round(total_uniforme/total_registros*100, 1) if total_registros > 0 else 0}%"],
            ['<b>Asistencia Total</b>', '', f"<b>{porcentaje_asistencia}%</b>"],
        ]
        
        tabla_stats = Table(stats_data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
        tabla_stats.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f5f7fa')),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        
        elements.append(tabla_stats)
        elements.append(Spacer(1, 30))
        
        # Gráfico de asistencia
        if total_registros > 0:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
            
            # Gráfico de torta - Distribución
            sizes = [total_presente, total_ausente, total_tardanza]
            labels = ['Presente', 'Ausente', 'Tardanza']
            colors_chart = ['#4CAF50', '#f44336', '#ff9800']
            ax1.pie(sizes, labels=labels, colors=colors_chart, autopct='%1.1f%%', startangle=90)
            ax1.set_title('Distribución de Asistencia')
            
            # Gráfico de barras
            categorias = ['Presente', 'Ausente', 'Tardanza', 'Con Uniforme']
            valores = [total_presente, total_ausente, total_tardanza, total_uniforme]
            ax2.bar(categorias, valores, color=['#4CAF50', '#f44336', '#ff9800', '#2196F3'])
            ax2.set_ylabel('Cantidad')
            ax2.set_title('Resumen por Categoría')
            ax2.tick_params(axis='x', rotation=45)
            
            plt.tight_layout()
            
            # Guardar gráfico
            img_buffer = BytesIO()
            plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
            img_buffer.seek(0)
            plt.close()
            
            img = Image(img_buffer, width=6*inch, height=2.4*inch)
            elements.append(img)
            elements.append(Spacer(1, 20))
        
        # Detalle de asistencias
        if asistencias:
            subtitulo2 = Paragraph("Detalle de Asistencias", self.estilos['Subtitulo'])
            elements.append(subtitulo2)
            
            # Preparar datos para la tabla
            detalle_data = [['Fecha', 'Estado', 'Uniforme']]
            
            for a in asistencias[:50]:  # Limitar a 50 registros más recientes
                fecha_str = a.fecha.strftime('%d/%m/%Y')
                estado = a.estado
                uniforme = 'Sí' if a.con_uniforme else 'No'
                
                # Color según estado
                detalle_data.append([fecha_str, estado, uniforme])
            
            tabla_detalle = Table(detalle_data, colWidths=[2*inch, 2*inch, 2*inch])
            
            # Estilos base
            table_style = [
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ]
            
            # Colorear filas según estado
            for i, a in enumerate(asistencias[:50], 1):
                if a.estado == 'Presente':
                    table_style.append(('BACKGROUND', (1, i), (1, i), colors.HexColor('#e8f5e9')))
                elif a.estado == 'Ausente':
                    table_style.append(('BACKGROUND', (1, i), (1, i), colors.HexColor('#ffebee')))
                elif a.estado == 'Tardanza':
                    table_style.append(('BACKGROUND', (1, i), (1, i), colors.HexColor('#fff3e0')))
            
            tabla_detalle.setStyle(TableStyle(table_style))
            elements.append(tabla_detalle)
            
            if len(asistencias) > 50:
                nota = Paragraph(
                    f"<i>Nota: Se muestran los 50 registros más recientes de {total_registros} totales.</i>",
                    self.estilos['Normal']
                )
                elements.append(Spacer(1, 10))
                elements.append(nota)
        
        # Construir PDF
        doc.build(
            elements,
            onFirstPage=self._crear_encabezado,
            onLaterPages=self._crear_encabezado
        )
        
        buffer.seek(0)
        return buffer
    
    def generar_reporte_mensual(self, mes, anio):
        """Genera reporte mensual completo"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=80, bottomMargin=50)
        elements = []
        
        # Título
        titulo = Paragraph(
            f"Reporte Mensual de Asistencia<br/>{mes}/{anio}",
            self.estilos['TituloPrincipal']
        )
        elements.append(titulo)
        elements.append(Spacer(1, 30))
        
        # Consultar todas las asistencias del mes
        asistencias = Asistencia.query.filter(
            bd.extract('month', Asistencia.fecha) == mes,
            bd.extract('year', Asistencia.fecha) == anio
        ).all()
        
        # Estadísticas generales
        total_registros = len(asistencias)
        total_presente = sum(1 for a in asistencias if a.estado == 'Presente')
        total_ausente = sum(1 for a in asistencias if a.estado == 'Ausente')
        total_tardanza = sum(1 for a in asistencias if a.estado == 'Tardanza')
        
        # Resumen general
        subtitulo = Paragraph("Resumen General", self.estilos['Subtitulo'])
        elements.append(subtitulo)
        
        stats_generales = [
            ['Métrica', 'Valor'],
            ['Total de Registros', str(total_registros)],
            ['Estudiantes Únicos', str(len(set(a.alumno_id for a in asistencias)))],
            ['Asistencia Promedio', f"{round((total_presente + total_tardanza)/total_registros*100, 2) if total_registros > 0 else 0}%"],
            ['Total Presente', str(total_presente)],
            ['Total Ausente', str(total_ausente)],
            ['Total Tardanzas', str(total_tardanza)],
        ]
        
        tabla_general = Table(stats_generales, colWidths=[3*inch, 3*inch])
        tabla_general.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ]))
        
        elements.append(tabla_general)
        elements.append(Spacer(1, 30))
        
        # Estadísticas por curso
        subtitulo2 = Paragraph("Estadísticas por Curso", self.estilos['Subtitulo'])
        elements.append(subtitulo2)
        
        # Agrupar por curso
        cursos_stats = {}
        for a in asistencias:
            # Nota: usamos a.alumno.curso_id, que es la relación definida en models.py
            course_id = a.alumno.curso_id 
            if course_id not in cursos_stats:
                cursos_stats[course_id] = {
                    'curso': f"{a.alumno.curso.anio}º {a.alumno.curso.division}ª",
                    'presente': 0,
                    'ausente': 0,
                    'tardanza': 0,
                    'total': 0
                }
            
            cursos_stats[course_id]['total'] += 1
            if a.estado == 'Presente':
                cursos_stats[course_id]['presente'] += 1
            elif a.estado == 'Ausente':
                cursos_stats[course_id]['ausente'] += 1
            elif a.estado == 'Tardanza':
                cursos_stats[course_id]['tardanza'] += 1
        
        # Crear tabla de cursos
        cursos_data = [['Curso', 'Total', 'Presente', 'Ausente', 'Tardanza', '% Asistencia']]
        
        for stats in sorted(cursos_stats.values(), key=lambda x: x['curso']):
            porcentaje = round((stats['presente'] + stats['tardanza']) / stats['total'] * 100, 1) if stats['total'] > 0 else 0
            cursos_data.append([
                stats['curso'],
                str(stats['total']),
                str(stats['presente']),
                str(stats['ausente']),
                str(stats['tardanza']),
                f"{porcentaje}%"
            ])
        
        tabla_cursos = Table(cursos_data, colWidths=[1.2*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.9*inch, 1.2*inch])
        tabla_cursos.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ]))
        
        elements.append(tabla_cursos)
        
        # Construir PDF
        doc.build(
            elements,
            onFirstPage=self._crear_encabezado,
            onLaterPages=self._crear_encabezado
        )
        
        buffer.seek(0)
        return buffer
    
    def generar_reporte_alertas(self):
        """Genera reporte de alumnos con 25+ faltas"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=80, bottomMargin=50)
        elements = []
        
        # Título
        titulo = Paragraph("Reporte de Alertas de Asistencia", self.estilos['TituloPrincipal'])
        elements.append(titulo)
        
        subtitulo = Paragraph(
            f"Alumnos con 25 o más faltas<br/>Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            self.estilos['Subtitulo']
        )
        elements.append(subtitulo)
        elements.append(Spacer(1, 30))
        
        # Consultar alumnos con muchas faltas
        alumnos = Alumno.query.all()
        alertas = []
        
        for student in alumnos:
            faltas = Asistencia.query.filter_by(
                alumno_id=student.id,
                estado='Ausente'
            ).count()
            
            if faltas >= 25:
                total_registros = Asistencia.query.filter_by(alumno_id=student.id).count()
                porcentaje_asistencia = round((total_registros - faltas) / total_registros * 100, 1) if total_registros > 0 else 0
                
                alertas.append({
                    'dni': student.dni,
                    'nombre': f"{student.apellido}, {student.nombre}",
                    # Nota: La relación de curso es via objeto: student.curso
                    'curso': f"{student.curso.anio}º {student.curso.division}ª",
                    'turno': student.turno,
                    'faltas': faltas,
                    'asistencia': porcentaje_asistencia
                })
        
        # Ordenar por número de faltas
        alertas.sort(key=lambda x: x['faltas'], reverse=True)
        
        if not alertas:
            mensaje = Paragraph(
                "✅ <b>¡Excelente!</b> No hay alumnos con 25 o más faltas.",
                self.estilos['Normal']
            )
            elements.append(mensaje)
        else:
            # Tabla de alertas
            alertas_data = [['DNI', 'Alumno', 'Curso', 'Turno', 'Faltas', '% Asistencia']]
            
            for a in alertas:
                alertas_data.append([
                    a['dni'],
                    a['nombre'],
                    a['curso'],
                    a['turno'],
                    str(a['faltas']),
                    f"{a['asistencia']}%"
                ])
            
            tabla_alertas = Table(alertas_data, colWidths=[1*inch, 2*inch, 1*inch, 0.8*inch, 0.8*inch, 1*inch])
            tabla_alertas.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f44336')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ffebee')),
            ]))
            
            elements.append(tabla_alertas)
            
            # Resumen
            elements.append(Spacer(1, 30))
            resumen = Paragraph(
                f"<b>Total de alumnos en alerta:</b> {len(alertas)}",
                self.estilos['Heading3']
            )
            elements.append(resumen)
        
        # Construir PDF
        doc.build(
            elements,
            onFirstPage=self._crear_encabezado,
            onLaterPages=self._crear_encabezado
        )
        
        buffer.seek(0)
        return buffer

# ============================================
# RUTAS FLASK EN EL BLUEPRINT
# ============================================

@reporte_bp.route('/historial/<dni>')
@login_required
def reporte_historial(dni):
    """Genera y descarga reporte PDF de historial"""
    mes = request.args.get('mes', type=int)
    anio = request.args.get('anio', type=int)
    
    # Lógica de verificación de permisos completa (usando current_user)
    if not current_user.es_jefe():
        student = Alumno.query.filter_by(dni=dni).first()
        if student:
            assigned = [c.id for c in current_user.obtener_cursos_asignados()]
            if student.curso_id not in assigned:
                # Retorna un error 403 en lugar de redirigir, ya que es un Blueprint
                return "Permiso denegado para ver este reporte", 403
    
    reporte = ReportePDF()
    pdf_buffer = reporte.generar_historial_alumno(dni, mes, anio)
    
    if not pdf_buffer:
        return "Alumno no encontrado o error en la generación.", 404
    
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'historial_{dni}_{datetime.now().strftime("%Y%m%d")}.pdf'
    )

@reporte_bp.route('/mensual')
@jefe_requerido
def reporte_mensual():
    """Genera reporte mensual completo"""
    mes = request.args.get('mes', datetime.now().month, type=int)
    anio = request.args.get('anio', datetime.now().year, type=int)
    
    reporte = ReportePDF()
    pdf_buffer = reporte.generar_reporte_mensual(mes, anio)
    
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'reporte_mensual_{mes}_{anio}.pdf'
    )

@reporte_bp.route('/alertas')
@jefe_o_preceptor
def reporte_alertas():
    """Genera reporte de alertas"""
    reporte = ReportePDF()
    pdf_buffer = reporte.generar_reporte_alertas()
    
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'reporte_alertas_{datetime.now().strftime("%Y%m%d")}.pdf'
    )

# ============================================
# API para estadísticas (para gráficos)
# ============================================

@reporte_bp.route('/api/estadisticas')
@login_required
def api_estadisticas():
    """Retorna estadísticas para los gráficos"""
    # Definir rango de fechas (último mes)
    fecha_fin = datetime.now().date()
    fecha_inicio = fecha_fin - timedelta(days=30)
    
    # Consultar asistencias del período
    asistencias = Asistencia.query.filter(
        Asistencia.fecha >= fecha_inicio,
        Asistencia.fecha <= fecha_fin
    ).all()
    
    # Si no es jefe, filtrar por cursos asignados
    if not current_user.es_jefe():
        assigned_ids = [c.id for c in current_user.obtener_cursos_asignados()]
        asistencias = [a for a in asistencias if a.alumno.curso_id in assigned_ids] # Nota: usamos a.alumno.curso_id
    
    total = len(asistencias)
    presente = sum(1 for a in asistencias if a.estado == 'Presente')
    ausente = sum(1 for a in asistencias if a.estado == 'Ausente')
    tardanza = sum(1 for a in asistencias if a.estado == 'Tardanza')
    uniforme = sum(1 for a in asistencias if a.con_uniforme)
    
    # Asistencia por día (últimos 7 días)
    dias_labels = []
    dias_valores = []
    for i in range(6, -1, -1):
        dia = fecha_fin - timedelta(days=i)
        dia_asist = [a for a in asistencias if a.fecha == dia]
        dias_labels.append(dia.strftime('%d/%m'))
        
        if len(dia_asist) > 0:
            porcentaje = round(
                sum(1 for a in dia_asist if a.estado in ['Presente', 'Tardanza']) / len(dia_asist) * 100,
                1
            )
            dias_valores.append(porcentaje)
        else:
            dias_valores.append(0)
    
    return jsonify({
        'asistencia_promedio': round((presente + tardanza) / total * 100, 1) if total > 0 else 0,
        'total_ausencias': ausente,
        'total_tardanzas': tardanza,
        'uniforme_promedio': round(uniforme / total * 100, 1) if total > 0 else 0,
        'asistencia_diaria': {
            'labels': dias_labels,
            'valores': dias_valores
        },
        'top_mejores': [],  # Se obtiene desde la API /alertas
        'top_ausencias': []  # Se obtiene desde la API /alertas
    })