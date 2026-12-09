# Política de Privacidad — MOSI ASSIST 4.0 PUBLIC PREVIEW

## Resumen Ejecutivo

**MOSI ASSIST no recopila, transmite ni almacena datos personales en servidores externos.**

- **Sin telemetría obligatoria**: No hay envío automático de uso, métricas, errores.
- **Sin cuentas**: No requiere registro, login, email, identidad.
- **Datos locales**: Todo queda en tu máquina, en directorios que controlas.
- **Red opt-in**: Solo conectas a IA externa si tú lo configuras y autorizas.

---

## Qué Datos Se Generan Localmente

### 1. Base de Datos Principal (`mosi_public_demo.db`)
**Ubicación**: 
- Linux: `~/.local/share/mosi-public-demo/mosi_public_demo.db`
- Windows: `%LOCALAPPDATA%\mosi-public-demo\mosi_public_demo.db`

**Contenido** (SQLite público, sin cifrar):
| Tabla | Qué guarda | Opt-in |
|-------|------------|--------|
| `notes` | Tus notas: título, contenido, categoría, tags, timestamps | Siempre |
| `notes_fts` | Índice full-text FTS5 para búsqueda | Siempre |
| `documents` | Documentos importados: título, contenido, fuente, tipo, metadata | Siempre |
| `documents_fts` | Índice FTS5 documentos | Siempre |
| `missions` | Misiones: ID, título, objetivo, estado, prioridad, progreso, tags | Siempre |
| `mission_tasks` | Subtareas de misiones | Siempre |
| `mission_logs` | Avances/logs de misiones | Siempre |
| `conversation_turns` | **Solo si activas** "Archivar conversaciones" en AI Center | **Opt-in** |
| `authorization_events` | Auditoría Guardian: timestamp, acción, proveedor, riesgo, decisión, alcance, costo | Siempre (solo metadatos) |
| `settings` | Clave/valor de configuración local | Siempre |

**⚠️ Importante**: Esta base de datos **NO está cifrada**. No guardes secretos, claves, passwords, datos médicos, financieros o sensibles en notas, documentos, misiones ni chats archivados.

### 2. Secure Vault (`vault.enc`)
**Ubicación**: Mismo directorio que la BD.

**Contenido**: Solo **tus API Keys** (NVIDIA, OpenAI, etc.) que guardes explícitamente.

**Cifrado**: Fernet (AES-128-CBC + HMAC-SHA256) + PBKDF2 (600k iteraciones).

**Acceso**: Solo tras desbloquear con tu contraseña maestra. Autobloqueo a los 5 min.

### 3. Guardian Audit (`guardian_audit.db`)
**Ubicación**: Mismo directorio.

**Contenido**: Metadatos de autorizaciones (ver SECURITY.md). **Nunca** payloads, claves, prompts.

### 4. QSettings (`settings.ini` / Registro Windows)
**Contenido**: Preferencias UI (tema, fuente, geometría, layout, intro, modalidad IA, especialista, misión activa, borrador compositor).

**Sin datos sensibles**.

### 5. Logs de Aplicación (`logs/`)
**Ubicación**: Subdirectorio `logs/` en el directorio de datos.

**Contenido**: Logs internos de arranque, errores no sensibles, telemetría opcional (psutil).

**Rotación**: Automática, retención configurable.

---

## Qué NO Se Genera Ni Almacena

| Dato | Estado |
|------|--------|
| Tu identidad real (nombre, email, usuario) | ❌ Nunca |
| Historial de navegación web | ❌ Nunca |
| Keystrokes / Grabación de pantalla | ❌ Nunca |
| Archivos fuera del directorio de datos | ❌ Nunca (salvo importación explícita) |
| Métricas de hardware enviadas a terceros | ❌ Nunca |
| Conversaciones con IA en servidores MOSI | ❌ No existen servidores MOSI |
| Fingerprinting / Tracking / Analytics | ❌ Nunca |
| Backups automáticos en nube | ❌ Nunca |

---

## Conectividad de Red — Control Total

### Por Defecto: **SIN RED**
- Modo `DEMO_OFFLINE`: Motor local, cero conexiones salientes.
- Verificado: `netstat -tulnp` / `Get-NetTCPConnection` muestra 0 conexiones MOSI.

### Red Solo Si Tú Configuras:
1. **OpenCode**: Usa CLI local (`opencode --standalone`). Descarga modelos si no los tiene (conexión a registro OpenCode).
2. **NVIDIA NIM**: HTTPS a `https://integrate.api.nvidia.com/v1` **solo tras**:
   - Guardar TU API Key en Vault
   - Click "DESCUBRIR" en AI Center
   - Autorizar en Guardian (ver payload completo)
   - Seleccionar modelo
   - Click "CONECTAR" → Autorizar en Guardian

### Qué Sale de Tu Máquina (Solo en MANUAL/FREE_ONLY)
| Operación | Destino | Qué se envía |
|-----------|---------|--------------|
| Descubrimiento modelos | API proveedor | `GET /v1/models` + `Authorization: Bearer TU_KEY` |
| Inferencia (chat) | API proveedor | `POST /v1/chat/completions` con: modelo, mensajes, max_tokens, stream |
| Streaming | API proveedor | Mismo payload, `Accept: text/event-stream` |

**NUNCA** se envía: Tu Vault, tu BD, tus notas, tus misiones, tu configuración, logs, métricas de hardware.

---

## Derechos del Usuario (RGPD / CCPA / LGPD)

Como todo es local, **tienes control total**:

| Derecho | Cómo ejercerlo |
|---------|----------------|
| **Acceso** | Abre `mosi_public_demo.db` con DB Browser for SQLite |
| **Rectificación** | Edita notas/documentos/misiones en la UI |
| **Supresión** | Panel correspondiente → Eliminar / O borra el directorio completo |
| **Portabilidad** | Export: Notas/Documentos/Misiones → JSON/MD / Chats → JSON/MD |
| **Oposición** | No uses modalidades MANUAL/FREE_ONLY / No guardes API Keys |
| **Limitación** | Modo DEMO_OFFLINE = cero procesamiento externo |
| **Olvido** | `rm -rf ~/.local/share/mosi-public-demo` (Linux) / `Remove-Item -Recurse $env:LOCALAPPDATA\mosi-public-demo` (Windows) |

**No hay "responsable del tratamiento" externo**. Tú eres el único controlador de tus datos.

---

## Menores de Edad

MOSI ASSIST no está dirigido a menores de 13 años. No recopila datos de menores intencionalmente. Si eres padre/tutor y crees que un menor ha guardado datos sensibles, borra el directorio de datos.

---

## Cambios en Esta Política

Cualquier cambio se notificará en:
- `CHANGELOG.md`
- GitHub Releases
- In-app (si se añade futura funcionalidad de red)

La versión vigente es la del repositorio: https://github.com/K47SUM070/mosi-demo/blob/main/PRIVACY.md

---

## Contacto

Para dudas de privacidad: privacy@k47sum070.dev

---

## Anexos: Verificación Técnica

### Verificar Cero Conexiones (DEMO_OFFLINE)
```bash
# Linux
# 1. Inicia MOSI en DEMO_OFFLINE (default)
# 2. En otra terminal:
ss -tulnp | grep -i mosi
# Debe mostrar: (nada)

# Windows PowerShell
# 1. Inicia MOSI en DEMO_OFFLINE
# 2. En otra terminal:
Get-NetTCPConnection -OwningProcess (Get-Process MOSI-DEMO).Id
# Debe mostrar: (nada)
```

### Verificar Qué Se Envía (MANUAL)
1. Activa modalidad MANUAL
2. Conecta proveedor
3. En Guardian: Click "VER PAYLOAD" antes de autorizar
4. Verás JSON completo: modelo, mensajes, max_tokens, stream

### Borrado Total (Derecho al Olvido)
```bash
# Linux
rm -rf ~/.local/share/mosi-public-demo

# Windows PowerShell
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\mosi-public-demo"
```
Esto elimina: BD, Vault, Guardian, Settings, Logs. **Irreversible**.

---

**MOSI ASSIST 4.0 PUBLIC PREVIEW**  
*Your models. Your knowledge. Your intelligence.*  
**Cooperation over competition.**