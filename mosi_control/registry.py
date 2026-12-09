"""Single source for parsing, completion, help and generated command reference."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Command:
    name: str
    aliases: tuple[str, ...]
    category: str
    description: str
    syntax: str
    arguments: str = ""
    examples: tuple[str, ...] = ()
    permissions: str = "local; sin shell"
    availability: str = "IMPLEMENTADO"
    handler: str = "execute"


def make_registry():
    commands = {}
    def add(name, aliases, category, desc, args="", permissions="local; sin shell", availability="IMPLEMENTADO"):
        commands[name] = Command(name, tuple(aliases.split()), category, desc,
                                 "/" + name + (" " + args if args else ""), args,
                                 ("/" + name,), permissions, availability)
    add("help", "ayuda manual-de-comandos", "Ayuda", "Referencia interactiva desde este registro", "[COMANDO]")
    add("mode", "modo modalidad", "Motor", "Consultar/cambiar modalidad sin conceder red", "[manual|free|offline|online|auto|council]")
    for name, aliases in (("manual", "seleccion-manual"), ("free", "gratis gratuito"),
                          ("offline", "sin-red desconectado"), ("online", "en-linea")):
        add(name, aliases, "Motor", "Seleccionar modalidad " + name)
    add("providers", "proveedores", "IA", "Listar estado real de proveedores")
    add("provider", "proveedor", "IA", "Consultar o añadir proveedor", "[status|add TIPO]")
    add("connect", "conectar", "IA", "Descubrir catálogo/detectar proveedor bajo Guardian", "[PROVEEDOR]", "Guardian por operación; no inferencia automática")
    add("disconnect", "desconectar", "IA", "Cancelar y desconectar proveedor", "[PROVEEDOR]")
    add("models", "modelos", "IA", "Mostrar catálogo recuperado, nunca inventado", "[PROVEEDOR|local]")
    add("model", "modelo", "IA", "Elegir modelo del catálogo o consultar/refrescar", "ID|current|info|refresh", "refresh requiere Guardian")
    add("profiles", "perfiles", "Perfiles", "Abrir el gestor de perfiles genéricos")
    add("profile", "perfil", "Perfiles", "Gestionar perfil y preferencias sin elevar permisos", "current|select NOMBRE|new|edit|reset")
    add("specialists", "especialistas", "Perfiles", "Abrir perfiles/especialistas")
    add("specialist", "especialista", "Perfiles", "Elegir especialista", "select NOMBRE")
    add("guardian", "", "Seguridad", "Estado, pendientes y revocación de permisos", "[status|pending|revoke]")
    add("vault", "boveda", "Seguridad", "Gestión enmascarada de credenciales propias",
        "[status|unlock|lock|list|add PROVEEDOR|create|recovery|password|reset]",
        "Sólo diálogos; nunca secretos en argumentos")
    add("vault_status", "", "Seguridad", "Estado del Vault", "", "alias de /vault status")
    add("vault_create", "boveda-crear", "Seguridad", "Crear Vault nuevo con asistente", "", "abre asistente gráfico")
    add("vault_unlock", "boveda-desbloquear", "Seguridad", "Desbloquear Vault", "", "abre diálogo con opción de recuperación")
    add("vault_lock", "boveda-bloquear", "Seguridad", "Bloquear Vault", "")
    add("vault_recovery", "boveda-recuperacion", "Seguridad", "Recovery Center completo", "[setup|status|recover|regenerate|revoke]", "requiere Vault desbloqueado o clave de recuperación")
    add("vault_password", "boveda-contraseña", "Seguridad", "Cambiar contraseña maestra", "[reset]", "reset requiere clave de recuperación")
    add("vault_reset", "boveda-reiniciar", "Seguridad", "Reinicialización de emergencia", "", "requiere clave de recuperación; borra contraseña, mantiene secretos")
    for name, aliases, desc in (
        ("home", "inicio", "Inicio"), ("terminal", "chat", "Conversación"),
        ("memory", "memoria notes notas note nota", "Memoria local"),
        ("knowledge", "conocimiento import importar", "Documentos locales"),
        ("missions", "misiones", "Misiones"), ("tools", "herramientas", "Herramientas locales"),
        ("settings", "config configuracion configuración", "Preferencias"),
        ("hardware", "equipo", "Métricas"), ("storage", "disco", "Disco"),
        ("logs", "registros", "Eventos locales")):
        add(name, aliases, "Navegación", desc)
    add("debug", "depurador", "Control", "MOSI CONTROL CENTER", "[status|events|page|float|dock]")
    for name in ("classic", "workspace", "command"):
        add(name, "", "Vista", "Seleccionar modo visual " + name)
    for name, aliases, desc in (
        ("doctor", "diagnostico diagnóstico", "Diagnóstico seguro sin red ni secretos"),
        ("status", "estado", "Estado compartido"), ("version", "versiones", "Versión/edición"),
        ("benchmark", "rendimiento", "Mediciones locales informadas, sin carga pesada"),
        ("clear", "limpiar", "Limpiar la pantalla de origen"),
        ("restart", "reiniciar new nuevo", "Nueva sesión conservando preferencias; no relanza procesos"),
        ("exit", "salir", "Cerrar aplicación de forma controlada"),
        ("export", "exportar", "Exportar conversación local explícitamente"),
        ("about", "acerca", "Identidad y límites de esta edición"),
        ("team", "equipo-ia", "Perfiles genéricos"),
        ("guide", "guia guía", "Guía offline"), ("scenario", "escenario", "Escenario DEMO local")):
        add(name, aliases, "Local", desc, "[TEMA]" if name == "scenario" else "")
    return commands


REGISTRY = make_registry()
ALIASES = {alias: spec.name for spec in REGISTRY.values() for alias in (spec.name, *spec.aliases)}


def reference():
    lines = ["# MOSI COMMAND REFERENCE", "", "Comandos internos: nunca shell ni consultas generativas.", ""]
    for spec in REGISTRY.values():
        lines += [f"## /{spec.name}", spec.description, "", f"`{spec.syntax}`",
                  f"Alias: {', '.join(spec.aliases) or '—'}",
                  f"Categoría: {spec.category}. Disponibilidad: {spec.availability}.",
                  f"Requisitos: {spec.permissions}.", ""]
    return "\n".join(lines)
