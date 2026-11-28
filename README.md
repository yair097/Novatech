# Operación Escudo — API de incidentes de NovaTech S.A.S.

> **Laboratorio académico. No apto para producción.**
> Esta API es la versión inicial de un caso de estudio para la asignatura Proyecto en Ciberseguridad. Se distribuye para ser evaluada y mejorada por el alumnado. No la despliegues en servidores públicos, no la expongas a internet y no reutilices sus credenciales, claves ni datos fuera de este laboratorio.

NovaTech S.A.S. es una organización ficticia. Todos los usuarios, incidentes y valores de configuración son sintéticos.

## Contenido

1. [Alcance ético y límites](#alcance-ético-y-límites)
2. [Tecnología y requisitos](#tecnología-y-requisitos)
3. [Inicio rápido](#inicio-rápido)
4. [Opción A — Docker Compose](#opción-a--docker-compose)
5. [Opción B — Ejecución nativa con Python 3.14](#opción-b--ejecución-nativa-con-python-314)
6. [Base de datos y datos iniciales](#base-de-datos-y-datos-iniciales)
7. [Cuentas de laboratorio](#cuentas-de-laboratorio)
8. [Uso de la API con Postman](#uso-de-la-api-con-postman)
9. [Uso de la API con curl y PowerShell](#uso-de-la-api-con-curl-y-powershell)
10. [Registros de eventos](#registros-de-eventos)
11. [Pruebas y verificaciones](#pruebas-y-verificaciones)
12. [Solución de problemas](#solución-de-problemas)
13. [Estructura del repositorio](#estructura-del-repositorio)

## Alcance ético y límites

- Trabaja únicamente sobre tu propia instancia local, enlazada a `127.0.0.1`.
- No dirijas pruebas contra sistemas, redes o cuentas de terceros, ni contra instancias de otros equipos.
- No utilices datos personales ni credenciales reales.
- No conectes la API a servicios cloud ni publiques el contenedor.
- No ejecutes herramientas de ataque automatizadas fuera de lo que indique el docente.
- La guía de la actividad y los criterios de evaluación los entrega el docente por separado.

## Tecnología y requisitos

| Componente | Versión |
|---|---|
| Python | 3.14 |
| Django | 5.2.19 |
| Django REST Framework | 3.18.3 |
| djangorestframework-simplejwt | 5.5.1 |
| Base de datos | SQLite |

Las versiones exactas están en `requirements.txt`. El contrato completo de la API (roles, rutas, campos y códigos de respuesta) está en [docs/api.md](docs/api.md).

Necesitas:

- **Opción A (recomendada):** Docker Desktop (Windows/macOS) o Docker Engine (Linux) con Docker Compose v2. Comprueba con `docker --version` y `docker compose version`.
- **Opción B:** Python 3.14 instalado localmente (`py -3.14 --version` en Windows, `python3.14 --version` en Linux/macOS).
- Un cliente HTTP: [Postman](https://www.postman.com/downloads/), `curl` o PowerShell.

## Inicio rápido

```bash
docker compose up --build -d
docker compose logs api
```

Cuando en los registros aparezca `Starting development server at http://0.0.0.0:8000/`, la API estará disponible en `http://127.0.0.1:8000/` desde tu equipo. Continúa con [Uso de la API con Postman](#uso-de-la-api-con-postman).

> La dirección `0.0.0.0:8000` es la interna del contenedor. Desde tu equipo solo se publica en `127.0.0.1`.

## Opción A — Docker Compose

Ejecuta todos los comandos desde la raíz del repositorio, donde está `compose.yaml`.

### Levantar el laboratorio

```bash
docker compose up --build
```

En cada arranque, el contenedor:

1. aplica las migraciones (`python manage.py migrate`);
2. carga los datos de laboratorio (`python manage.py seed_lab`), sin duplicar los que ya existan;
3. inicia la API en el puerto 8000.

`up --build` deja la terminal ocupada mostrando los registros; usa `Ctrl+C` para detenerlo. Para dejarlo en segundo plano:

```bash
docker compose up --build -d
```

El archivo `.env` es opcional. Si quieres usarlo, cópialo desde `.env.example`; contiene solo valores de laboratorio.

```bash
cp .env.example .env            # Linux / macOS
Copy-Item .env.example .env     # Windows PowerShell
```

### Cambiar el puerto local

Por defecto la API se publica en `127.0.0.1:8000`. Si ese puerto ya lo usa otra aplicación, elige otro con la variable `ESCUDO_PORT`. La publicación sigue limitada a `127.0.0.1`.

```bash
ESCUDO_PORT=8010 docker compose up --build -d          # Linux / macOS
```

```powershell
$env:ESCUDO_PORT = "8010"; docker compose up --build -d   # Windows PowerShell
```

También puedes fijarla en `.env` (`ESCUDO_PORT=8010`). En ese caso, usa `http://127.0.0.1:8010` en todos los ejemplos de este documento.

### Comandos de uso diario

| Acción | Comando |
|---|---|
| Ver el estado del contenedor y el puerto publicado | `docker compose ps` |
| Seguir los registros en vivo | `docker compose logs -f api` |
| Ver las últimas 50 líneas de registros | `docker compose logs --tail 50 api` |
| Reiniciar la API (conserva datos) | `docker compose restart api` |
| Detener sin eliminar el contenedor | `docker compose stop` |
| Volver a iniciar tras `stop` | `docker compose start` |
| Reconstruir la imagen tras modificar el código | `docker compose up --build -d` |
| Abrir una terminal dentro del contenedor | `docker compose exec api sh` |
| Ejecutar un comando de Django en el contenedor | `docker compose exec api python manage.py <comando>` |
| Comprobar la versión de Python del contenedor | `docker compose exec api python --version` |

El código se copia dentro de la imagen al construirla. Después de modificar archivos `.py`, ejecuta `docker compose up --build -d` para que el contenedor use la nueva versión.

### Detener, conservar o reiniciar los datos

```bash
docker compose down
```

Detiene y elimina el contenedor, pero **conserva** la base de datos en el volumen `escudo-data`. Al volver a ejecutar `docker compose up`, los datos y los cambios realizados siguen ahí; `seed_lab` no duplica ni sobrescribe registros existentes.

```bash
docker compose down -v
```

**Destructivo.** Elimina también el volumen con la base de datos. Úsalo solo cuando quieras reiniciar conscientemente el laboratorio desde cero; el siguiente `docker compose up` vuelve a crear las cuentas y los incidentes iniciales.

## Opción B — Ejecución nativa con Python 3.14

Linux / macOS:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python --version
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_lab
python manage.py runserver 127.0.0.1:8000
```

Windows (PowerShell):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_lab
python manage.py runserver 127.0.0.1:8000
```

`python --version` debe mostrar Python 3.14.x. Instala siempre las dependencias desde `requirements.txt` en un entorno virtual nuevo: otro entorno con versiones distintas de Django o sin `djangorestframework-simplejwt` no funcionará.

Si PowerShell bloquea `Activate.ps1`, ejecuta una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` o usa directamente `.\.venv\Scripts\python.exe manage.py ...`.

Los eventos de registro aparecen en la misma terminal donde se ejecuta `runserver`. Para detener el servidor usa `Ctrl+C`. La próxima vez solo necesitas activar el entorno y ejecutar `runserver`.

## Base de datos y datos iniciales

| Modo | Ubicación de la base SQLite |
|---|---|
| Docker | `/app/data/db.sqlite3`, dentro del volumen `escudo-data` |
| Nativo | `data/db.sqlite3` |

### Cargar los datos de laboratorio

`seed_lab` crea las cuatro cuentas de laboratorio y diez incidentes ficticios, cinco registrados por cada empleado. En Docker se ejecuta automáticamente en cada arranque. También puedes ejecutarlo manualmente:

```bash
docker compose exec api python manage.py seed_lab     # Docker
python manage.py seed_lab                             # nativo
```

Salida en una base nueva:

```text
Users created: 4, existing: 0. Incidents created: 10, existing: 0.
```

Salida en ejecuciones posteriores (no duplica ni modifica nada):

```text
Users created: 0, existing: 4. Incidents created: 0, existing: 10.
```

El comando no borra registros ni restablece contraseñas o cambios hechos a través de la API. Los identificadores los asigna la base de datos.

### Comprobar el contenido de la base

```bash
docker compose exec api python manage.py shell -c "from accounts.models import User; from incidents.models import Incident; print('usuarios:', User.objects.count(), 'incidentes:', Incident.objects.count())"
```

En modo nativo, ejecuta lo mismo sin `docker compose exec api`. En una base recién creada debe mostrar `usuarios: 4 incidentes: 10`.

### Reiniciar la base

- **Docker:** `docker compose down -v` y luego `docker compose up --build -d`. Destructivo.
- **Nativo:** detén `runserver`, elimina `data/db.sqlite3` y repite `python manage.py migrate` y `python manage.py seed_lab`. Destructivo.

## Cuentas de laboratorio

Credenciales ficticias creadas por `seed_lab`. Son exclusivas de este laboratorio: **no las reutilices en ningún otro sistema**.

| Usuario | Contraseña | Rol |
|---|---|---|
| `employee01` | `Escudo-Emp01-Lab!2026` | EMPLOYEE |
| `employee02` | `Escudo-Emp02-Lab!2026` | EMPLOYEE |
| `analyst01` | `Escudo-Ana01-Lab!2026` | ANALYST |
| `admin01` | `Escudo-Adm01-Lab!2026` | ADMIN |

Los permisos de cada rol están descritos en [docs/api.md](docs/api.md#2-política-de-acceso-del-negocio). La API no ofrece registro de usuarios ni cambio de rol.

## Uso de la API con Postman

### Resumen de rutas

| Método | URL | Cuerpo JSON | Autenticación |
|---|---|---|---|
| POST | `{{base_url}}/api/token/` | `username`, `password` | No |
| POST | `{{base_url}}/api/token/refresh/` | `refresh` | No |
| GET | `{{base_url}}/api/incidentes/` | — | Bearer |
| POST | `{{base_url}}/api/incidentes/` | `title`, `description` | Bearer |
| GET | `{{base_url}}/api/incidentes/{id}/` | — | Bearer |
| PATCH | `{{base_url}}/api/incidentes/{id}/` | `status`, `severity`, `internal_notes` (uno o varios) | Bearer |

Todas las rutas terminan en `/`. Todas las respuestas son JSON.

### 1. Crear un entorno (Environment)

1. En Postman, abre **Environments** → **+** y nómbralo `Escudo local`.
2. Agrega estas variables:

| Variable | Valor inicial |
|---|---|
| `base_url` | `http://127.0.0.1:8000` (o el puerto que hayas elegido) |
| `access` | vacío |
| `refresh` | vacío |

3. Guarda y selecciona `Escudo local` en el selector de entornos (arriba a la derecha).

### 2. Crear una colección

1. **Collections** → **+** → nómbrala `Operación Escudo`.
2. En la colección, pestaña **Authorization**: tipo **Bearer Token**, token `{{access}}`. Guarda.
3. Las peticiones de incidentes que crees dentro de la colección usarán **Auth Type: Inherit auth from parent**, así que todas enviarán `Authorization: Bearer {{access}}`.

### 3. Obtener tokens (login)

Crea una petición `Login`:

- **Método:** `POST`
- **URL:** `{{base_url}}/api/token/`
- **Authorization:** `No Auth`
- **Body:** `raw` → `JSON`

```json
{
  "username": "analyst01",
  "password": "Escudo-Ana01-Lab!2026"
}
```

Para no copiar el token a mano, en la pestaña **Scripts → Post-response** (en versiones anteriores de Postman, **Tests**) pega:

```javascript
const data = pm.response.json();
if (data.access) {
  pm.environment.set("access", data.access);
}
if (data.refresh) {
  pm.environment.set("refresh", data.refresh);
}
```

Pulsa **Send**. La respuesta `200` es:

```json
{"refresh": "<REFRESH>", "access": "<ACCESS>"}
```

Las variables `access` y `refresh` del entorno quedan actualizadas. Para trabajar con otra cuenta, cambia `username` y `password` en el cuerpo y vuelve a enviar `Login`.

### 4. Renovar el token de acceso

El `access` vence a los 15 minutos; el `refresh`, a 1 día. Crea una petición `Refresh`:

- **Método:** `POST`
- **URL:** `{{base_url}}/api/token/refresh/`
- **Authorization:** `No Auth`
- **Body:** `raw` → `JSON`

```json
{"refresh": "{{refresh}}"}
```

Con el mismo script de **Post-response** del paso 3, el nuevo `access` se guarda automáticamente. Si el `refresh` también venció, vuelve a ejecutar `Login`.

### 5. Listar incidentes

- **Método:** `GET`
- **URL:** `{{base_url}}/api/incidentes/`

Respuesta `200`: lista JSON ordenada por `id` ascendente.

### 6. Registrar un incidente

- **Método:** `POST`
- **URL:** `{{base_url}}/api/incidentes/`
- **Body:** `raw` → `JSON`

```json
{
  "title": "Llamada sospechosa al soporte",
  "description": "Una persona pide restablecer una clave sin validar su identidad."
}
```

Respuesta `201` con el incidente creado. El servidor asigna `id`, `reporter`, `status` (`OPEN`), `severity` (`LOW`), `internal_notes` (vacío) y las fechas.

### 7. Consultar un incidente

- **Método:** `GET`
- **URL:** `{{base_url}}/api/incidentes/{id}/`, por ejemplo con el `id` devuelto en el paso 6.

### 8. Gestionar un incidente (ANALYST o ADMIN)

Con un token de `analyst01` o `admin01`:

- **Método:** `PATCH`
- **URL:** `{{base_url}}/api/incidentes/{id}/`
- **Body:** `raw` → `JSON`

```json
{
  "status": "IN_PROGRESS",
  "severity": "HIGH",
  "internal_notes": "Se contacta al usuario para validar la solicitud."
}
```

Respuesta `200` con el incidente actualizado. Valores válidos:

- `status`: `OPEN`, `IN_PROGRESS`, `RESOLVED`, `CLOSED`
- `severity`: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`

`title` y `description` no se modifican después de la creación.

### Códigos de respuesta habituales

| Código | Cuándo ocurre |
|---|---|
| `200` / `201` | Operación correcta / incidente creado. |
| `400` | Error de validación: campo vacío, demasiado largo o valor fuera del enumerado. El cuerpo indica el campo. |
| `401` | Falta el token, está mal escrito, venció o las credenciales son incorrectas. |
| `403` | El usuario autenticado no tiene permiso para la operación. |
| `404` | El incidente no existe o no está disponible para el usuario. |
| `405` | Método no disponible (`PUT`, `DELETE`). |

## Uso de la API con curl y PowerShell

Los ejemplos usan `http://127.0.0.1:8000`; ajusta el puerto si lo cambiaste.

### bash (Linux / macOS / Git Bash)

```bash
BASE=http://127.0.0.1:8000

curl -s -X POST $BASE/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "analyst01", "password": "Escudo-Ana01-Lab!2026"}'
```

Copia el valor de `access` de la respuesta:

```bash
ACCESS="<ACCESS>"

curl -s $BASE/api/incidentes/ -H "Authorization: Bearer $ACCESS"

curl -s -X POST $BASE/api/incidentes/ \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -d '{"title": "Llamada sospechosa al soporte", "description": "Una persona pide restablecer una clave sin validar su identidad."}'

curl -s $BASE/api/incidentes/{id}/ -H "Authorization: Bearer $ACCESS"

curl -s -X PATCH $BASE/api/incidentes/{id}/ \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -d '{"status": "IN_PROGRESS", "severity": "HIGH"}'
```

### Windows PowerShell

`Invoke-RestMethod` evita los problemas de comillas de `curl.exe` y convierte la respuesta JSON en objetos:

```powershell
$base = "http://127.0.0.1:8000"

$login = @{ username = "analyst01"; password = "Escudo-Ana01-Lab!2026" } | ConvertTo-Json
$tokens = Invoke-RestMethod -Method Post -Uri "$base/api/token/" -ContentType "application/json" -Body $login
$headers = @{ Authorization = "Bearer $($tokens.access)" }

Invoke-RestMethod -Uri "$base/api/incidentes/" -Headers $headers | Format-Table id, title, status, severity

$nuevo = @{ title = "Llamada sospechosa al soporte"; description = "Una persona pide restablecer una clave sin validar su identidad." } | ConvertTo-Json
$creado = Invoke-RestMethod -Method Post -Uri "$base/api/incidentes/" -Headers $headers -ContentType "application/json" -Body $nuevo
$creado

Invoke-RestMethod -Uri "$base/api/incidentes/$($creado.id)/" -Headers $headers

$cambios = @{ status = "IN_PROGRESS"; severity = "HIGH" } | ConvertTo-Json
Invoke-RestMethod -Method Patch -Uri "$base/api/incidentes/$($creado.id)/" -Headers $headers -ContentType "application/json" -Body $cambios
```

Renovar el `access`:

```powershell
$body = @{ refresh = $tokens.refresh } | ConvertTo-Json
$headers = @{ Authorization = "Bearer $((Invoke-RestMethod -Method Post -Uri "$base/api/token/refresh/" -ContentType "application/json" -Body $body).access)" }
```

Si una petición falla, PowerShell muestra el error con el código HTTP. Para ver el cuerpo del error, usa `Invoke-WebRequest` con `-SkipHttpErrorCheck` (PowerShell 7) o Postman.

## Registros de eventos

La API emite un evento JSON por cada solicitud a `/api/` en la salida estándar.

```bash
docker compose logs -f api                                  # Docker, en vivo
docker compose logs --no-log-prefix api | grep '"request_id"'   # solo eventos (bash)
```

```powershell
docker compose logs --no-log-prefix api | Select-String '"request_id"'   # solo eventos (PowerShell)
```

En modo nativo los eventos aparecen en la terminal de `runserver`.

Ejemplo de evento:

```json
{"timestamp": "2026-11-28T14:05:31.204118Z", "request_id": "6f0c1e8a-3b5e-4a43-9d0e-2a7b1c9e4f10", "actor": "analyst01", "method": "GET", "path": "/api/incidentes/", "object_id": null, "status_code": 200, "result": "allowed"}
```

La descripción de cada campo está en [docs/api.md](docs/api.md#7-registro-de-eventos).

## Pruebas y verificaciones

Dentro del contenedor:

```bash
docker compose exec api python manage.py test
```

En modo nativo, con el entorno virtual activo:

```bash
pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Resultados esperados: `No broken requirements found.`, `System check identified no issues (0 silenced).`, `No changes detected` y, al final de las pruebas, `OK`. La suite completa tarda unos minutos. Las pruebas usan una base de datos temporal y no modifican `data/db.sqlite3` ni el volumen de Docker.

Para ejecutar solo una aplicación: `python manage.py test accounts` (o `incidents`, `audit`).

## Solución de problemas

| Síntoma | Causa probable y solución |
|---|---|
| `Bind for 127.0.0.1:8000 failed: port is already allocated` | Otro programa usa el puerto 8000. Detenlo o usa `ESCUDO_PORT` (ver [Cambiar el puerto local](#cambiar-el-puerto-local)). |
| `Cannot connect to the Docker daemon` / `error during connect` | Docker Desktop no está iniciado. Ábrelo y espera a que indique que está en ejecución. |
| `ModuleNotFoundError: No module named 'rest_framework_simplejwt'` (nativo) | El entorno virtual no tiene las dependencias. Activa `.venv` y ejecuta `pip install -r requirements.txt`. |
| `400 Bad Request` con página de `DisallowedHost` | Estás usando un host distinto de `127.0.0.1` o `localhost`. Usa `http://127.0.0.1:<puerto>`. |
| `401` con `"Authentication credentials were not provided."` | Falta la cabecera `Authorization`, o en Postman la petición no hereda la autenticación de la colección. |
| `401` con `"Given token not valid for any token type"` | El `access` venció (15 min) o se envió el `refresh` en su lugar. Usa `Refresh` o vuelve a hacer `Login`. |
| `301` en un `GET` o `500` en un `POST`/`PATCH` | Falta la `/` final de la ruta. Escribe siempre `/api/incidentes/` y `/api/incidentes/{id}/`. |
| `415 Unsupported Media Type` | Falta `Content-Type: application/json`. En Postman, selecciona **Body → raw → JSON**. |
| Los cambios en el código no se reflejan en Docker | Reconstruye con `docker compose up --build -d`. |
| Las cuentas no aceptan la contraseña documentada | Alguien cambió los datos de esa base. Reinicia la base (ver [Reiniciar la base](#reiniciar-la-base)). |

## Estructura del repositorio

```text
config/      configuración del proyecto Django
accounts/    modelo de usuario y roles
incidents/   modelo, serializadores, vistas, rutas y comando seed_lab
audit/       registro de eventos de solicitudes
docs/api.md  contrato de la API
data/        base SQLite en ejecución nativa (no se versiona)
```
