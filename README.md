# Sistema Logístico · Seguimiento GPS

Recepción de posiciones de equipos GPS y API para consultarlas.

Parte de [Sistema Logístico](https://github.com/Brian13b/SistemaLogistico), una plataforma de gestión de flotas basada en microservicios.

## Componentes

| Carpeta | Función |
| :--- | :--- |
| `tracker_server` | Servidor TCP que interpreta el protocolo GT06 |
| `backend` | API REST de dispositivos y posiciones |
| `tracker_sim.py` | Simulador de equipos GT06 para pruebas |

Flujo: equipo GPS → servidor TCP → API de tracking → gateway → mapa.

## Tecnologías

Python · FastAPI · SQLAlchemy · PostgreSQL · TCP

## Variables de entorno

| Componente | Variable | Descripción |
| :--- | :--- | :--- |
| API | `DATABASE_URL`, `DB_SSL` | Conexión a PostgreSQL |
| API | `JWT_SECRET_KEY` | Clave compartida entre los servicios |
| API | `TRACKER_API_KEY` | Clave que presenta el servidor TCP |
| TCP | `BACKEND_URL_TRACKING` | URL de la API, terminada en `/api/tracker/data` |
| TCP | `API_KEY` | Igual a `TRACKER_API_KEY` |
| TCP | `ALLOWED_DEVICES` | IMEI permitidos (opcional) |

El servidor TCP necesita un alojamiento con un puerto TCP público.

## Pruebas

```bash
python tracker_sim.py   # envía datos simulados a localhost:5023
```

Cada IMEI debe estar registrado en la API.

---

## Autor

**Brian Battauz** · [GitHub](https://github.com/Brian13b)

Un desarrollo de **GB Soluciones Digitales** · Instagram: [@gbsolucionesdigitales](https://www.instagram.com/gbsolucionesdigitales)
