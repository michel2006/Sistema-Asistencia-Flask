# Asistencia (Flask + MySQL)

## Estructura
asistencia/
├── app.py
├── config.py
├── models.py
├── requirements.txt
├── schema.sql
├── static/
│   ├── css/
│   │   └── styles.css
│   └── js/
│       └── main.js
└── templates/
    ├── base.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    └── tabs/
        ├── alumnos.html
        ├── preceptores.html
        ├── asistencia.html
        ├── historial.html
        └── alertas.html

## Puesta en marcha
```bash

source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Crear base de datos con MySQL y credenciales en config.py
python app.py  # crea tablas y catálogos si no existen
```
