// Variables globales
let currentStudents = [];

document.addEventListener('DOMContentLoaded', function() {
    // Inicialización de funciones cuando el DOM está listo
    console.log('Sistema de asistencia iniciado');
    inicializarModales();
    inicializarFormulariosDinamicos();
    inicializarFormularioPreceptor();
    inicializarFormularioProfesor();
    inicializarFormularioAsignarCurso();

    // Establecer la fecha de hoy en los campos de fecha
    const dateInputs = document.querySelectorAll('input[type="date"]');
    const today = new Date().toISOString().split('T')[0];
    dateInputs.forEach(input => {
        if (!input.value) {
            input.value = today;
        }
    });

    // Activar la primera pestaña visible por defecto
    const firstTab = document.querySelector('.tabs-nav .tab-btn');
    if (firstTab) {
        const defaultTabId = firstTab.dataset.tab;
        activarTab(defaultTabId);
    }

    // Añadir listeners a los botones de las pestañas
    const tabContainer = document.querySelector('.tabs-nav');
    if (tabContainer) {
        tabContainer.addEventListener('click', function(e) {
            if (e.target.matches('.tab-btn')) {
                activarTab(e.target.dataset.tab);
            }
        });
    }

    // Listener para el formulario de asistencia
    const attendanceForm = document.getElementById('attendance-form');
    if (attendanceForm) {
        attendanceForm.addEventListener('submit', function(e) {
            if (!confirm('¿Confirmas guardar la asistencia?')) {
                e.preventDefault();
            }
        });
    }
});

/**
 * ============================================
 * MANEJO DE PESTAÑAS (TABS)
 * ============================================
 */
function activarTab(tabId) {
    if (!tabId) return;

    // Actualizar botones
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tabId);
    });

    // Actualizar contenido
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.toggle('active', content.id === `tab-${tabId}`);
    });

    // Cargar datos dinámicamente al cambiar de pestaña
    if (tabId === 'preceptores') {
        cargarPreceptores();
    } else if (tabId === 'profesores') {
        cargarProfesores();
    } else if (tabId === 'alertas') {
        cargarAlertas();
    } else if (tabId === 'alumnos' && document.getElementById('filter-course').value) {
        cargarAlumnos();
    } else if (tabId === 'estadisticas') {
        // Aquí podrías llamar a la función para inicializar o actualizar gráficos
        // ej: if (typeof inicializarGraficos === 'function') inicializarGraficos();
        cargarAlertas(); // Para el contador de la tarjeta
    }
}

/**
 * ============================================
 * MANEJO DE MODALES
 * ============================================
 */
function abrirModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
    }
}

function cerrarModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;

    modal.classList.remove('active');
    document.body.style.overflow = 'auto';

    // Limpiar formulario al cerrar
    const form = modal.querySelector('form');
    if (form) form.reset();
    resetearEstadoModal(modalId);
}

function inicializarModales() {
    // Cierra el modal al hacer clic en el botón de cierre
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', () => {
            const modal = btn.closest('.modal');
            if (modal) {
                modal.classList.remove('active');
            }
        });
    });

    // Cierra el modal al hacer clic fuera del contenido
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', e => {
            if (e.target === modal) cerrarModal(modal.id);
        });
    });

    // Cierra el modal al presionar la tecla 'Escape'
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal.active').forEach(modal => {
                cerrarModal(modal.id);
            });
        }
    });
}

function resetearEstadoModal(modalId) {
    if (modalId === 'modalPreceptor') {
        document.querySelector('#modalPreceptor h3').textContent = 'Registrar Preceptor';
        const form = document.getElementById('formPreceptor');
        document.getElementById('btnPreceptorText').textContent = '✓ Registrar Preceptor';
        if (form) form.action = '/preceptores/crear';
        const estadoGroup = document.getElementById('preceptor_estado_group');
        if (estadoGroup) estadoGroup.style.display = 'none';

    } else if (modalId === 'modalProfesor') {
        document.querySelector('#modalProfesor h3').textContent = 'Registrar Profesor';
        document.getElementById('btnProfesorText').textContent = '✓ Registrar Profesor';
        const form = document.getElementById('formProfesor');
        if (form) form.action = '/profesores/crear';
        const estadoGroup = document.getElementById('profesor_estado_group');
        if (estadoGroup) estadoGroup.style.display = 'none';

    } else if (modalId === 'modalAlumno') {
        document.getElementById('modalAlumnoTitle').textContent = 'Registrar Nuevo Alumno';
        document.getElementById('btnAlumnoText').textContent = '✓ Registrar Alumno';
        const form = document.getElementById('formAlumno');
        if (form) form.action = '/alumnos/crear';
        document.getElementById('alumno_career').disabled = false;
    }
}

/**
 * ============================================
 * MENSAJES FLASH (Notificaciones)
 * ============================================
 */
function mostrarFlash(mensaje, tipo = 'info', duracion = 5000) {
    const container = document.querySelector('.flash-container');
    if (!container) return;

    const flash = document.createElement('div');
    flash.className = `flash flash-${tipo}`;
    flash.innerHTML = `
        ${mensaje}
        <button onclick="this.parentElement.remove()">&times;</button>
    `;

    const closeButton = flash.querySelector('button');
    closeButton.addEventListener('click', (e) => {
        flash.style.animation = 'slideOut 0.3s ease-out forwards';
        flash.addEventListener('animationend', () => flash.remove());
    });

    container.appendChild(flash);

    setTimeout(() => {
        if (flash && flash.parentElement) {
            closeButton.click();
        }
    }, duracion);
}

/**
 * ============================================
 * LÓGICA PARA FORMULARIOS DINÁMICOS
 * ============================================
 */
function inicializarFormulariosDinamicos() {
    // Lógica para el formulario de asistencia
    // <<-- INICIO DE LA CORRECCIÓN -->>
    const asistenciaCiclo = document.getElementById('asistencia-ciclo');
    if (asistenciaCiclo) {
        asistenciaCiclo.addEventListener('change', cargarCarrerasAsistencia);
    }
    const asistenciaCurso = document.getElementById('attendance-course');
    if (asistenciaCurso) {
        asistenciaCurso.addEventListener('change', () => document.getElementById('attendance-list').classList.add('hidden'));
    }
    // <<-- FIN DE LA CORRECCIÓN -->>
    const asistenciaCarrera = document.getElementById('asistencia-carrera');
    if (asistenciaCarrera) {
        asistenciaCarrera.addEventListener('change', cargarCursosAsistencia);
    }

    // Lógica para el modal de carga masiva
    const cargaCiclo = document.getElementById('carga_ciclo');
    if (cargaCiclo) {
        cargaCiclo.addEventListener('change', cargarCarrerasCarga);
    }
    const cargaCarrera = document.getElementById('carga_carrera');
    if (cargaCarrera) {
        cargaCarrera.addEventListener('change', cargarCursosCarga);
    }
    const cargaTurno = document.getElementById('carga_turno');
    if (cargaTurno) {
        cargaTurno.addEventListener('change', cargarPreceptoresCarga);
    }
    
    // Lógica para el modal de Asignación de Cursos
    const asignarCiclo = document.getElementById('asignar_ciclo');
    if (asignarCiclo) {
        // Nota: cargamos Carreras Y Cursos al cambiar el ciclo
        asignarCiclo.addEventListener('change', cargarCarrerasAsignar);
        asignarCiclo.addEventListener('change', cargarCursosAsignar);
    }
    const asignarCarrera = document.getElementById('asignar_carrera');
    if (asignarCarrera) {
        asignarCarrera.addEventListener('change', cargarCursosAsignar);
    }
}

async function fetchAPI(url, options = {}) {
    try {
        const response = await fetch(url, options);
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Error de red o respuesta no válida' }));
            throw new Error(errorData.error || `Error ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error(`Error en fetchAPI para ${url}:`, error);
        // Si el error es de fetchAPI, mostrar un mensaje más genérico
        if (error.message.startsWith('Error ')) {
            mostrarFlash(`Ocurrió un error: ${error.message}`, 'error');
        } else {
            mostrarFlash(error.message, 'error');
        }
        throw error;
    }
}

/**
 * ============================================
 * GESTIÓN DE ALUMNOS (Pestaña Alumnos)
 * ============================================
 */
async function cargarCursos(filtroId = 'filter') {
    const cicloId = document.getElementById(`${filtroId}-cycle`).value;
    const carreraId = document.getElementById(`${filtroId}-career`).value;
    const cursoSelect = document.getElementById(`${filtroId}-course`);

    if (!cicloId) {
        cursoSelect.innerHTML = '<option value="">Todos los Cursos</option>';
        return;
    }

    let url = `/api/cursos?ciclo_id=${cicloId}`;
    if (carreraId) {
        url += `&carrera_id=${carreraId}`;
    }

    try {
        const cursos = await fetchAPI(url);
        cursoSelect.innerHTML = '<option value="">Todos los Cursos</option>';
        cursos.forEach(c => {
            cursoSelect.innerHTML += `<option value="${c.id}">${c.etiqueta}</option>`;
        });
    } catch (error) {
        cursoSelect.innerHTML = '<option value="">Error al cargar</option>';
    }
}

async function cargarAlumnos() {
    const cursoId = document.getElementById('filter-course').value;
    const tbody = document.getElementById('students-tbody');
    
    if (!cursoId) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">Selecciona un curso para ver los alumnos.</td></tr>';
        return;
    }

    tbody.innerHTML = '<tr><td colspan="6" class="text-center">Cargando...</td></tr>';

    fetch(`/alumnos/por-curso?curso_id=${cursoId}`)
        .then(response => response.json())
        .then(students => {
            currentStudents = students;
            renderizarAlumnos(students);
        })
        .catch(error => {
            console.error('Error cargando alumnos:', error);
            mostrarFlash('Error al cargar alumnos', 'error');
            tbody.innerHTML = `<tr><td colspan="6" class="text-center">Error al cargar alumnos.</td></tr>`;
        });
}

function renderizarAlumnos(students) {
    const tbody = document.getElementById('students-tbody');
    if (students.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">No hay alumnos en este curso</td></tr>';
        return;
    }
    tbody.innerHTML = students.map(s => `
        <tr data-nombre="${s.apellido.toLowerCase()} ${s.nombre.toLowerCase()}" data-dni="${s.dni}">
            <td>${s.dni}</td>
            <td>${s.apellido}, ${s.nombre}</td>
            <td>${s.curso || '-'}</td>
            <td>${s.turno}</td>
            <td>${s.preceptor || '-'}</td>
            <td class="actions-cell">
                <button class="btn btn-sm btn-warning" onclick="editarAlumno(${s.id})">Editar</button>
                <button class="btn btn-sm btn-info" onclick="verHistorialAlumno('${s.dni}')">Historial</button>
                <button class="btn btn-sm btn-danger" onclick="eliminarAlumno(${s.id})">Eliminar</button>
            </td>
        </tr>
    `).join('');
}

function filtrarAlumnos() {
    const searchTerm = document.getElementById('search-student').value.toLowerCase();
    const filtered = currentStudents.filter(s =>
        s.dni.includes(searchTerm) ||
        s.nombre.toLowerCase().includes(searchTerm) ||
        s.apellido.toLowerCase().includes(searchTerm)
    );
    renderizarAlumnos(filtered);
}

function verHistorialAlumno(dni) {
    document.getElementById('historial-dni').value = dni;
    activarTab('historial');
    setTimeout(() => buscarHistorial(), 100); // Dar tiempo a que la pestaña se active
}

function verAlumnosCurso(courseId) {
    const cursoFiltro = document.getElementById('filter-course');
    
    // 1. Llevar a la pestaña de alumnos
    activarTab('alumnos'); 

    if (cursoFiltro) {
        // Reiniciar los filtros superiores (Ciclo/Carrera) para asegurar que se use el curso ID
        const cicloFiltro = document.getElementById('filter-cycle');
        const carreraFiltro = document.getElementById('filter-career');

        if (cicloFiltro) cicloFiltro.value = ""; // Valor por defecto ("Todos los Ciclos")
        if (carreraFiltro) carreraFiltro.value = ""; // Valor por defecto ("Todas las Carreras")

        // 2. Asignar el ID del curso
        cursoFiltro.value = courseId; 

        // 3. Disparar la carga después de un breve retraso
        setTimeout(() => {
            cargarAlumnos(); 
        }, 200);
    }
}

// Funciones placeholder para acciones de alumno
function editarAlumno(id) {
    // Esta función está implementada en modal_alumno.html
    // Si se mueve aquí, se necesita el endpoint /api/student/${studentId}
    alert(`Función para editar alumno con ID: ${id} no implementada en main.js.`);
}
function eliminarAlumno(id) {
    if (confirm(`¿Seguro que quieres eliminar al alumno con ID: ${id}?`)) {
        alert(`Función para eliminar alumno con ID: ${id} no implementada.`);
    }
}

/**
 * ============================================
 * GESTIÓN DE PRECEPTORES
 * ============================================
 */
async function cargarPreceptores() {
    const tbody = document.getElementById('preceptores-tbody');
    if (!tbody) return;
    tbody.innerHTML = '<tr><td colspan="6" class="text-center">Cargando...</td></tr>';

    try {
        const preceptores = await fetchAPI('/api/preceptores');
        let rows = '';
        preceptores.forEach(p => {
            rows += `
                <tr>
                    <td>${p.dni}</td>
                    <td>${p.nombre}</td>
                    <td>${p.turno_maniana ? '✔️' : '❌'}</td>
                    <td>${p.turno_tarde ? '✔️' : '❌'}</td>
                    <td><span class="badge ${p.estado === 'Activo' ? 'badge-success' : 'badge-inactive'}">${p.estado}</span></td>
                    <td class="actions-cell">
                        <button class="btn btn-sm btn-warning" onclick="editarPreceptor(${p.id})">Editar</button>
                        <button class="btn btn-sm btn-info" onclick="asignarCursoPreceptor(${p.id})">Asignar</button>
                        <button class="btn btn-sm btn-danger" onclick="eliminarPreceptor(${p.id})">Eliminar</button>
                    </td>
                </tr>
            `;
        });
        tbody.innerHTML = rows;
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center">Error al cargar preceptores.</td></tr>`;
    }
}

async function editarPreceptor(id) {

    try {

        const preceptor = await fetchAPI(`/api/preceptores/${id}`);

        // Llenar el modal de edición (ej: modalPreceptor)

        document.getElementById('preceptor_id').value = preceptor.id;

        document.getElementById('preceptor_dni').value = preceptor.dni; 

        document.getElementById('preceptor_nombre').value = preceptor.nombre; 

        document.getElementById('preceptor_apellido').value = preceptor.apellido; 

        document.getElementById('preceptor_turno_manana').checked = preceptor.turno_maniana; 

        document.getElementById('preceptor_turno_tarde').checked = preceptor.turno_tarde; 

        

        const estadoGroup = document.getElementById('preceptor_estado_group');

        estadoGroup.style.display = 'block';

        document.getElementById('preceptor_estado').value = preceptor.estado;

        

        // Cambiar acción del formulario y título del modal

        document.getElementById('formPreceptor').action = '/preceptores/update';

        document.querySelector('#modalPreceptor h3').textContent = 'Editar Preceptor';

        document.getElementById('btnPreceptorText').textContent = '✓ Actualizar Preceptor';

        

        abrirModal('modalPreceptor');

    } catch (error) {

        mostrarFlash(`Error al cargar datos del preceptor. ${error.message}`, 'error');

    }

}

async function eliminarPreceptor(id) {
    if (confirm('¿Estás seguro de que quieres eliminar a este preceptor?')) {
        try {
            const data = await fetchAPI(`/preceptores/eliminar/${id}`, { method: 'POST' });
            mostrarFlash(data.success, 'success');
            cargarPreceptores();
            activarTab('preceptores');
        } catch (error) {
            // El error ya se muestra en fetchAPI
        }
    }
}

// ===========================================
// LÓGICA DE ASIGNACIÓN DE CURSOS (Preceptores)
// ===========================================

async function asignarCursoPreceptor(id) {
    const modalId = 'modalAsignarCursos';
    const tbody = document.getElementById('cursos-asignados-tbody');
    const nombrePreceptor = document.getElementById('nombrePreceptorAsignar');
    const preceptorIdInput = document.getElementById('asignar_preceptor_id');

    // Muestra indicadores de carga antes de la llamada API
    if (tbody) tbody.innerHTML = '<tr><td colspan="5" class="text-center">Cargando...</td></tr>';
    if (nombrePreceptor) nombrePreceptor.textContent = 'Cargando...';
    if (preceptorIdInput) preceptorIdInput.value = id;

    try {
        // Llamada a la API de asignaciones
        const data = await fetchAPI(`/api/preceptores/${id}/asignaciones`);
        
        if (nombrePreceptor) nombrePreceptor.textContent = `Asignar Cursos a: ${data.preceptor_nombre}`;

        if (tbody) {
            if (data.asignaciones.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" class="text-center">Este preceptor no tiene cursos asignados.</td></tr>';
            } else {
                tbody.innerHTML = data.asignaciones.map(a => `
                    <tr>
                        <td>${a.ciclo}</td>
                        <td>${a.carrera}</td>
                        <td>${a.curso}</td>
                        <td>${a.turno}</td>
                        <td>
                            <button class="btn btn-sm btn-danger" onclick="desasignarCurso(${a.asignacion_id})" title="Quitar asignación">Quitar</button>
                        </td>
                    </tr>
                `).join('');
            }
        }

        // Abrir el modal DESPUÉS de que todo se haya cargado y renderizado correctamente
        abrirModal(modalId);

    } catch (error) {
        if (tbody) tbody.innerHTML = '<tr><td colspan="5" class="text-center" style="color:red;">Error al cargar datos o sin permisos.</td></tr>';
        // Abrir el modal también en caso de error para que el usuario vea el mensaje
        abrirModal(modalId);
    }
}

// Función global (se usa en modal_asignar_cursos.html para el botón "Quitar")
async function desasignarCurso(asignacionId) {
    if (!confirm('¿Estás seguro de quitar este curso al preceptor?')) {
        return;
    }

    try {
        const data = await fetchAPI(`/preceptores/desasignar/${asignacionId}`, {
            method: 'POST',
        });

        mostrarFlash(data.success, 'success');
        
        // Volver a cargar la lista de asignados (se usa el ID que se guardó al abrir el modal)
        const preceptorId = document.getElementById('asignar_preceptor_id').value;
        if (preceptorId) {
            asignarCursoPreceptor(preceptorId); // Recarga el contenido del modal
        }
    } catch (error) {
        // El error ya se muestra en fetchAPI
    }
}

// ******* FUNCIONES AUXILIARES FALTANTES: AÑADIDAS AQUÍ ABAJO *******

// Función helper para cargar carreras en el modal de asignación (CORREGIDA)
async function cargarCarrerasAsignar() {
    const cycleId = document.getElementById('asignar_ciclo').value;
    const careerSelect = document.getElementById('asignar_carrera');
    
    // Asumimos 1 es Ciclo Básico
    if (!cycleId || cycleId === '1') {
        careerSelect.value = '';
        careerSelect.disabled = true;
        careerSelect.innerHTML = '<option value="">N/A (Ciclo Básico)</option>';
        return;
    } 

    // Si es Ciclo Superior
    careerSelect.disabled = true;
    careerSelect.innerHTML = '<option value="">Cargando carreras...</option>';

    try {
        // Asumo que tienes un endpoint /api/carreras
        const carreras = await fetchAPI('/api/carreras'); 
        
        careerSelect.innerHTML = '<option value="">Seleccionar carrera...</option>';
        carreras.forEach(c => {
            careerSelect.innerHTML += `<option value="${c.id}">${c.nombre}</option>`;
        });

        careerSelect.disabled = false;

    } catch (error) {
        careerSelect.innerHTML = '<option value="">Error al cargar</option>';
    }
}

// Función helper para cargar cursos en el modal de asignación
async function cargarCursosAsignar() {
    const cycleId = document.getElementById('asignar_ciclo').value;
    const careerId = document.getElementById('asignar_carrera').value;
    const selectCurso = document.getElementById('asignar_curso');
     
    if (!cycleId) {
        selectCurso.innerHTML = '<option value="">Primero selecciona ciclo</option>';
        return;
    }
    
    let url = `/api/cursos?ciclo_id=${cycleId}`;
    if (cycleId !== '1' && careerId) { // Solo añadir carrera_id si NO es ciclo básico y hay valor
        url += `&carrera_id=${careerId}`;
    }

    try {
        const cursos = await fetchAPI(url);
        
        if (cursos.length === 0) {
            selectCurso.innerHTML = '<option value="">No hay cursos</option>';
            return;
        }
        selectCurso.innerHTML = '<option value="">Seleccionar curso...</option>';
        cursos.forEach(c => {
            const option = document.createElement('option');
            option.value = c.id;
            option.textContent = c.etiqueta;
            selectCurso.appendChild(option);
        });
    } catch (err) {
        selectCurso.innerHTML = '<option value="">Error cargando cursos</option>';
    }
}

function inicializarFormularioAsignarCurso() {
    const form = document.getElementById('formAsignarCurso');
    if (!form) return;

    // Inicialización de listeners para el modal
    const asignarCiclo = document.getElementById('asignar_ciclo');
    if (asignarCiclo) {
        asignarCiclo.addEventListener('change', cargarCarrerasAsignar);
        asignarCiclo.addEventListener('change', cargarCursosAsignar);
    }
    const asignarCarrera = document.getElementById('asignar_carrera');
    if (asignarCarrera) {
        asignarCarrera.addEventListener('change', cargarCursosAsignar);
    }


    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        const formData = new FormData(form);
        const url = form.action;
        const method = form.method;

        try {
            const data = await fetchAPI(url, {
                method: method,
                body: formData
            });

            // Manejo de éxito o información
            if (data.success) {
                mostrarFlash(data.success, 'success');
            } else if (data.info) {
                mostrarFlash(data.info, 'warning');
            }
            
            // Recarga la lista de asignaciones del preceptor actual
            const preceptorId = document.getElementById('asignar_preceptor_id').value;
            if (preceptorId) {
                asignarCursoPreceptor(preceptorId);
            }

        } catch (error) {
            // El error ya se muestra en fetchAPI
        }
    });
}


function inicializarFormularioPreceptor() {
    const form = document.getElementById('formPreceptor');
    if (!form) return;

    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        const formData = new FormData(form);
        const url = form.action;
        const method = form.method;

        try {
            const data = await fetchAPI(url, {
                method: method,
                body: formData
            });

            mostrarFlash(data.success, 'success');
            cerrarModal('modalPreceptor');
            cargarPreceptores(); // ¡Actualiza la tabla!
            activarTab('preceptores');

        } catch (error) {
            // El error ya se muestra en fetchAPI
        }
    });
}

/**
 * ============================================
 * GESTIÓN DE PROFESORES
 * ============================================
 */
async function cargarProfesores() {
    const tbody = document.getElementById('profesores-tbody');
    if (!tbody) return;
    tbody.innerHTML = '<tr><td colspan="6" class="text-center">Cargando...</td></tr>';

    try {
        const profesores = await fetchAPI('/api/profesores');
        let rows = '';
        profesores.forEach(p => {
            rows += `
                <tr>
                    <td>${p.dni}</td>
                    <td>${p.nombre}</td>
                    <td>${p.materia || 'N/A'}</td>
                    <td>-</td> <td><span class="badge ${p.estado === 'Activo' ? 'badge-success' : 'badge-inactive'}">${p.estado}</span></td>
                    <td class="actions-cell">
                        <button class="btn btn-sm btn-warning" onclick="editarProfesor(${p.id})">Editar</button>
                        <button class="btn btn-sm btn-info" onclick="asignarCursoProfesor(${p.id})">Asignar</button>
                        <button class="btn btn-sm btn-danger" onclick="eliminarProfesor(${p.id})">Eliminar</button>
                    </td>
                </tr>
            `;
        });
        tbody.innerHTML = rows;
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center">Error al cargar profesores.</td></tr>`;
    }
}

async function editarProfesor(id) {
     try {
        // 1. Obtener los datos del profesor del backend
        const profesor = await fetchAPI(`/api/profesores/${id}`); 
        
        // 2. Rellenar los campos del modal (usando IDs)
        document.getElementById('profesor_id').value = profesor.id;
        document.getElementById('profesor_dni').value = profesor.dni; // Usar el ID con guion bajo
        document.getElementById('profesor_nombre').value = profesor.nombre;
        document.getElementById('profesor_apellido').value = profesor.apellido;
        document.getElementById('profesor_email').value = profesor.email || '';
        document.getElementById('profesor_materia').value = profesor.materia || '';

        // Campos de estado (solo visible en edición)
        const estadoGroup = document.getElementById('profesor_estado_group');
        if (estadoGroup) estadoGroup.style.display = 'block';
        document.getElementById('profesor_estado').value = profesor.estado;
        
        // 3. Ajustar el modal para el modo edición
        document.getElementById('formProfesor').action = '/profesores/update';
        document.querySelector('#modalProfesorTitle').textContent = 'Editar Profesor'; // Asegura que el ID del título es 'modalProfesorTitle'
        document.querySelector('#btnProfesorText').textContent = 'Guardar Cambios';
        
        // 4. Abrir Modal
        abrirModal('modalProfesor');

    } catch (error) {
        console.error('Error cargando profesor para edición:', error);
        mostrarFlash('No se pudo cargar la información del profesor.', 'error');
    }
}

async function eliminarProfesor(id) {
    if (confirm('¿Estás seguro de que quieres eliminar a este profesor?')) {
        try {
            const data = await fetchAPI(`/profesores/eliminar/${id}`, { method: 'POST' });
            mostrarFlash(data.success, 'success');
            cargarProfesores();
            activarTab('profesores');
        } catch (error) {
            // El error ya se muestra en fetchAPI
        }
    }
}

async function asignarCursoProfesor(id) {
    const modalId = 'modalAsignarCursosProfesor'; // Usaremos un nuevo modal
    const tbody = document.getElementById('cursos-asignados-profesor-tbody'); // Nuevo ID de tbody
    const nombreProfesor = document.getElementById('nombreProfesorAsignar');
    const profesorIdInput = document.getElementById('asignar_profesor_id');

    if (!profesorIdInput || !nombreProfesor || !tbody) {
        mostrarError('Faltan elementos HTML para el modal de asignación de profesor.');
        return; 
    }

    // 1. Inicialización
    profesorIdInput.value = id;
    nombreProfesor.textContent = 'Cargando...';
    tbody.innerHTML = '<tr><td colspan="5" class="text-center">Cargando...</td></tr>';

    try {
        // 2. Llamada a la API
        const data = await fetchAPI(`/api/profesores/${id}/asignaciones`);
        
        nombreProfesor.textContent = `Asignar Cursos a: ${data.profesor_nombre}`;

        // 3. Llenar la tabla
        if (data.asignaciones && data.asignaciones.length > 0) {
            tbody.innerHTML = data.asignaciones.map(a => `
                <tr>
                    <td>${a.ciclo}</td>
                    <td>${a.carrera || 'N/A'}</td>
                    <td>${a.curso}</td>
                    <td>${a.materia}</td>
                    <td>
                        <button class="btn btn-sm btn-danger" onclick="desasignarProfesor(${a.asignacion_id})" title="Quitar asignación">Quitar</button>
                    </td>
                </tr>
            `).join('');
        } else {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center">Este profesor no tiene cursos asignados.</td></tr>';
        }
        
        abrirModal(modalId);
        
    } catch (error) {
        // Manejo de errores
        nombreProfesor.textContent = 'Error de Carga';
        tbody.innerHTML = '<tr><td colspan="5" class="text-center" style="color:red;">Error al cargar datos.</td></tr>';
        abrirModal(modalId);
    }
}

// Función auxiliar para cargar carreras (similar a la de preceptor)
async function cargarCarrerasAsignarProfesor() {
    const cycleId = document.getElementById('asignar_ciclo_p').value;
    const careerSelect = document.getElementById('asignar_carrera_p');
    
    if (!cycleId || cycleId === '1') { // 1 es Ciclo Básico
        careerSelect.value = '';
        careerSelect.disabled = true;
        careerSelect.innerHTML = '<option value="">N/A (Ciclo Básico)</option>';
        return;
    } 

    careerSelect.disabled = true;
    careerSelect.innerHTML = '<option value="">Cargando carreras...</option>';

    try {
        const carreras = await fetchAPI('/api/carreras'); 
        careerSelect.innerHTML = '<option value="">Seleccionar carrera...</option>';
        carreras.forEach(c => {
            careerSelect.innerHTML += `<option value="${c.id}">${c.nombre}</option>`;
        });
        careerSelect.disabled = false;
    } catch (error) {
        careerSelect.innerHTML = '<option value="">Error al cargar</option>';
    }
}

// Función auxiliar para cargar cursos (similar a la de preceptor)
async function cargarCursosAsignarProfesor() {
    const cycleId = document.getElementById('asignar_ciclo_p').value;
    const careerId = document.getElementById('asignar_carrera_p').value;
    const selectCurso = document.getElementById('asignar_curso_p');
     
    if (!cycleId) {
        selectCurso.innerHTML = '<option value="">Primero selecciona ciclo</option>';
        return;
    }
    
    let url = `/api/cursos?ciclo_id=${cycleId}`;
    if (cycleId !== '1' && careerId) {
        url += `&carrera_id=${careerId}`;
    }

    try {
        const cursos = await fetchAPI(url);
        
        selectCurso.innerHTML = cursos.length > 0 ? '<option value="">Seleccionar curso...</option>' : '<option value="">No hay cursos</option>';
        cursos.forEach(c => selectCurso.innerHTML += `<option value="${c.id}">${c.etiqueta}</option>`);
    } catch (err) {
        selectCurso.innerHTML = '<option value="">Error cargando cursos</option>';
    }
}

function inicializarFormularioAsignarCursoProfesor() {
    const form = document.getElementById('formAsignarCursoProfesor');
    if (!form) return;

    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        const formData = new FormData(form);
        const url = form.action;
        const method = form.method;

        try {
            const data = await fetchAPI(url, {
                method: method,
                body: formData
            });

            if (data.success) {
                mostrarFlash(data.success, 'success');
            } else if (data.info) {
                mostrarFlash(data.info, 'warning');
            }

            // Recarga la lista de cursos asignados dentro del modal
            const profesorId = document.getElementById('asignar_profesor_id').value;
            if (profesorId) {
                asignarCursoProfesor(profesorId);
            }
        } catch (error) {
            // El error ya se maneja y muestra en fetchAPI
        }
    });
}
function inicializarFormularioProfesor() {
    const form = document.getElementById('formProfesor');
    if (!form) return;

    form.addEventListener('submit', async function(e) {
        e.preventDefault(); // <-- 🛑 CRÍTICO: Detener el envío tradicional

        const formData = new FormData(form);
        const url = form.action;
        const method = form.method;

        try {
            // Envía la solicitud AJAX
            const data = await fetchAPI(url, {
                method: method,
                body: formData
            });

            // Manejo de respuesta
            // Usamos el mensaje de la API si existe, si no, uno genérico.
            const successMessage = data.success || (url.includes('update') ? 'Profesor actualizado correctamente.' : 'Profesor creado correctamente.');
            mostrarFlash(successMessage, 'success');
            cerrarModal('modalProfesor');
            cargarProfesores(); // Recargar la tabla
            activarTab('profesores');

        } catch (error) {
            // El error ya se muestra en fetchAPI
        }
    });
}

/**
 * ============================================
 * TOMAR ASISTENCIA
 * ============================================
 */
function cargarCarrerasAsistencia() {
    const cicloId = document.getElementById('asistencia-ciclo').value;
    const carreraGroup = document.getElementById('asistencia-carrera-group');
    const carreraSelect = document.getElementById('asistencia-carrera');

    if (cicloId === '1') { // Ciclo Básico
        carreraSelect.value = '';
        carreraGroup.style.display = 'none';
    } else {
        carreraGroup.style.display = 'block';
    }
    cargarCursosAsistencia();
}

async function cargarCursosAsistencia() {
    const cicloId = document.getElementById('asistencia-ciclo').value;
    const carreraId = document.getElementById('asistencia-carrera').value;
    const selectCurso = document.getElementById('attendance-course');

    if (!cicloId) {
        selectCurso.innerHTML = '<option value="">Primero selecciona ciclo...</option>';
        return;
    }

    let url = `/api/cursos?ciclo_id=${cicloId}`;
    if (carreraId) {
        url += `&carrera_id=${carreraId}`;
    }

    try {
        const cursos = await fetchAPI(url);
        selectCurso.innerHTML = '<option value="">Seleccionar curso...</option>';
        cursos.forEach(c => {
            selectCurso.innerHTML += `<option value="${c.id}">${c.etiqueta}</option>`;
        });
    } catch (error) {
        selectCurso.innerHTML = '<option value="">Error al cargar cursos</option>';
    }
}

async function cargarAlumnosAsistencia() {
    const cursoId = document.getElementById('attendance-course').value;
    const fecha = document.getElementById('attendance-date').value;
    const tbody = document.getElementById('attendance-tbody');
    const listContainer = document.getElementById('attendance-list');

    if (!cursoId || !fecha) {
        mostrarFlash('Selecciona una fecha y un curso.', 'warning');
        return;
    }

    tbody.innerHTML = '<tr><td colspan="5" class="text-center">Cargando alumnos...</td></tr>';
    listContainer.classList.remove('hidden');

    try {
        const alumnos = await fetchAPI(`/asistencia/listar?curso_id=${cursoId}&fecha=${fecha}`);
        if (alumnos.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center">No hay alumnos en este curso.</td></tr>';
            return;
        }

        let rows = '';
        alumnos.forEach(a => {
            rows += `
                <tr>
                    <td>${a.etiqueta}</td>
                    <td><input type="radio" name="estado_${a.id}" value="Presente" ${a.estado === 'Presente' ? 'checked' : ''}></td>
                    <td><input type="radio" name="estado_${a.id}" value="Ausente" ${a.estado === 'Ausente' ? 'checked' : ''}></td>
                    <td><input type="radio" name="estado_${a.id}" value="Tardanza" ${a.estado === 'Tardanza' ? 'checked' : ''}></td>
                    <td><input type="checkbox" name="uniforme_${a.id}" ${a.uniforme ? 'checked' : ''}></td>
                </tr>
            `;
        });
        tbody.innerHTML = rows;
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center">Error al cargar la lista.</td></tr>`;
    }
}

function resetAsistencia() {
    document.getElementById('attendance-list').classList.add('hidden');
    document.getElementById('attendance-tbody').innerHTML = '';
    document.getElementById('attendance-form')?.reset();
    const dateInput = document.getElementById('attendance-date');
    if(dateInput) dateInput.value = new Date().toISOString().split('T')[0];
}

function tomarAsistenciaCurso(cursoId) {
    // 1. Cambia a la pestaña de asistencia
    activarTab('asistencia');

    // 2. Selecciona el curso en el selector de la pestaña de asistencia
    const cursoSelect = document.getElementById('attendance-course');
    if (cursoSelect) {
        // NOTA: Esto funciona si el curso ya está en el <select>.
        // Para que sea 100% robusto, necesitaríamos una API que, dado un courseId,
        // nos devuelva su ciclo y carrera para seleccionarlos primero.
        cursoSelect.value = cursoId; // Asigna el ID del curso de la tarjeta

        // 3. Llama a la función para cargar la lista de alumnos al selector
        setTimeout(() => cargarAlumnosAsistencia(), 300); // Llamada directa a la función
    }
}

/**
 * ============================================
 * HISTORIAL DE ASISTENCIA
 * ============================================
 */
async function buscarHistorial() {
    const dni = document.getElementById('historial-dni').value;
    const mes = document.getElementById('historial-mes').value;
    const anio = document.getElementById('historial-anio').value;
    const resultadoDiv = document.getElementById('historial-resultado');

    if (!dni) {
        mostrarFlash('Por favor, ingresa un DNI.', 'warning');
        return;
    }

    resultadoDiv.classList.remove('hidden');
    resultadoDiv.innerHTML = '<div class="loading">Buscando historial...</div>';

    let url = `/asistencia/historial?dni=${dni}`;
    if (mes) url += `&mes=${mes}`;
    if (anio) url += `&anio=${anio}`;

    try {
        const data = await fetchAPI(url);
        renderizarHistorial(data);
    } catch (error) {
        resultadoDiv.innerHTML = `<div class="empty-state">${error.message}</div>`;
    }
}

function renderizarHistorial(data) {
    const resultadoDiv = document.getElementById('historial-resultado');
    if (!resultadoDiv) return;

    const detalleHtml = data.detalle.length > 0 ? `
        <div class="table-container">
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Fecha</th>
                        <th>Estado</th>
                        <th>Uniforme</th>
                        <th>Registrado por</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.detalle.map(d => `
                        <tr>
                            <td>${formatearFecha(d.fecha)}</td>
                            <td><span class="badge ${getBadgeClass(d.estado)}">${d.estado}</span></td>
                            <td>${d.uniforme}</td>
                            <td>
                                ${d.tomada_por || 'Sistema'} 
                                <span class="badge badge-${d.rol || 'info'}">${d.rol || 'N/A'}</span>
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    ` : '<p class="text-center">No hay registros de asistencia para el período seleccionado.</p>';

    resultadoDiv.innerHTML = `
        <div class="info-box">
            <div><strong>Alumno:</strong> ${data.alumno.apellido}, ${data.alumno.nombre} (DNI: ${data.alumno.dni})</div>
            <div><strong>Curso:</strong> ${data.alumno.curso}</div>
            <div class="stats-grid" style="grid-template-columns: 1fr 1fr; padding-top: 1rem;">
                <div><strong>Total Faltas:</strong> <span class="badge badge-danger">${data.totales.faltas}</span></div>
                <div><strong>Asistencia:</strong> <span class="badge badge-success">${data.porcentaje || 'N/A'}%</span></div>
            </div>
        </div>
        ${detalleHtml}
    `;
    resultadoDiv.classList.remove('hidden');
}

function getBadgeClass(estado) {
    const classes = { 'Presente': 'badge-success', 'Ausente': 'badge-danger', 'Tardanza': 'badge-warning' };
    return classes[estado] || 'badge-inactive';
}

function formatearFecha(fechaISO) {
    const d = new Date(fechaISO + 'T00:00:00'); // Asegurar que se interprete como fecha local
    return d.toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric' });
}

/**
 * ============================================
 * ALERTAS
 * ============================================
 */
async function cargarAlertas() {
    const gravesContainer = document.getElementById('alertas-container');
    const riesgoTbody = document.getElementById('top-riesgo-tbody');
    const mejoresTbody = document.getElementById('top-mejores-tbody');
    const alertCountJefe = document.getElementById('alert-count-jefe');

    if (!gravesContainer) return;

    try {
        const data = await fetchAPI('/alertas');

        // Alertas Graves
        if (data.alertas_graves.length > 0) {
            gravesContainer.innerHTML = data.alertas_graves.map(a => `
                <div class="alert-item">
                    <div class="alert-info">
                        <strong>${a.apellido}, ${a.nombre}</strong> (${a.curso})<br>
                        <small>DNI: ${a.dni}</small>
                    </div>
                    <div class="alert-count">${a.faltas} faltas</div>
                </div>
            `).join('');
        } else {
            gravesContainer.innerHTML = '<div class="empty-state"><div class="empty-icon">✅</div><p>No hay alumnos con +25 faltas.</p></div>';
        }
        if(alertCountJefe) alertCountJefe.textContent = data.alertas_graves.length;

        // Top Riesgo
        if (riesgoTbody) {
            riesgoTbody.innerHTML = data.top_riesgo.map(a => `
                <tr>
                    <td>${a.apellido}, ${a.nombre}</td>
                    <td>${a.curso}</td>
                    <td class="text-center"><strong>${a.faltas}</strong></td>
                </tr>
            `).join('') || '<tr><td colspan="3" class="text-center">No hay alumnos en riesgo (10-24 faltas).</td></tr>';
        }

        // Top Mejores
        if (mejoresTbody) {
            mejoresTbody.innerHTML = data.top_mejores.map(a => `
                <tr><td>${a.apellido}, ${a.nombre}</td><td>${a.curso}</td><td class="text-center"><strong>${a.faltas}</strong></td></tr>
            `).join('') || '<tr><td colspan="3" class="text-center">No hay alumnos con baja cantidad de faltas (0-5).</td></tr>';
        }

    } catch (error) {
        gravesContainer.innerHTML = `<div class="empty-state">Error al cargar alertas.</div>`;
    }
}
