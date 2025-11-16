# configuracion.py - Configuración de la Aplicación

from pathlib import Path
import os

DIRECTORIO_BASE = Path(__file__).resolve().parent

class Configuracion:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-cambiar-en-produccion")
    
    # Configuración de Base de Datos MySQL
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://root:root@localhost/sistema_asistencia"
    )
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  # Cambiar a True para debug SQL
    
    # Configuración de sesión
    SESSION_COOKIE_SECURE = False  # True en producción con HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 7200  # 2 horas en segundos
    
    # Configuración de archivos
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB máximo
    UPLOAD_FOLDER = DIRECTORIO_BASE / 'static' / 'uploads'
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}
    
    # Configuración de paginación
    ITEMS_POR_PAGINA = 50
    
    # Zona horaria
    TIMEZONE = 'America/Argentina/Buenos_Aires'