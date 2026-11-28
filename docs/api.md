# Operación Escudo — Contrato de la API

> Laboratorio académico de NovaTech S.A.S. (organización ficticia). No apto para producción. Úsalo solo en tu instancia local `http://127.0.0.1:8000`.

Este documento describe las reglas de negocio que debe cumplir la API de gestión de incidentes y la forma de usarla. Todas las respuestas son JSON. Todas las rutas terminan en `/`.

## 1. Roles

Cada usuario tiene un rol persistente asignado en la base de datos. El rol no se envía ni se modifica a través de la API.

| Rol | Descripción |
|---|---|
| `EMPLOYEE` | Personal de NovaTech que reporta incidentes. |
| `ANALYST` | Integrante del equipo de seguridad que atiende incidentes. |
| `ADMIN` | Administrador funcional del proceso de incidentes. Tiene el mismo acceso funcional que `ANALYST`. |

No existen registro público, gestión de usuarios ni cambio de rol por HTTP.

## 2. Política de acceso del negocio

| Operación | EMPLOYEE | ANALYST | ADMIN |
|---|---|---|---|
| Registrar incidente | Sí | Sí | Sí |
| Listar y leer incidentes propios | Sí | Sí | Sí |
| Ver incidentes de otros usuarios | No | Sí | Sí |
| Gestionar `status`, `severity` e `internal_notes` | No | Sí | Sí |
| Leer `internal_notes` | No | Sí | Sí |

Reglas asociadas:

- Un empleado solo debe ver sus propios incidentes: el listado se limita a ellos y el detalle de un incidente ajeno responde `404`.
- Un empleado no gestiona incidentes, ni siquiera los propios: un `PATCH` sobre su propio incidente responde `403`.
- Un empleado no debe recibir `internal_notes` en ninguna respuesta de incidentes.
- Cualquier usuario autenticado puede registrar incidentes.
- Toda operación sobre incidentes requiere un token de acceso válido; sin él la respuesta es `401`.

## 3. Autenticación

La API usa JSON Web Tokens (Simple JWT). El token de acceso se envía en la cabecera:

```text
Authorization: Bearer <ACCESS>
```

No se usan cookies. El token `refresh` no sirve como token de acceso.

| Token | Vigencia |
|---|---|
| `access` | 15 minutos |
| `refresh` | 1 día |

### POST /api/token/

Entrada:

```json
{"username": "analyst01", "password": "Escudo-Ana01-Lab!2026"}
```

| Respuesta | Caso |
|---|---|
| `200` | Credenciales válidas. Devuelve `access` y `refresh`. |
| `400` | Faltan campos o el formato es inválido. |
| `401` | Credenciales incorrectas o cuenta inactiva. |

```json
{"refresh": "<REFRESH>", "access": "<ACCESS>"}
```

### POST /api/token/refresh/

Entrada:

```json
{"refresh": "<REFRESH>"}
```

| Respuesta | Caso |
|---|---|
| `200` | Devuelve un nuevo `access`. El `refresh` no rota. |
| `400` | Falta el campo `refresh`. |
| `401` | Token inválido o expirado. |

```json
{"access": "<ACCESS>"}
```

## 4. Recurso Incidente

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | entero | Asignado por la base de datos. Solo lectura. |
| `title` | texto | Requerido, no vacío, máximo 150 caracteres. No se modifica tras la creación. |
| `description` | texto | Requerido, no vacío, máximo 3000 caracteres. No se modifica tras la creación. |
| `reporter` | texto | `username` de quien registró el incidente. Lo asigna el servidor. Solo lectura. |
| `status` | enumerado | `OPEN`, `IN_PROGRESS`, `RESOLVED`, `CLOSED`. Al crear siempre es `OPEN`. |
| `severity` | enumerado | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. Al crear siempre es `LOW`. |
| `internal_notes` | texto | Notas del equipo de seguridad. Puede estar vacío; máximo 3000 caracteres. Al crear siempre es vacío. |
| `created_at` | fecha ISO 8601 | Automática, con desfase de America/Bogota. Solo lectura. |
| `updated_at` | fecha ISO 8601 | Automática, con desfase de America/Bogota. Solo lectura. |

Los campos de solo lectura o no admitidos que se envíen en la entrada se ignoran. Cualquier valor de los enumerados es válido para quien tenga permiso de gestión; no hay transiciones de estado obligatorias.

## 5. Rutas de incidentes

| Método y ruta | Entrada | Respuesta normal |
|---|---|---|
| `GET /api/incidentes/` | — | `200`, lista JSON ordenada por `id` ascendente, sin paginación |
| `POST /api/incidentes/` | `title`, `description` | `201`, incidente creado |
| `GET /api/incidentes/{id}/` | `id` entero | `200`, incidente |
| `PATCH /api/incidentes/{id}/` | uno o varios de `status`, `severity`, `internal_notes` | `200`, incidente actualizado |

Respuestas comunes:

| Código | Significado |
|---|---|
| `400` | Error de validación. El cuerpo indica el campo afectado. |
| `401` | Falta el token de acceso o no es válido. |
| `403` | El usuario autenticado no tiene permiso para la operación. |
| `404` | El incidente no existe o no está disponible para el usuario. |
| `405` | Método no disponible. `PUT` y `DELETE` no están habilitados. |

`OPTIONS` y `HEAD` funcionan según el comportamiento estándar de Django REST Framework. No existen rutas de eliminación, búsqueda, exportación ni administración de usuarios.

## 6. Ejemplos de uso permitido

Los ejemplos usan `curl` en una terminal tipo bash. Sustituye `<ACCESS>` por el token obtenido y `{id}` por un identificador existente.

### Registrar un incidente

Cualquier rol.

```bash
curl -s -X POST http://127.0.0.1:8000/api/incidentes/ \
  -H "Authorization: Bearer <ACCESS>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Llamada sospechosa al soporte", "description": "Una persona pide restablecer una clave sin validar su identidad."}'
```

Respuesta `201` para `analyst01`:

```json
{
  "id": 11,
  "title": "Llamada sospechosa al soporte",
  "description": "Una persona pide restablecer una clave sin validar su identidad.",
  "reporter": "analyst01",
  "status": "OPEN",
  "severity": "LOW",
  "internal_notes": "",
  "created_at": "2026-11-28T09:10:02.517843-05:00",
  "updated_at": "2026-11-28T09:10:02.517871-05:00"
}
```

### Listar incidentes

```bash
curl -s http://127.0.0.1:8000/api/incidentes/ \
  -H "Authorization: Bearer <ACCESS>"
```

Devuelve una lista JSON de incidentes con los campos de la sección 4, ordenada por `id`.

### Consultar un incidente

```bash
curl -s http://127.0.0.1:8000/api/incidentes/{id}/ \
  -H "Authorization: Bearer <ACCESS>"
```

### Gestionar un incidente

Roles `ANALYST` y `ADMIN`.

```bash
curl -s -X PATCH http://127.0.0.1:8000/api/incidentes/{id}/ \
  -H "Authorization: Bearer <ACCESS>" \
  -H "Content-Type: application/json" \
  -d '{"status": "IN_PROGRESS", "severity": "HIGH", "internal_notes": "Se contacta al usuario para validar la solicitud."}'
```

Respuesta `200` con el incidente actualizado.

### Error de validación

```bash
curl -s -X POST http://127.0.0.1:8000/api/incidentes/ \
  -H "Authorization: Bearer <ACCESS>" \
  -H "Content-Type: application/json" \
  -d '{"title": ""}'
```

Respuesta `400`:

```json
{"title": ["This field may not be blank."], "description": ["This field is required."]}
```

## 7. Registro de eventos

Cada solicitud a `/api/` genera una línea JSON en la salida estándar con estos campos:

| Campo | Contenido |
|---|---|
| `timestamp` | Fecha y hora UTC de la solicitud finalizada. |
| `request_id` | Identificador único generado por solicitud. |
| `actor` | `username` autenticado mediante el token, o `null`. |
| `method` | Método HTTP. |
| `path` | Ruta sin parámetros de consulta. |
| `object_id` | `id` del incidente cuando la ruta lo incluye, o `null`. |
| `status_code` | Código HTTP de la respuesta. |
| `result` | `allowed` (2xx), `denied` (401/403), `not_found` (404) o `error` (otros). |

Los eventos no contienen cuerpos de solicitud o respuesta, cabeceras, contraseñas, tokens ni notas internas. En `/api/token/` y `/api/token/refresh/` el `actor` es `null`.
