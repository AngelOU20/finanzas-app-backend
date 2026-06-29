# Finanzas App — Backend

API REST para gestión de finanzas personales, construida con Django 6 y Django REST Framework. Implementa autenticación con JWT, gestión de perfil del usuario, navegación dinámica del sidebar, categorías de ingresos/gastos, cuentas financieras (bancarias, efectivo, tarjetas, ahorros), transacciones (ingresos, gastos y transferencias entre cuentas con actualización atómica de balances), presupuestos mensuales por categoría con consumo y status calculados server-side, y objetivos de ahorro con aportes individuales que actualizan progreso atómicamente.

## Stack

| Tecnología            | Versión | Rol                       |
| --------------------- | ------- | ------------------------- |
| Python                | 3.12+   | Lenguaje                  |
| Django                | 6.0     | Framework web             |
| Django REST Framework | 3.17    | API REST                  |
| Simple JWT            | 5.5     | Autenticación JWT         |
| drf-spectacular       | 0.29    | Documentación OpenAPI 3.0 |
| MySQL                 | 8+      | Base de datos             |
| pytest-django         | 4.12    | Runner de tests           |
| django-cors-headers   | 4.9     | CORS para el frontend     |

## Requisitos previos

- Python 3.12+
- MySQL 8+
- pip

## Instalación

```bash
# 1. Clonar el repositorio
git clone <url-del-repo>
cd finanzas-app-backend

# 2. Crear y activar entorno virtual
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
.venv\Scripts\activate           # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus valores (ver sección Variables de entorno)

# 5. Crear la base de datos en MySQL
mysql -u root -p -e "CREATE DATABASE finanzas_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 6. Aplicar migraciones
python manage.py migrate

# 7. Levantar el servidor
python manage.py runserver
```

## Variables de entorno

Copiar `.env.example` como `.env` y completar los valores. El archivo `.env` nunca se sube al repositorio.

| Variable               | Descripción                            | Ejemplo                      |
| ---------------------- | -------------------------------------- | ---------------------------- |
| `ENV_STATE`            | Entorno actual                         | `local` \| `production`      |
| `DEBUG`                | Modo debug                             | `True` (solo en local)       |
| `SECRET_KEY`           | Clave secreta de Django                | `django-insecure-...`        |
| `ALLOWED_HOSTS`        | Hosts permitidos (JSON array)          | `["localhost", "127.0.0.1"]` |
| `CORS_ALLOWED_ORIGINS` | Orígenes del frontend (JSON array)     | `["http://localhost:5173"]`  |
| `DB_NAME`              | Nombre de la base de datos             | `finanzas_db`                |
| `DB_USER`              | Usuario de MySQL                       | `root`                       |
| `DB_PASSWORD`          | Contraseña de MySQL                    | `tu_password`                |
| `DB_HOST`              | Host de MySQL                          | `127.0.0.1`                  |
| `DB_PORT`              | Puerto de MySQL                        | `3306`                       |
| `PASSSUPERUSER`        | Contraseña del superusuario de seeding | `tu_password`                |

## Endpoints

Base URL: `http://localhost:8000/api/v0/`

### Autenticación y cuenta (`/users/`)

| Método   | Endpoint                  | Descripción                               | Auth requerida |
| -------- | ------------------------- | ----------------------------------------- | -------------- |
| `POST`   | `/users/register/`        | Registrar nuevo usuario                   | No             |
| `POST`   | `/users/login/`           | Obtener tokens JWT                        | No             |
| `POST`   | `/users/login/refresh/`   | Renovar access token                      | No             |
| `POST`   | `/users/logout/`          | Invalidar refresh token                   | Si (Bearer)    |
| `GET`    | `/users/me/`              | Obtener perfil del usuario autenticado    | Si (Bearer)    |
| `PATCH`  | `/users/me/`              | Actualizar campos del propio perfil       | Si (Bearer)    |
| `DELETE` | `/users/me/`              | Desactivar (soft-delete) la propia cuenta | Si (Bearer)    |
| `POST`   | `/users/change-password/` | Cambiar la propia contraseña              | Si (Bearer)    |

### Navegación (`/menu/`)

| Método | Endpoint | Descripción                                             | Auth requerida |
| ------ | -------- | ------------------------------------------------------- | -------------- |
| `GET`  | `/menu/` | Menú del sidebar, filtrado server-side por rol del user | Si (Bearer)    |

### Categorías (`/categories/`)

| Método   | Endpoint            | Descripción                                  | Auth requerida |
| -------- | ------------------- | -------------------------------------------- | -------------- |
| `GET`    | `/categories/`      | Listar categorías propias (opt. `?kind=...`) | Si (Bearer)    |
| `POST`   | `/categories/`      | Crear una categoría                          | Si (Bearer)    |
| `GET`    | `/categories/{id}/` | Detalle de una categoría propia              | Si (Bearer)    |
| `PATCH`  | `/categories/{id}/` | Actualizar una categoría propia              | Si (Bearer)    |
| `DELETE` | `/categories/{id}/` | Eliminar una categoría propia                | Si (Bearer)    |

### Cuentas (`/accounts/`)

| Método   | Endpoint          | Descripción                                                          | Auth requerida |
| -------- | ----------------- | -------------------------------------------------------------------- | -------------- |
| `GET`    | `/accounts/`      | Listar cuentas propias (filtros: `?type=`, `?include_archived=true`) | Si (Bearer)    |
| `POST`   | `/accounts/`      | Crear una cuenta                                                     | Si (Bearer)    |
| `GET`    | `/accounts/{id}/` | Detalle de una cuenta propia                                         | Si (Bearer)    |
| `PATCH`  | `/accounts/{id}/` | Actualizar una cuenta propia (incluye archivar/desarchivar)          | Si (Bearer)    |
| `DELETE` | `/accounts/{id}/` | Archivar (soft-delete) una cuenta propia                             | Si (Bearer)    |

### Transacciones (`/transactions/`)

| Método   | Endpoint              | Descripción                                                                          | Auth requerida |
| -------- | --------------------- | ------------------------------------------------------------------------------------ | -------------- |
| `GET`    | `/transactions/`      | Listar transacciones propias (filtros múltiples: ver sección detallada)              | Si (Bearer)    |
| `POST`   | `/transactions/`      | Crear ingreso, gasto o transferencia (actualiza balances atómicamente)               | Si (Bearer)    |
| `GET`    | `/transactions/{id}/` | Detalle de una transacción propia                                                    | Si (Bearer)    |
| `PATCH`  | `/transactions/{id}/` | Actualizar una transacción (reconcilia balances: revierte el viejo, aplica el nuevo) | Si (Bearer)    |
| `DELETE` | `/transactions/{id}/` | Eliminar una transacción (hard delete, revierte el impacto en balances)              | Si (Bearer)    |

### Presupuestos (`/budgets/`)

| Método   | Endpoint                          | Descripción                                                                              | Auth requerida |
| -------- | --------------------------------- | ---------------------------------------------------------------------------------------- | -------------- |
| `GET`    | `/budgets/`                       | Listar presupuestos propios con `consumed`/`remaining`/`status` para `?month=YYYY-MM`    | Si (Bearer)    |
| `POST`   | `/budgets/`                       | Crear un presupuesto mensual para una categoría EXPENSE                                  | Si (Bearer)    |
| `GET`    | `/budgets/{id}/`                  | Detalle de un presupuesto propio (también soporta `?month=`)                             | Si (Bearer)    |
| `PATCH`  | `/budgets/{id}/`                  | Actualizar un presupuesto (incluye pausar con `is_active: false`)                        | Si (Bearer)    |
| `DELETE` | `/budgets/{id}/`                  | Eliminar un presupuesto (hard delete — es configuración, no historial)                   | Si (Bearer)    |
| `GET`    | `/budgets/{id}/transactions/`     | Listar las transacciones que consumen el presupuesto en `?month=YYYY-MM`                 | Si (Bearer)    |

### Objetivos (`/goals/`)

| Método   | Endpoint                                       | Descripción                                                                       | Auth requerida |
| -------- | ---------------------------------------------- | --------------------------------------------------------------------------------- | -------------- |
| `GET`    | `/goals/`                                      | Listar objetivos propios con stats (`percent_completed`, `monthly_pace_needed`...)| Si (Bearer)    |
| `POST`   | `/goals/`                                      | Crear un objetivo de ahorro                                                       | Si (Bearer)    |
| `GET`    | `/goals/{id}/`                                 | Detalle de un objetivo propio                                                     | Si (Bearer)    |
| `PATCH`  | `/goals/{id}/`                                 | Actualizar un objetivo (incluye archivar/desarchivar)                             | Si (Bearer)    |
| `DELETE` | `/goals/{id}/`                                 | Archivar (soft-delete) un objetivo propio                                         | Si (Bearer)    |
| `GET`    | `/goals/{id}/contributions/`                   | Listar aportes del objetivo (historial completo, más recientes primero)           | Si (Bearer)    |
| `POST`   | `/goals/{id}/contributions/`                   | Agregar un aporte (suma a `current_amount` atómicamente)                          | Si (Bearer)    |
| `DELETE` | `/goals/{id}/contributions/{cid}/`             | Eliminar un aporte (revierte el impacto en `current_amount`)                      | Si (Bearer)    |

### Registro — `POST /users/register/`

Limitado a 10 registros por hora por IP. El `role` se asigna siempre como `USER` desde el servidor — no se acepta en el body.

**Request:**

```json
{
  "username": "juliou",
  "first_name": "Julio",
  "last_name": "Ucharima",
  "email": "julio@email.com",
  "password": "MiPassword123!",
  "password_confirm": "MiPassword123!"
}
```

**Response `201`:**

```json
{
  "message": "Usuario creado con éxito",
  "user": {
    "username": "juliou",
    "first_name": "Julio",
    "last_name": "Ucharima",
    "email": "julio@email.com",
    "role": "USER"
  }
}
```

Al crearse un usuario, el backend siembra automáticamente 10 categorías por defecto (6 gastos + 4 ingresos) — ver sección **Categorías**.

### Login — `POST /users/login/`

Limitado a 5 intentos por minuto por IP.

**Request:**

```json
{
  "username": "juliou",
  "password": "MiPassword123!"
}
```

**Response `200`:**

```json
{
  "access": "<access_token>",
  "refresh": "<refresh_token>",
  "user": {
    "id": 1,
    "username": "juliou",
    "email": "julio@email.com",
    "first_name": "Julio",
    "last_name": "Ucharima",
    "role": "USER",
    "is_active": true
  }
}
```

### Refresh — `POST /users/login/refresh/`

**Request:**

```json
{
  "refresh": "<refresh_token>"
}
```

**Response `200`:**

```json
{
  "access": "<nuevo_access_token>",
  "refresh": "<nuevo_refresh_token>"
}
```

### Logout — `POST /users/logout/`

Requiere header `Authorization: Bearer <access_token>`.

**Request:**

```json
{
  "refresh": "<refresh_token>"
}
```

**Response `204`:** sin cuerpo.

### Perfil — `GET /users/me/`

Devuelve los datos del usuario asociado al access token. Útil para que el frontend recupere la identidad tras un refresh de página cuando solo conserva el token en memoria/almacenamiento.

Requiere header `Authorization: Bearer <access_token>`.

**Response `200`:**

```json
{
  "id": 1,
  "username": "juliou",
  "first_name": "Julio",
  "last_name": "Ucharima",
  "email": "julio@email.com",
  "role": "USER",
  "is_active": true,
  "avatar": "avatar-01",
  "phone_number": "+5491112345678",
  "country": "AR",
  "address": "Av. Corrientes 1234",
  "state": "Buenos Aires",
  "city": "Capital Federal",
  "zip_code": "C1043",
  "about": "Apasionado por la inversión y el ahorro a largo plazo.",
  "is_public": true
}
```

El campo `avatar` guarda el **ID** del avatar elegido (ej. `"avatar-01"`); los PNG viven en el frontend (`public/avatars/`). Cadena vacía = mostrar iniciales. El resto de los campos del perfil extendido (contacto, dirección, bio, visibilidad) llegan también con cadena vacía / `false` si el usuario aún no los completó.

### Actualizar perfil — `PATCH /users/me/`

Permite al usuario actualizar campos modificables de su propio perfil. Todos los campos son opcionales (es PATCH parcial), pero también se puede mandar todo a la vez si el frontend tiene un formulario "Guardar perfil".

| Campo          | Reglas                                                                                              |
| -------------- | --------------------------------------------------------------------------------------------------- |
| `username`     | Opcional, único; valida formato (`[\w.@+-]+`); reenviar el mismo valor no rompe la unicidad         |
| `first_name`   | Opcional, permite cadena vacía, máximo 150 chars                                                    |
| `last_name`    | Opcional, permite cadena vacía, máximo 150 chars                                                    |
| `avatar`       | Opcional; debe matchear `^avatar-\d{2}$` (ej. `avatar-03`) o ser cadena vacía para quitar el avatar |
| `phone_number` | Opcional; formato E.164 `^\+\d{8,15}$` (ej. `+5491112345678`) o cadena vacía                        |
| `country`      | Opcional; ISO 3166-1 alpha-2 en mayúsculas (ej. `AR`, `US`, `PE`) o cadena vacía                    |
| `address`      | Opcional, máximo 255 chars                                                                          |
| `state`        | Opcional, máximo 120 chars                                                                          |
| `city`         | Opcional, máximo 120 chars                                                                          |
| `zip_code`     | Opcional, máximo 20 chars                                                                           |
| `about`        | Opcional, máximo 500 caracteres (validación en serializer, no en BD)                                |
| `is_public`    | Opcional, boolean. `true` = perfil visible para otros usuarios                                      |

El `email` y el `role` **no** son editables aquí (el email amerita un flujo de verificación, el role es de administración).

**Request (ejemplo "Guardar perfil" con todo):**

```json
{
  "username": "julio.nuevo",
  "first_name": "Julio",
  "last_name": "Ucharima",
  "avatar": "avatar-07",
  "phone_number": "+5491112345678",
  "country": "AR",
  "address": "Av. Corrientes 1234",
  "state": "Buenos Aires",
  "city": "Capital Federal",
  "zip_code": "C1043",
  "about": "Apasionado por la inversión y el ahorro a largo plazo.",
  "is_public": true
}
```

**Response `200`:** mismo shape que `GET /users/me/` con los valores actualizados.

**Errores `400` típicos:**

- `username`: ya está en uso por otro usuario, o tiene caracteres inválidos.
- `avatar`: el formato no es `avatar-NN`.
- `phone_number`: el teléfono no está en formato E.164.
- `country`: el código no es ISO 3166-1 alpha-2 (2 letras mayúsculas).
- `about`: excede los 500 caracteres.

### Eliminar cuenta — `DELETE /users/me/`

Desactiva la cuenta del usuario autenticado mediante **soft-delete**: marca `is_active=False`, registra `deactivated_at` con el timestamp actual y agrega todos los refresh tokens del usuario a la blacklist. Para confirmar la operación, el cliente debe enviar la contraseña actual en el body — así un access token robado no es suficiente para borrar la cuenta.

Requiere header `Authorization: Bearer <access_token>`.

**Request:**

```json
{
  "password": "MiPassword123!"
}
```

**Response `204`:** sin cuerpo. La cuenta queda desactivada.

**Después del 204:**

- Cualquier request con el access token previo será rechazado con `401` porque `JWTAuthentication` chequea `is_active=True`.
- El refresh tampoco funciona porque los tokens están blacklisteados.
- El usuario no puede volver a iniciar sesión con sus credenciales (cuenta inactiva).
- Las categorías y otros datos del usuario **se mantienen** en BD (el soft-delete preserva el historial).

**Errores `400` típicos:**

- `password`: la contraseña es incorrecta o no se envió.

### Cambiar contraseña — `POST /users/change-password/`

Permite al usuario autenticado cambiar su contraseña. Valida que la contraseña actual sea correcta, que la nueva pase los validadores de Django y que sea distinta de la actual.

Requiere header `Authorization: Bearer <access_token>`.

**Request:**

```json
{
  "old_password": "MiPassword123!",
  "new_password": "OtraPassword456!",
  "new_password_confirm": "OtraPassword456!"
}
```

**Response `204`:** sin cuerpo.

**Errores `400` típicos:**

- `old_password`: la contraseña actual es incorrecta.
- `new_password_confirm`: las contraseñas no coinciden.
- `new_password`: la nueva es igual a la actual o no cumple los validadores (longitud mínima, similar a datos del usuario, demasiado común, solo numérica).

### Menú — `GET /menu/`

Devuelve el menú del sidebar para el usuario autenticado, **filtrado server-side por su rol**. El frontend consume este endpoint para hidratar dinámicamente la navegación.

Los iconos son **keys lógicas** (ej. `"wallet"`, `"tag"`) que el frontend resuelve vía su `ICON_REGISTRY`. Los campos opcionales (`caption`, `info`, `disabled`, `children`) se **omiten** cuando están vacíos para que el payload sea esparso.

Requiere header `Authorization: Bearer <access_token>`.

**Response `200`:**

```json
[
  {
    "subheader": "General",
    "items": [
      { "title": "Inicio", "path": "/", "icon": "home" },
      { "title": "Mi perfil", "path": "/profile", "icon": "user" }
    ]
  },
  {
    "subheader": "Finanzas",
    "items": [
      { "title": "Cuentas", "path": "/cuentas", "icon": "wallet" },
      {
        "title": "Transacciones",
        "path": "/transacciones",
        "icon": "money-bag",
        "children": [
          { "title": "Listado", "path": "/transacciones" },
          { "title": "Nueva", "path": "/transacciones/nueva" }
        ]
      },
      { "title": "Categorías", "path": "/categorias", "icon": "tag" }
    ]
  }
]
```

Las secciones cuyos items quedan todos filtrados por rol se **omiten** del response.

El menú vive en la app `navigation` como datos en BD (modelos `MenuSection` y `MenuItem`) y se administra desde Django admin en `/admin/navigation/`. Soporta un nivel de hijos vía `parent` y campo `visible_to_roles` (JSON) para controlar quién ve cada item.

### Listar categorías — `GET /categories/`

Devuelve las categorías del usuario autenticado, ordenadas por `(kind, name)`.

| Query param | Valores               | Descripción                                   |
| ----------- | --------------------- | --------------------------------------------- |
| `kind`      | `INCOME` \| `EXPENSE` | Filtra solo categorías de ese tipo (opcional) |

**Response `200`:**

```json
[
  {
    "id": 1,
    "name": "Comida",
    "kind": "EXPENSE",
    "icon": "cart",
    "color": "#FF6B6B",
    "created_at": "2026-05-11T01:27:51Z",
    "updated_at": "2026-05-11T01:27:51Z"
  }
]
```

### Crear categoría — `POST /categories/`

| Campo   | Reglas                                                 |
| ------- | ------------------------------------------------------ |
| `name`  | Obligatorio, máx. 64 chars                             |
| `kind`  | Obligatorio: `INCOME` o `EXPENSE`                      |
| `icon`  | Opcional, key lógica del icono                         |
| `color` | Opcional, hex `#RRGGBB` (ej. `#FF6B6B`) o cadena vacía |

La combinación **(user, name, kind)** debe ser única — el mismo nombre puede coexistir como ingreso y gasto (ej. "Préstamo").

**Request:**

```json
{
  "name": "Café",
  "kind": "EXPENSE",
  "icon": "cup",
  "color": "#8B4513"
}
```

**Response `201`:** misma forma que el item del listado.

**Errores `400` típicos:**

- `name`: "Ya tenés una categoría con ese nombre y tipo."
- `color`: "Color inválido. Debe ser hex en formato #RRGGBB."

### Detalle / Actualizar / Eliminar categoría — `/categories/{id}/`

- `GET` → detalle de la categoría.
- `PATCH` → actualiza campos (todos opcionales). Se revalida la unicidad si cambia `name` o `kind`.
- `DELETE` → elimina la categoría. Responde `204` sin cuerpo.

Acceder a una categoría que pertenece a otro usuario responde `404` (no `403`) para no filtrar información sobre su existencia.

### Categorías por defecto

Al crear un usuario, el backend siembra **10 categorías por defecto** vía signal `post_save` sobre el modelo `User`:

| Tipo     | Nombres                                                            |
| -------- | ------------------------------------------------------------------ |
| Gastos   | Comida, Transporte, Vivienda, Salud, Entretenimiento, Otros gastos |
| Ingresos | Salario, Freelance, Inversiones, Otros ingresos                    |

Si la creación de defaults falla, el registro del usuario **igual succede** (el signal loguea el error y continúa). Los usuarios existentes al momento de instalar la app recibieron el set vía data migration `categories/0002_seed_existing_users_defaults`.

### Listar cuentas — `GET /accounts/`

Devuelve las cuentas del usuario autenticado, ordenadas por fecha de creación descendente. **Por defecto excluye las cuentas archivadas** — pasá `?include_archived=true` para incluirlas.

| Query param        | Valores                                   | Descripción                                                  |
| ------------------ | ----------------------------------------- | ------------------------------------------------------------ |
| `type`             | `BANK` \| `CASH` \| `CREDIT` \| `SAVINGS` | Filtra solo cuentas de ese tipo (opcional)                   |
| `include_archived` | `true` \| `false`                         | Si `true`, incluye cuentas con `is_archived=true` (opcional) |

**Response `200`:**

```json
[
  {
    "id": 1,
    "name": "Cuenta sueldo",
    "type": "BANK",
    "currency": "ARS",
    "initial_balance": "1500000.00",
    "current_balance": "1500000.00",
    "icon": "wallet",
    "color": "#52C41A",
    "is_archived": false,
    "created_at": "2026-05-16T10:00:00Z",
    "updated_at": "2026-05-16T10:00:00Z"
  }
]
```

### Crear cuenta — `POST /accounts/`

| Campo             | Reglas                                                                                                     |
| ----------------- | ---------------------------------------------------------------------------------------------------------- |
| `name`            | Obligatorio, máx. 64 chars. Único por usuario                                                              |
| `type`            | Obligatorio: `BANK` \| `CASH` \| `CREDIT` \| `SAVINGS`                                                     |
| `currency`        | Obligatorio: ISO 4217 alpha-3 en mayúsculas (ej. `USD`, `ARS`, `PEN`)                                      |
| `initial_balance` | Opcional, decimal con 2 decimales (default `0`). Se acepta como string para precisión (ej. `"1500000.00"`) |
| `icon`            | Opcional, key lógica del icono                                                                             |
| `color`           | Opcional, hex `#RRGGBB` (ej. `#52C41A`) o cadena vacía                                                     |

**`current_balance` no se acepta del cliente** — se setea automáticamente al valor de `initial_balance` cuando se crea la cuenta. La idea es que el saldo actual sea **derivado**: `initial_balance + sum(transactions)`. Por ahora sin transacciones, ambos quedan iguales; cuando se agregue la app `transactions`, el saldo se actualizará vía movimientos.

**Request:**

```json
{
  "name": "Cuenta sueldo",
  "type": "BANK",
  "currency": "ARS",
  "initial_balance": "1500000.00",
  "icon": "wallet",
  "color": "#52C41A"
}
```

**Response `201`:** misma forma que el item del listado, con `current_balance` igual a `initial_balance`.

**Errores `400` típicos:**

- `name`: "Ya tenés una cuenta con ese nombre."
- `currency`: "La moneda debe ser un código ISO 4217 de 3 letras en mayúsculas..."
- `color`: "Color inválido. Debe ser hex en formato #RRGGBB..."

### Detalle / Actualizar / Archivar cuenta — `/accounts/{id}/`

- **`GET`** → detalle de la cuenta.
- **`PATCH`** → actualiza campos (todos opcionales). `current_balance` **no es editable**; si cambia `initial_balance`, `current_balance` se recalcula automáticamente. Se puede desarchivar con `PATCH {"is_archived": false}`.
- **`DELETE`** → **soft-delete**: marca `is_archived=true`. La cuenta sigue en BD para preservar historia de transacciones futura. Idempotente (volver a `DELETE` una cuenta ya archivada devuelve `204` igual).

Acceder a una cuenta que pertenece a otro usuario responde `404` (no `403`) para no filtrar información sobre su existencia.

**Por qué soft-delete y no hard:** Una vez que aparezcan transacciones, archivar preserva el historial. Si querés un hard delete (por ahora sin transacciones), podés hacerlo desde Django admin.

### Listar transacciones — `GET /transactions/`

Devuelve las transacciones del usuario autenticado con las FKs (`account`, `to_account`, `category`) **expandidas** en el response para evitar round-trips desde el frontend. Ordenadas por `-date, -created_at` (más recientes primero).

Todos los filtros son **opcionales y combinables**:

| Query param  | Tipo                                | Descripción                                                                                    |
| ------------ | ----------------------------------- | ---------------------------------------------------------------------------------------------- |
| `kind`       | `INCOME` \| `EXPENSE` \| `TRANSFER` | Filtra por tipo                                                                                |
| `category`   | int                                 | ID de categoría                                                                                |
| `account`    | int                                 | ID de cuenta. **Matchea tanto cuenta origen como destino** (incluye TRANSFER hacia esa cuenta) |
| `month`      | `YYYY-MM`                           | Atajo para filtrar por mes (ej. `2026-05`)                                                     |
| `year`       | `YYYY`                              | Filtra por año                                                                                 |
| `date_from`  | `YYYY-MM-DD`                        | Fecha mínima inclusive                                                                         |
| `date_to`    | `YYYY-MM-DD`                        | Fecha máxima inclusive                                                                         |
| `amount_min` | decimal                             | Monto mínimo inclusive                                                                         |
| `amount_max` | decimal                             | Monto máximo inclusive                                                                         |
| `tag`        | string                              | Match exacto sobre un tag de la lista                                                          |
| `search`     | string                              | Substring case-insensitive sobre `description`                                                 |
| `include_hidden` | bool                            | Si `true`, incluye tx con `is_hidden=true` (default `false`). Ver sección **Transacciones ocultas** |

**Response `200`:**

```json
[
  {
    "id": 12,
    "kind": "EXPENSE",
    "amount": "350.50",
    "date": "2026-05-16",
    "description": "Almuerzo con cliente",
    "tags": ["trabajo"],
    "is_hidden": false,
    "account": {
      "id": 1,
      "name": "Cuenta sueldo",
      "type": "BANK",
      "currency": "ARS",
      "icon": "wallet",
      "color": "#52C41A"
    },
    "to_account": null,
    "category": {
      "id": 4,
      "name": "Comida",
      "kind": "EXPENSE",
      "icon": "cart",
      "color": "#FF6B6B"
    },
    "created_at": "2026-05-16T12:00:00Z",
    "updated_at": "2026-05-16T12:00:00Z"
  }
]
```

### Crear transacción — `POST /transactions/`

| Campo         | Reglas                                                                                                                                                 |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `account`     | Obligatorio. ID de cuenta propia, **no archivada**                                                                                                     |
| `kind`        | Obligatorio: `INCOME`, `EXPENSE` o `TRANSFER`                                                                                                          |
| `amount`      | Obligatorio. Decimal **positivo**. El signo lo deriva el `kind`                                                                                        |
| `date`        | Obligatorio. Fecha del movimiento en formato `YYYY-MM-DD`                                                                                              |
| `category`    | Requerida para `INCOME`/`EXPENSE`, debe ser de **mismo `kind`**. Debe ser `null` para `TRANSFER`                                                       |
| `to_account`  | Requerida para `TRANSFER`, otra cuenta propia, **misma `currency`** que `account` y **distinta** de `account`. Debe ser `null` para `INCOME`/`EXPENSE` |
| `description` | Opcional, máx. 255 chars                                                                                                                               |
| `tags`        | Opcional. Lista de strings. Máx. 10 tags, cada uno máx. 32 chars. Se hace strip + dedupe automático                                                    |
| `is_hidden`   | Opcional, boolean. Default `false`. Filtro **visual** (no afecta balances ni presupuestos). Ver sección **Transacciones ocultas**                       |

**Comportamiento de balances** (transaccional + locking con `select_for_update`):

| `kind`     | `account.current_balance` | `to_account.current_balance` |
| ---------- | ------------------------- | ---------------------------- |
| `INCOME`   | `+= amount`               | —                            |
| `EXPENSE`  | `-= amount`               | —                            |
| `TRANSFER` | `-= amount`               | `+= amount`                  |

**Request (crear gasto):**

```json
{
  "account": 1,
  "category": 4,
  "kind": "EXPENSE",
  "amount": "350.50",
  "date": "2026-05-16",
  "description": "Almuerzo con cliente",
  "tags": ["trabajo"]
}
```

**Request (crear transferencia entre cuentas propias):**

```json
{
  "account": 1,
  "to_account": 2,
  "kind": "TRANSFER",
  "amount": "100000.00",
  "date": "2026-05-16",
  "description": "Pase a caja de ahorro"
}
```

**Response `201`:** misma forma que el item del listado.

**Errores `400` típicos:**

- `category`: requerida o de tipo distinto al de la transacción
- `to_account`: requerida para transferencias, no puede ser la misma cuenta, o tiene moneda distinta
- `account`: archivada, o pertenece a otro usuario (`PrimaryKeyRelatedField` la oculta del queryset)
- `amount`: no positivo
- `tags`: no es lista, excede los 10, o algún tag pasa los 32 chars

### Detalle / Actualizar / Eliminar transacción — `/transactions/{id}/`

- **`GET`** → detalle con FKs expandidas.
- **`PATCH`** → actualiza campos (todos opcionales). **Reconcilia balances** atómicamente: revierte el impacto del estado viejo y aplica el del nuevo. Si cambia `account`, `to_account`, `kind` o `amount`, las cuentas afectadas se lockean con `select_for_update` para evitar races. Las mismas validaciones cruzadas que en create se aplican contra el estado efectivo (instance + cambios).
- **`DELETE`** → **hard delete**. Elimina la fila y revierte el impacto de balance en las cuentas afectadas.

Acceder a una transacción de otro usuario responde `404` (no `403`).

### Transacciones ocultas (`is_hidden`)

El flag `is_hidden` en `Transaction` es un **filtro puramente visual**: marca una transacción como "no me la muestres en el listado" sin alterar ninguna otra parte del sistema.

**Qué hace:**

- `GET /transactions/` por default **excluye** las tx con `is_hidden=true`. Para verlas, pasar `?include_hidden=true`.
- `is_hidden` se setea/desea via:
  - `POST /transactions/` aceptando el campo (default `false`)
  - `PATCH /transactions/{id}/` con `{"is_hidden": true}` o `false` para toggle
- El response siempre incluye `is_hidden` para que el frontend muestre el estado del toggle.

**Qué NO hace** (importante):

- **No afecta `current_balance`** de las cuentas. Una tx oculta sigue impactando el saldo igual que cualquier otra.
- **No afecta `budget.consumed`**. Si está oculta, sigue sumando al consumo del presupuesto de su categoría.
- **No afecta `compute_account_balance` ni `compute_budget_status`**. Toda lógica financiera ignora `is_hidden`.
- **No se filtra en `/budgets/{id}/transactions/`**: ese endpoint sí muestra las hidden, porque están contando en el `consumed` que ve el usuario y tiene sentido que aparezcan al investigar "por qué dice que gasté X".

**Casos de uso:**

- Una compra vergonzosa que ya no querés ver en la lista, pero el dinero realmente se movió.
- Limpiar el listado visual sin perder integridad de los reportes.

Si una transacción no debería contar para nada (error de carga, duplicado), **usá `DELETE` en vez de ocultar** — el delete revierte balances y elimina la fila.

### Modelo de balances de cuenta

El campo `current_balance` de una cuenta se mantiene actualizado por la app de transacciones:

```
current_balance = initial_balance
                + sum(INCOME donde account=esta)
                - sum(EXPENSE donde account=esta)
                + sum(TRANSFER donde to_account=esta)
                - sum(TRANSFER donde account=esta)
```

**Estrategia incremental:** cada CREATE/UPDATE/DELETE de transacción aplica un **delta** sobre `current_balance` (no recompute desde cero — rápido). El recompute completo (`recompute_account_balance`) se usa en dos casos:

1. Cuando el usuario cambia `initial_balance` de una cuenta vía `PATCH /accounts/{id}/`.
2. Para reconciliación manual si por algún motivo los balances derivaron (función disponible en `transactions.services` para tareas de mantenimiento).

### Listar presupuestos — `GET /budgets/`

Devuelve los presupuestos del usuario autenticado con **campos calculados** server-side para el mes solicitado (`?month=YYYY-MM`, default: mes actual). El frontend no recalcula nada — solo muestra.

| Query param    | Tipo      | Descripción                                                            |
| -------------- | --------- | ---------------------------------------------------------------------- |
| `month`        | `YYYY-MM` | Mes a calcular el consumo. Default: mes actual                         |
| `only_active`  | bool      | Si `true`, oculta los presupuestos pausados (`is_active=false`)        |

**Response `200`:**

```json
[
  {
    "id": 1,
    "category": {
      "id": 4,
      "name": "Comida",
      "kind": "EXPENSE",
      "icon": "cart",
      "color": "#FF6B6B"
    },
    "amount": "500.00",
    "currency": "ARS",
    "period_type": "MONTHLY",
    "warning_threshold": 80,
    "is_active": true,
    "period_month": "2026-05",
    "consumed": "340.00",
    "remaining": "160.00",
    "percent_used": "68.00",
    "status": "ON_TRACK",
    "created_at": "2026-05-01T10:00:00Z",
    "updated_at": "2026-05-01T10:00:00Z"
  }
]
```

**Campos calculados** (read-only, regenerados en cada request):

| Campo          | Significado                                                                                                              |
| -------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `period_month` | Mes efectivamente usado para el cálculo (útil cuando se omite `?month=`)                                                 |
| `consumed`     | Suma de transacciones EXPENSE de esa categoría, en cuentas con la **misma `currency`** que el presupuesto, en ese mes    |
| `remaining`    | `amount - consumed` (puede ser negativo)                                                                                 |
| `percent_used` | `(consumed / amount) * 100` con 2 decimales. **No tiene cap superior** — puede dar >100 si está excedido                 |
| `status`       | `ON_TRACK` (< warning_threshold), `WARNING` (≥ warning_threshold, < 100), `OVER` (≥ 100)                                 |

### Crear presupuesto — `POST /budgets/`

| Campo              | Reglas                                                                                                |
| ------------------ | ----------------------------------------------------------------------------------------------------- |
| `category`         | Obligatoria, ID de una categoría propia con `kind=EXPENSE`                                            |
| `amount`           | Obligatorio, decimal positivo (límite del presupuesto)                                                |
| `currency`         | Obligatorio, ISO 4217 alpha-3 en mayúsculas. Solo se cuentan tx de cuentas con esa misma moneda       |
| `period_type`      | Opcional. Por ahora solo `MONTHLY` (default)                                                          |
| `warning_threshold`| Opcional, entero 1-99. Default `80`. Porcentaje a partir del cual el status pasa a `WARNING`          |
| `is_active`        | Opcional, boolean. Default `true`. Si `false`, el presupuesto queda pausado                           |

Constraint de unicidad: **(user, category, period_type)** — un usuario solo puede tener un presupuesto activo por categoría y período. Para reemplazarlo, editar el existente.

**Request:**

```json
{
  "category": 4,
  "amount": "500.00",
  "currency": "ARS",
  "warning_threshold": 80
}
```

**Response `201`:** misma forma que el item del listado, con los campos calculados para el mes actual.

**Errores `400` típicos:**

- `category`: "Solo se pueden presupuestar categorías de tipo EXPENSE (gasto)." (o no pertenece al user)
- `category`: "Ya tenés un presupuesto activo para esta categoría y período."
- `amount`: "El monto debe ser positivo."
- `currency`: "La moneda debe ser un código ISO 4217 de 3 letras en mayúsculas..."
- `warning_threshold`: fuera del rango 1-99

### Detalle / Actualizar / Eliminar — `/budgets/{id}/`

- **`GET`** → mismo shape que el item del listado. Acepta `?month=` para recalcular `consumed`/`status` para otro mes.
- **`PATCH`** → todos los campos opcionales. Si cambia `category` o `period_type`, se revalida la unicidad. Para **pausar** un presupuesto: `PATCH {"is_active": false}`. Para reactivarlo: `PATCH {"is_active": true}`.
- **`DELETE`** → hard delete. El presupuesto es **configuración**, no historial. Si querés conservarlo, pausalo en lugar de borrarlo.

Acceder a un presupuesto de otro usuario responde `404` (no `403`).

### Transacciones que consumen un presupuesto — `GET /budgets/{id}/transactions/`

Devuelve las transacciones EXPENSE que están sumando al consumo de este presupuesto en el mes solicitado (default: mes actual). Reusa el formato de response de `/transactions/` (FKs expandidas).

Útil para la página de detalle del presupuesto: mostrar exactamente **qué tx están contribuyendo al consumo**.

| Query param | Tipo      | Descripción                                       |
| ----------- | --------- | ------------------------------------------------- |
| `month`     | `YYYY-MM` | Mes a filtrar (default: mes actual)               |

### Listar objetivos — `GET /goals/`

Devuelve los objetivos del usuario autenticado con **stats calculados** server-side para alimentar la card del frontend (radial de progreso, kpis, ritmo necesario).

| Query param         | Tipo   | Descripción                                                                |
| ------------------- | ------ | -------------------------------------------------------------------------- |
| `include_archived`  | bool   | Si `true`, incluye objetivos archivados (default: solo activos)            |

**Response `200`:**

```json
[
  {
    "id": 1,
    "name": "Vacaciones a Cancún",
    "description": "Una semana para diciembre 2026.",
    "target_amount": "5000.00",
    "currency": "USD",
    "current_amount": "3100.00",
    "target_date": "2026-12-01",
    "icon": "plane",
    "color": "#1890FF",
    "linked_account": {
      "id": 2,
      "name": "USD Wallet",
      "type": "SAVINGS",
      "currency": "USD",
      "icon": "piggy-bank",
      "color": "#52C41A"
    },
    "is_archived": false,
    "is_completed": false,
    "remaining": "1900.00",
    "percent_completed": "62.00",
    "months_remaining": "7.00",
    "monthly_pace_needed": "271.43",
    "on_track": true,
    "created_at": "2026-04-01T10:00:00Z",
    "updated_at": "2026-05-16T11:00:00Z"
  }
]
```

**Campos calculados** (read-only, recomputados en cada request):

| Campo                | Significado                                                                                                                          |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `is_completed`       | `current_amount >= target_amount`                                                                                                    |
| `remaining`          | `max(target_amount - current_amount, 0)` — clamped a cero para mostrar "$0 restantes" cuando se supera                                |
| `percent_completed`  | `(current_amount / target_amount) * 100` capeado en 100 para que el radial no overshootee                                            |
| `months_remaining`   | Meses entre hoy y `target_date` (con 2 decimales). `null` si no hay `target_date`                                                    |
| `monthly_pace_needed`| Cuánto/mes hay que aportar para llegar a `target_date`. `0` si completado, `remaining` si la fecha ya pasó. `null` sin `target_date` |
| `on_track`           | `true` si el progreso lineal esperado (desde `created_at` a `target_date`) está cumplido. `null` sin `target_date`                   |

### Crear objetivo — `POST /goals/`

| Campo            | Reglas                                                                                                              |
| ---------------- | ------------------------------------------------------------------------------------------------------------------- |
| `name`           | Obligatorio, máx. 128 chars                                                                                         |
| `target_amount`  | Obligatorio, decimal positivo                                                                                       |
| `currency`       | Obligatorio, ISO 4217 alpha-3 en mayúsculas                                                                         |
| `description`    | Opcional (texto libre)                                                                                              |
| `target_date`    | Opcional, fecha `YYYY-MM-DD`. Sin esta, `monthly_pace_needed` y `on_track` quedan en `null`                         |
| `icon`           | Opcional, key lógica del icono                                                                                      |
| `color`          | Opcional, hex `#RRGGBB`                                                                                             |
| `linked_account` | Opcional, ID de cuenta propia. **Solo visual** — NO sincroniza saldos                                                |

`current_amount` no se acepta del cliente — siempre arranca en `0` y solo cambia vía aportes.

**Request:**

```json
{
  "name": "Vacaciones a Cancún",
  "description": "Una semana para diciembre 2026.",
  "target_amount": "5000.00",
  "currency": "USD",
  "target_date": "2026-12-01",
  "icon": "plane",
  "color": "#1890FF",
  "linked_account": 2
}
```

**Response `201`:** misma forma que el item del listado, con stats para `current_amount=0`.

### Detalle / Actualizar / Archivar objetivo — `/goals/{id}/`

- **`GET`** → detalle con stats expandidas.
- **`PATCH`** → todos los campos opcionales. `current_amount` no se acepta (solo cambia vía aportes). Para archivar/desarchivar: `PATCH {"is_archived": true|false}`.
- **`DELETE`** → soft-delete (marca `is_archived=True`). El objetivo y sus aportes se preservan en BD; usalo cuando completaste o abandonaste un objetivo y querés sacarlo de la lista activa.

Acceder a un objetivo de otro usuario responde `404` (no `403`).

### Aportes — `/goals/{id}/contributions/`

Cada aporte es una **fila separada** (no solo un incremento sobre `current_amount`) para poder mostrar historial con fecha + nota y permitir borrar aportes individuales.

#### `GET /goals/{id}/contributions/`

Historial de aportes del objetivo, ordenado por fecha descendente (más recientes primero). Útil para mostrar la tabla de aportes y armar un mini-chart de evolución.

**Response `200`:**

```json
[
  {
    "id": 12,
    "amount": "300.00",
    "date": "2026-05-15",
    "note": "Bono de mayo",
    "created_at": "2026-05-15T20:00:00Z",
    "updated_at": "2026-05-15T20:00:00Z"
  }
]
```

#### `POST /goals/{id}/contributions/`

Agrega un aporte y suma su `amount` al `current_amount` del objetivo de forma **atómica** (`select_for_update` para evitar races entre aportes concurrentes).

| Campo    | Reglas                                            |
| -------- | ------------------------------------------------- |
| `amount` | Obligatorio, decimal positivo (en la moneda del objetivo) |
| `date`   | Obligatorio, fecha `YYYY-MM-DD` (puede ser pasada o futura) |
| `note`   | Opcional, texto libre                             |

**Request:**

```json
{
  "amount": "300.00",
  "date": "2026-05-15",
  "note": "Bono de mayo"
}
```

**Response `201`:** misma forma que el item del listado del historial.

#### `DELETE /goals/{id}/contributions/{cid}/`

Hard delete del aporte. **Revierte automáticamente** su `amount` del `current_amount` del objetivo (atómico). Útil cuando se cargó un aporte por error.

**Response `204`:** sin cuerpo.

Acceder a un aporte de un objetivo ajeno responde `404`.

## Autenticación JWT

Los tokens se envían en el header HTTP:

```
Authorization: Bearer <access_token>
```

| Token   | Duración   | Rotación                       |
| ------- | ---------- | ------------------------------ |
| Access  | 15 minutos | No (se renueva con refresh)    |
| Refresh | 1 día      | Si (cada uso genera uno nuevo) |

Al hacer logout, el refresh token se agrega a una blacklist y queda inutilizable.

## Throttling

| Scope                | Límite             |
| -------------------- | ------------------ |
| Anónimo (global)     | 50 req/min         |
| Autenticado (global) | 100 req/min        |
| Login                | 5 req/min por IP   |
| Registro             | 10 req/hora por IP |

## Contraseñas

Se aplican los validadores estándar de Django sobre toda contraseña creada o actualizada:

- **Longitud mínima:** 10 caracteres.
- **No similar** al `username`, `first_name`, `last_name` o `email` del usuario.
- **No común:** se rechaza una lista de contraseñas filtradas conocidas.
- **No 100% numérica.**

Estos validadores se aplican tanto en el registro como en el cambio de contraseña.

## Seguridad en producción

Cuando `ENV_STATE=production`, `config/settings.py` activa automáticamente un set de cabeceras y políticas de transporte. Estos settings asumen que el backend está detrás de un reverse proxy (nginx, Cloudflare, etc.) que termina TLS:

| Setting                                                  | Valor                                 | Efecto                                            |
| -------------------------------------------------------- | ------------------------------------- | ------------------------------------------------- |
| `SECURE_SSL_REDIRECT`                                    | `True`                                | Redirige todo HTTP a HTTPS                        |
| `SECURE_PROXY_SSL_HEADER`                                | `("HTTP_X_FORWARDED_PROTO", "https")` | Reconoce HTTPS detrás del proxy                   |
| `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE`           | `True`                                | Cookies solo por HTTPS                            |
| `SECURE_HSTS_SECONDS`                                    | `31536000` (1 año)                    | El navegador recuerda usar solo HTTPS             |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` / `SECURE_HSTS_PRELOAD` | `True`                                | HSTS extendido a subdominios y precarga           |
| `SECURE_CONTENT_TYPE_NOSNIFF`                            | `True`                                | Anti MIME-sniffing                                |
| `X_FRAME_OPTIONS`                                        | `"DENY"`                              | Anti-clickjacking (no embeber en iframes)         |
| `SECURE_REFERRER_POLICY`                                 | `"same-origin"`                       | El header `Referer` solo se envía al mismo origen |

En `local` estos settings no se aplican para no romper el desarrollo sin TLS.

## Documentación interactiva

Con el servidor levantado:

- **Swagger UI:** `http://localhost:8000/api/docs/`
- **ReDoc:** `http://localhost:8000/api/redoc/`
- **OpenAPI schema (JSON):** `http://localhost:8000/api/schema/`

La documentación se sirve con assets locales (sin CDN), via `drf-spectacular-sidecar`.

## Tests

```bash
pytest                              # todos los tests
pytest users/tests/                 # solo la app users
pytest navigation/tests/            # solo la app navigation
pytest categories/tests/            # solo la app categories
pytest accounts/tests/              # solo la app accounts
pytest transactions/tests/          # solo la app transactions
pytest budgets/tests/               # solo la app budgets
pytest goals/tests/                 # solo la app goals
pytest users/tests/test_auth.py     # un archivo específico
pytest -v                           # verbose
pytest -k "test_register"           # filtrar por nombre
```

Los tests usan `factory_boy` para generar datos y sobreescriben los límites de throttling (vía un fixture `autouse` en cada `conftest.py`) para evitar falsos 429 acumulados entre tests. Cada app tiene su propio `tests/conftest.py` con los mismos fixtures (`api_client`, `disable_throttling`).

## Estructura del proyecto

```
finanzas-app-backend/
├── config/
│   ├── settings.py        # Configuración global
│   ├── urls.py            # URLs raíz
│   └── wsgi.py
├── users/                 # Autenticación + perfil del usuario
│   ├── models.py          # Modelo User personalizado (email, role, avatar)
│   ├── views.py           # Vistas (delegan a services)
│   ├── services.py        # Lógica de negocio
│   ├── types.py           # DTOs (dataclasses)
│   ├── schemas.py         # Decoradores OpenAPI
│   ├── factories.py       # Factories para tests
│   ├── admin.py
│   ├── serializers/
│   │   ├── request.py     # Validación de entrada
│   │   └── response.py    # Formato de salida
│   ├── tests/
│   │   ├── conftest.py    # Fixtures (api_client, disable_throttling)
│   │   ├── test_auth.py
│   │   └── test_profile.py
│   └── urls.py
├── navigation/            # Menú dinámico del sidebar
│   ├── models.py          # MenuSection, MenuItem (con jerarquía 1 nivel)
│   ├── services.py        # build_menu_for(user) → filtrado por rol
│   ├── serializers/
│   │   └── response.py
│   ├── views.py           # MenuView (GET)
│   ├── schemas.py
│   ├── admin.py           # Inline + autocomplete
│   ├── factories.py
│   ├── migrations/
│   │   ├── 0001_create_menu_models.py
│   │   ├── 0002_seed_initial_menu.py
│   │   └── 0003_add_categorias_to_menu.py
│   ├── tests/
│   └── urls.py
├── categories/            # Categorías de ingresos / gastos por usuario
│   ├── models.py          # Category(user, name, kind, icon, color)
│   ├── services.py        # CRUD + create_default_categories
│   ├── defaults.py        # Set de categorías por defecto
│   ├── signals.py         # post_save User → sembrar defaults
│   ├── types.py           # CategoryCreateDTO
│   ├── serializers/
│   │   ├── request.py     # Create/Update con validación de color hex
│   │   └── response.py
│   ├── views.py           # ListCreate + Detail (RUD)
│   ├── schemas.py
│   ├── admin.py
│   ├── factories.py
│   ├── migrations/
│   │   ├── 0001_create_category.py
│   │   └── 0002_seed_existing_users_defaults.py
│   ├── tests/
│   └── urls.py
├── accounts/              # Cuentas financieras por usuario
│   ├── models.py          # Account(user, name, type, currency, balances, icon, color)
│   ├── services.py        # CRUD + archive (soft-delete) + balance recalc
│   ├── types.py           # AccountCreateDTO
│   ├── serializers/
│   │   ├── request.py     # Create/Update con validación de currency y color
│   │   └── response.py
│   ├── views.py           # ListCreate + Detail (RUD)
│   ├── schemas.py
│   ├── admin.py
│   ├── factories.py
│   ├── migrations/
│   │   └── 0001_create_account.py
│   ├── tests/
│   └── urls.py
├── transactions/          # Movimientos financieros (INCOME / EXPENSE / TRANSFER)
│   ├── models.py          # Transaction(user, account, to_account, category, kind, amount, date, tags)
│   ├── services.py        # CRUD atómico + balance deltas + recompute (single source of truth)
│   ├── types.py           # TransactionCreateDTO
│   ├── serializers/
│   │   ├── request.py     # Create/Update con validaciones cruzadas kind↔category, transfer↔to_account
│   │   └── response.py    # FKs expandidas (nested account, to_account, category)
│   ├── views.py           # ListCreate (con filtros) + Detail (RUD)
│   ├── schemas.py         # OpenAPI con params de filtros + ejemplos
│   ├── admin.py           # autocomplete + list_filter + date_hierarchy
│   ├── factories.py
│   ├── migrations/
│   │   └── 0001_create_transaction.py
│   ├── tests/
│   └── urls.py
├── budgets/               # Presupuestos mensuales por categoría
│   ├── models.py          # Budget(user, category, amount, currency, period_type, warning_threshold, is_active)
│   ├── services.py        # CRUD + compute_budget_status (consumed/remaining/percent/status)
│   ├── types.py           # BudgetCreateDTO
│   ├── serializers/
│   │   ├── request.py     # Create/Update con validación de category=EXPENSE + unicidad
│   │   └── response.py    # Inyecta computed fields via to_representation con context['month']
│   ├── views.py           # ListCreate + Detail (RUD) + Transactions del budget
│   ├── schemas.py
│   ├── admin.py
│   ├── factories.py
│   ├── migrations/
│   │   └── 0001_create_budget.py
│   ├── tests/
│   └── urls.py
├── goals/                 # Objetivos de ahorro con aportes (Goal + GoalContribution)
│   ├── models.py          # Goal(user, name, target_amount, currency, current_amount, target_date, linked_account)
│   │                      # GoalContribution(goal, amount, date, note)
│   ├── services.py        # CRUD + add/delete contribution atómico + compute_goal_stats + recompute
│   ├── types.py           # GoalCreateDTO, GoalContributionCreateDTO
│   ├── serializers/
│   │   ├── request.py     # Goal create/update + Contribution create
│   │   └── response.py    # Goal con stats inyectados + Contribution simple + linked_account nested
│   ├── views.py           # Goal ListCreate + Detail + ContributionListCreate + ContributionDetail
│   ├── schemas.py
│   ├── admin.py           # GoalAdmin con inline de contributions + GoalContributionAdmin
│   ├── factories.py
│   ├── migrations/
│   │   └── 0001_create_goal_and_contribution.py
│   ├── tests/
│   └── urls.py
├── .env                   # Variables de entorno (no se sube al repo)
├── .env.example           # Plantilla de variables de entorno
├── requirements.txt
└── manage.py
```

## Modelos principales

### `users.User`

Extiende `AbstractUser` de Django con identidad y perfil extendido.

**Identidad:**

| Campo    | Tipo                       | Descripción                                                                 |
| -------- | -------------------------- | --------------------------------------------------------------------------- |
| `email`  | `EmailField` (unique)      | Reemplaza al email base de Django (único)                                   |
| `role`   | `CharField` (choices)      | `ADMIN` o `USER` (default: `USER`)                                          |
| `avatar` | `CharField(max_length=32)` | ID del avatar (ej. `"avatar-01"`); vacío = mostrar iniciales en el frontend |

**Perfil extendido** (todos opcionales, default cadena vacía / `False`):

| Campo          | Tipo                        | Descripción                                                   |
| -------------- | --------------------------- | ------------------------------------------------------------- |
| `phone_number` | `CharField(max_length=32)`  | Teléfono en formato E.164 (ej. `+5491112345678`)              |
| `country`      | `CharField(max_length=2)`   | ISO 3166-1 alpha-2 (ej. `AR`, `US`)                           |
| `address`      | `CharField(max_length=255)` | Dirección                                                     |
| `state`        | `CharField(max_length=120)` | Provincia / Estado                                            |
| `city`         | `CharField(max_length=120)` | Ciudad                                                        |
| `zip_code`     | `CharField(max_length=20)`  | Código postal                                                 |
| `about`        | `TextField`                 | Bio (límite 500 chars validado en el serializer)              |
| `is_public`    | `BooleanField`              | `true` = perfil visible para otros usuarios (default `false`) |

**Estado de la cuenta:**

| Campo            | Tipo                       | Descripción                                                         |
| ---------------- | -------------------------- | ------------------------------------------------------------------- |
| `is_active`      | `BooleanField` (heredado)  | Default `True`. El soft-delete vía `DELETE /me/` lo pone en `False` |
| `deactivated_at` | `DateTimeField` (nullable) | Timestamp del soft-delete. Null = cuenta activa                     |

### `navigation.MenuSection` y `navigation.MenuItem`

Modelan el menú del sidebar como datos editables desde el admin.

| Modelo        | Campos clave                                                                                                                                             |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `MenuSection` | `subheader`, `order`                                                                                                                                     |
| `MenuItem`    | `section`, `parent` (self-FK, 1 nivel), `title`, `path`, `icon`, `caption`, `info`, `disabled`, `order`, `visible_to_roles` (JSON con la lista de roles) |

### `categories.Category`

| Campo        | Tipo                                       | Descripción                                     |
| ------------ | ------------------------------------------ | ----------------------------------------------- |
| `user`       | `ForeignKey(User)`                         | Dueño de la categoría                           |
| `name`       | `CharField(max_length=64)`                 | Nombre visible (ej. "Comida")                   |
| `kind`       | `CharField` (choices: `INCOME`, `EXPENSE`) | Tipo de movimiento                              |
| `icon`       | `CharField`                                | Key lógica del icono (resuelta por el frontend) |
| `color`      | `CharField`                                | Hex `#RRGGBB`, opcional                         |
| `created_at` | `DateTimeField` (auto_now_add)             |                                                 |
| `updated_at` | `DateTimeField` (auto_now)                 |                                                 |

Constraint de unicidad: **(user, name, kind)** — el mismo nombre puede coexistir como ingreso y como gasto.

### `accounts.Account`

| Campo             | Tipo                                                       | Descripción                                                           |
| ----------------- | ---------------------------------------------------------- | --------------------------------------------------------------------- |
| `user`            | `ForeignKey(User)`                                         | Dueño de la cuenta                                                    |
| `name`            | `CharField(max_length=64)`                                 | Nombre visible (ej. "Cuenta sueldo")                                  |
| `type`            | `CharField` (choices: `BANK`, `CASH`, `CREDIT`, `SAVINGS`) | Tipo de cuenta                                                        |
| `currency`        | `CharField(max_length=3)`                                  | ISO 4217 alpha-3 (ej. `USD`, `ARS`)                                   |
| `initial_balance` | `DecimalField(max_digits=14, decimal_places=2)`            | Saldo inicial informado por el usuario al crear la cuenta             |
| `current_balance` | `DecimalField(max_digits=14, decimal_places=2)`            | Saldo actual **derivado** (read-only en API). Hoy = `initial_balance` |
| `icon`            | `CharField`                                                | Key lógica del icono (resuelta por el frontend)                       |
| `color`           | `CharField`                                                | Hex `#RRGGBB`, opcional                                               |
| `is_archived`     | `BooleanField`                                             | `true` → cuenta archivada (soft-delete). Default `false`              |
| `created_at`      | `DateTimeField` (auto_now_add)                             |                                                                       |
| `updated_at`      | `DateTimeField` (auto_now)                                 |                                                                       |

Constraint de unicidad: **(user, name)** — un usuario no puede tener dos cuentas con el mismo nombre. Diferentes usuarios sí pueden tener "Cuenta sueldo" cada uno.

**Modelo de saldos:** `current_balance = initial_balance + sum(transactions afectando esta cuenta)`. La API expone `current_balance` como **read-only** — el cliente no puede modificarlo directamente: cambia indirectamente vía `initial_balance` o vía transacciones (CRUD del módulo `transactions`).

### `transactions.Transaction`

Diseño **single-row** para transferencias: una sola fila representa la operación completa (sale de `account`, entra a `to_account`).

| Campo         | Tipo                                                   | Descripción                                                                   |
| ------------- | ------------------------------------------------------ | ----------------------------------------------------------------------------- |
| `user`        | `ForeignKey(User)`                                     | Dueño de la transacción                                                       |
| `account`     | `ForeignKey(Account, on_delete=PROTECT)`               | Cuenta origen para EXPENSE/TRANSFER; cuenta destino para INCOME               |
| `to_account`  | `ForeignKey(Account, on_delete=PROTECT, null=True)`    | Cuenta destino (solo TRANSFER). Null para INCOME/EXPENSE                      |
| `category`    | `ForeignKey(Category, on_delete=PROTECT, null=True)`   | Categoría del movimiento (solo INCOME/EXPENSE). Null para TRANSFER            |
| `kind`        | `CharField` (choices: `INCOME`, `EXPENSE`, `TRANSFER`) | Tipo de movimiento                                                            |
| `amount`      | `DecimalField(max_digits=14, decimal_places=2)`        | Monto siempre **positivo**. El signo final lo determina `kind`                |
| `date`        | `DateField`                                            | Día efectivo del movimiento                                                   |
| `description` | `CharField(max_length=255)`                            | Descripción libre, opcional                                                   |
| `tags`        | `JSONField` (lista de strings)                         | Máx. 10 tags de 32 chars cada uno. Strip + dedupe automático en el serializer |
| `is_hidden`   | `BooleanField` (default `false`)                       | Filtro **solo visual**. No afecta balances ni budgets. Ver sección **Transacciones ocultas** |
| `created_at`  | `DateTimeField` (auto_now_add)                         |                                                                               |
| `updated_at`  | `DateTimeField` (auto_now)                             |                                                                               |

**`on_delete=PROTECT`** en `account`, `to_account` y `category` impide borrar la entidad referenciada mientras existan transacciones que la usan. Encaja con que las cuentas se soft-deletean (archivan) y las categorías que ya tienen historial no se pueden eliminar sin reasignar.

**Índices:** `(user, -date)`, `(account, -date)`, `category`, `kind` — optimizados para los queries de listado con filtros más comunes.

**Reglas de integridad** (validadas en el serializer):

| Caso       | `category`                | `to_account`           | Otras                                                                       |
| ---------- | ------------------------- | ---------------------- | --------------------------------------------------------------------------- |
| `INCOME`   | requerida, `kind=INCOME`  | `null`                 | —                                                                           |
| `EXPENSE`  | requerida, `kind=EXPENSE` | `null`                 | —                                                                           |
| `TRANSFER` | `null`                    | requerida, ≠ `account` | `account.currency == to_account.currency`. En **create**: ninguna archivada |

**Atomicidad y concurrencia:** los services `create_transaction`, `update_transaction` y `delete_transaction` corren dentro de `@transaction.atomic` y lockean las cuentas afectadas con `select_for_update` ordenado por id (previene deadlocks entre transferencias concurrentes).

### `budgets.Budget`

Presupuesto: límite de gasto en una categoría EXPENSE durante un período. El **consumo es calculado**, no persistido — se computa en cada request agregando transacciones EXPENSE que matchean `(user, category, currency, mes)`.

| Campo               | Tipo                                                  | Descripción                                                                          |
| ------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `user`              | `ForeignKey(User, on_delete=CASCADE)`                 | Dueño del presupuesto                                                                |
| `category`          | `ForeignKey(Category, on_delete=CASCADE)`             | Categoría EXPENSE limitada                                                           |
| `amount`            | `DecimalField(max_digits=14, decimal_places=2)`       | Límite (positivo, > 0)                                                               |
| `currency`          | `CharField(max_length=3)`                             | ISO 4217. Solo cuentan tx de cuentas con esta moneda                                 |
| `period_type`       | `CharField` (choices: `MONTHLY`; futuro WEEKLY/YEARLY)| Por ahora siempre `MONTHLY`                                                          |
| `warning_threshold` | `PositiveIntegerField` (1-99, default 80)             | % a partir del cual el status pasa a `WARNING`                                       |
| `is_active`         | `BooleanField`                                        | Si `false`, el presupuesto está pausado (sigue en la lista pero marcado como tal)    |
| `created_at`        | `DateTimeField` (auto_now_add)                        |                                                                                      |
| `updated_at`        | `DateTimeField` (auto_now)                            |                                                                                      |

Constraint de unicidad: **(user, category, period_type)** — un solo presupuesto por categoría y período.

**Campos calculados** (no se persisten, se inyectan en el response):

- `period_month`: mes efectivamente calculado (string `YYYY-MM`)
- `consumed`: `sum(Transaction.amount where user=X, category=Y, kind=EXPENSE, account.currency=Z, date in mes)`
- `remaining`: `amount - consumed`
- `percent_used`: `(consumed / amount) * 100` con 2 decimales, **sin cap superior**
- `status`: `ON_TRACK` | `WARNING` | `OVER` derivado de `percent_used` vs `warning_threshold`

Esta lógica vive en `budgets.services.compute_budget_status` — single source of truth para que cualquier endpoint o widget (incluyendo futuros del dashboard) la consuma sin recalcular.

### `goals.Goal` y `goals.GoalContribution`

Dos modelos para objetivos de ahorro con historial de aportes.

**`Goal`** — la meta:

| Campo            | Tipo                                                                  | Descripción                                                                |
| ---------------- | --------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `user`           | `ForeignKey(User, on_delete=CASCADE)`                                 | Dueño del objetivo                                                         |
| `name`           | `CharField(max_length=128)`                                           | Nombre visible (ej. "Vacaciones a Cancún")                                 |
| `description`    | `TextField`                                                           | Descripción libre, opcional                                                |
| `target_amount`  | `DecimalField(max_digits=14, decimal_places=2)`                       | Monto objetivo (positivo, > 0)                                             |
| `currency`       | `CharField(max_length=3)`                                             | ISO 4217. Los aportes se asumen en esta moneda                             |
| `current_amount` | `DecimalField(max_digits=14, decimal_places=2)`                       | **Read-only en la API**. Se actualiza vía aportes (delta) o recompute      |
| `target_date`    | `DateField` (nullable)                                                | Fecha objetivo. Si está, se calculan `monthly_pace_needed` y `on_track`    |
| `icon`           | `CharField`                                                           | Key lógica del icono                                                       |
| `color`          | `CharField`                                                           | Hex `#RRGGBB`, opcional                                                    |
| `linked_account` | `ForeignKey(Account, on_delete=SET_NULL, null=True)`                  | **Solo visual.** No sincroniza saldos. `SET_NULL` por si la cuenta se borra |
| `is_archived`    | `BooleanField`                                                        | Soft-delete                                                                |
| `created_at`     | `DateTimeField` (auto_now_add)                                        | Usado como ancla de "ritmo lineal esperado" para `on_track`                |
| `updated_at`     | `DateTimeField` (auto_now)                                            |                                                                            |

**`GoalContribution`** — cada aporte como fila separada:

| Campo        | Tipo                                                  | Descripción                                          |
| ------------ | ----------------------------------------------------- | ---------------------------------------------------- |
| `goal`       | `ForeignKey(Goal, on_delete=CASCADE)`                 | Objetivo al que aporta. Cascade borra aportes huérfanos |
| `amount`     | `DecimalField(max_digits=14, decimal_places=2)`       | Monto del aporte (positivo, > 0)                     |
| `date`       | `DateField`                                           | Día del aporte (pasado o futuro)                     |
| `note`       | `CharField(max_length=255)`                           | Nota opcional                                        |
| `created_at` | `DateTimeField` (auto_now_add)                        |                                                      |
| `updated_at` | `DateTimeField` (auto_now)                            |                                                      |

**Modelo de progreso:** `current_amount = sum(GoalContribution.amount where goal=esta)`. La operatoria normal usa **deltas incrementales** vía `add_contribution` / `delete_contribution` (atómicos, con `select_for_update`). El recompute completo (`recompute_goal_current_amount`) está disponible para reconciliación manual si los valores derivaran.

**Stats derivados** (no se persisten, se inyectan en el response): `is_completed`, `remaining`, `percent_completed`, `months_remaining`, `monthly_pace_needed`, `on_track`. Toda la lógica vive en `goals.services.compute_goal_stats` — single source of truth para que el frontend solo muestre, no calcule.
