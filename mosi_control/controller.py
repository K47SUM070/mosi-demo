"""One administrative controller for GUI, chat and console. No shell execution."""
import json
from PyQt6.QtCore import QObject, pyqtSignal
from mosi_control.dispatcher import Dispatcher
from mosi_control.registry import REGISTRY, ALIASES
from mosi_control.result import CommandResult
from providers.router import Modality
from providers.base import ProviderConfig, ProviderStatus
from mosi_security.vault import vault
from mosi_control.availability import AvailabilityStore


class ControlController(QObject):
    changed = pyqtSignal(dict)
    result_ready = pyqtSignal(object)

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.router = window.router
        self.dispatcher = Dispatcher(self)
        self.events = []
        self.profile_manager = None
        self.availability = AvailabilityStore(window.controller.database)
        self.router.provider_added = self.availability.configure
        for provider in self.router.registry.get_all_providers():
            self.availability.configure(provider)
        vault.add_change_listener(self.availability.credential_changed)

    def run(self, text, source="console"):
        result = self.dispatcher.dispatch(text, source)
        if result:
            self.events.append({"status": result.status, "command": result.safe_command,
                                "message": result.message})
            self.events = self.events[-100:]
            self.result_ready.emit(result)
        return result

    def snapshot(self):
        w = self.window
        p = self.router.get_active_provider()
        return {"modality": self.router.modality.value, "provider": p.provider_type if p else None,
                "model": p.config.model if p else None, "engine": w.ai.state.value,
                "guardian_pending": w.controller.guardian.get_pending_count(),
                "vault": "locked" if vault.is_locked() else "unlocked",
                "session": w.controller.session_id, "profile": getattr(w, "_current_profile", "General"),
                "specialist": w._current_specialist, "visual_mode": w._mode,
                "mission": w._active_mission, "page": w.current_page}

    def notify(self):
        self.changed.emit(self.snapshot())

    def set_modality(self, value):
        aliases = {"offline": "demo_offline", "free": "free_only", "manual": "manual", "online": "manual"}
        value = aliases.get(value, value)
        modality = Modality(value)
        if modality in (Modality.AUTO, Modality.COUNCIL):
            return CommandResult("BLOCKED", "AUTO/COUNCIL: política de selección/límites no validada; no se efectuó I/O")
        w = self.window
        w._on_cancel()
        self.router.set_modality(modality)
        if modality == Modality.DEMO_OFFLINE:
            self.router.set_active_provider("demo-default")
        combo = w.ai_center.modality_combo
        combo.blockSignals(True)
        combo.setCurrentIndex(combo.findData(modality.value))
        combo.blockSignals(False)
        w._sync_ai_state()
        self.notify()
        return CommandResult("OK", "Modalidad: " + modality.value + ". No autoriza conexión ni inferencia.")

    def provider(self, value):
        p = self.router.get_provider(value)
        candidates = self.router.registry.get_provider_by_type(value)
        p = p or (candidates[0] if candidates else None)
        if not p:
            raise ValueError()
        return p

    def add_provider(self, kind):
        if kind not in ("nvidia", "opencode", "openai", "anthropic", "ollama", "gemini", "openrouter", "codex"):
            raise ValueError()
        if kind in ("gemini", "openrouter", "codex"):
            return CommandResult("BLOCKED", kind + ": NO IMPLEMENTADO; no conexión anunciada")
        existing = self.router.registry.get_provider_by_type(kind)
        if existing:
            return CommandResult("INFO", "Proveedor ya configurado: " + kind)
        self.router.add_provider(ProviderConfig(kind + "-1", kind.upper(), kind))
        self.window.ai_center._save_configs()
        self.window.ai_center._refresh_status()
        self.notify()
        return CommandResult("OK", "Proveedor configurado, no conectado: " + kind)

    def select_model(self, value):
        w = self.window
        if value == "demo":
            w._on_cancel()
            self.router.set_active_provider("demo-default")
        else:
            matches = [m for m in self.router.get_available_models()
                       if value in (m["id"], f"{m['provider_id']}::{m['id']}")]
            if len(matches) != 1:
                return CommandResult("ERROR", "Modelo ausente o ambiguo; recupere un catálogo autorizado y use su ID")
            m = matches[0]
            w._on_cancel()
            self.router.get_provider(m["provider_id"]).config.model = m["id"]
            self.router.set_active_provider(m["provider_id"])
            w.ai_center._save_configs()
        w._sync_ai_state()
        self.notify()
        return CommandResult("OK", "Modelo seleccionado (sin inferencia)", self.snapshot())

    def connect(self, value):
        p = self.provider(value)
        if self.router.modality != Modality.MANUAL:
            return CommandResult("BLOCKED", "Conexión requiere MANUAL; use /manual. OFFLINE no permite red.")
        if self.window._processing:
            return CommandResult("BLOCKED", "Solicitud en curso; cancele antes de conectar")
        if p.provider_type not in ("nvidia", "opencode", "ollama"):
            return CommandResult("BLOCKED", p.provider_type + ": NO IMPLEMENTADO; credencial no equivale a conexión")
        self.window._discover_provider(p.config.id)
        return CommandResult("AUTH", "Guardian requiere autorización para esta operación; todavía no se enviaron datos")

    def execute(self, name, args, source):
        w = self.window
        a = list(args)
        if name == "help":
            if len(a) > 1:
                raise ValueError()
            specs = [REGISTRY[ALIASES.get(a[0], a[0])]] if a else list(REGISTRY.values())
            return CommandResult("INFO", "COMANDOS DISPONIBLES · MOSI CONTROL CENTER",
                                 [{"name": s.name, "syntax": s.syntax, "description": s.description,
                                   "aliases": s.aliases, "availability": s.availability,
                                   "permissions": s.permissions} for s in specs])
        if name in ("manual", "free", "offline", "online", "mode"):
            if name == "mode" and not a:
                return CommandResult("INFO", "Modalidad actual", {"mode": self.router.modality.value})
            if (name == "mode" and len(a) != 1) or (name != "mode" and a):
                raise ValueError()
            value = a[0].casefold() if name == "mode" else name
            value = {"sin-red": "offline", "gratis": "free", "en-linea": "online"}.get(value, value)
            if value == "online":
                choices = [p for p in self.router.registry.get_all_providers()
                           if p.provider_type in ("nvidia", "ollama") and p.config.enabled
                           and hasattr(p, "validate_completion")]
                if not choices:
                    return CommandResult("BLOCKED", "ONLINE requiere proveedor con transporte implementado (nvidia, ollama). Use /provider add nvidia. No conecta automáticamente.")
                self.router.set_active_provider(choices[0].config.id)
            return self.set_modality(value)
        if name == "providers" or name == "provider" and (not a or a == ["status"]):
            if name == "providers" and a:
                raise ValueError()
            return CommandResult("INFO", "Proveedores: configurado no significa inferencia validada",
                                 self.router.list_providers())
        if name == "provider":
            if len(a) != 2 or a[0] != "add":
                raise ValueError()
            return self.add_provider(a[1].casefold())
        if name == "connect":
            if len(a) > 1:
                raise ValueError()
            if not a:
                w.navigate("modelos")
                return CommandResult("INFO", "Seleccione proveedor; ninguna conexión automática")
            return self.connect(a[0])
        if name == "disconnect":
            if len(a) > 1:
                raise ValueError()
            p = self.provider(a[0]) if a else self.router.get_active_provider()
            w._on_cancel()
            p.set_status(ProviderStatus.DISCONNECTED)
            w._update_model_lists()
            w.ai_center._refresh_status()
            self.notify()
            return CommandResult("OK", "Proveedor desconectado; conexiones de solicitud canceladas")
        if name in ("models", "model"):
            if name == "models":
                if len(a) > 1:
                    raise ValueError()
                w.navigate("modelos")
                rows = self.router.get_available_models()
                if a:
                    rows = [m for m in rows if m["provider"] == a[0] or a[0] == "local" and m["provider"] in ("ollama", "demo")]
                return CommandResult("INFO", "Catálogo recuperado (sin descubrimiento automático)", rows)
            if len(a) != 1:
                raise ValueError()
            if a[0] in ("current", "info"):
                data = self.snapshot()
                data["catalogue_metadata"] = [m for m in self.router.get_available_models()
                                              if m["id"] == data["model"]]
                return CommandResult("INFO", "Modelo actual; transporte textual solamente", data)
            if a[0] == "refresh":
                return self.connect(self.router.get_active_provider().config.id)
            return self.select_model(a[0])
        if name == "guardian":
            if len(a) > 1 or a and a[0] not in ("status", "pending", "revoke"):
                raise ValueError()
            if a == ["revoke"]:
                w._revoke_permissions()
                return CommandResult("OK", "Permisos revocados")
            w.navigate("guardian")
            return CommandResult("INFO", "Guardian obligatorio",
                                 {"stats": w.controller.guardian.get_stats(),
                                  "pending": w.controller.guardian.external_pending_metadata()})
        if name in ("vault", "vault_status"):
            if not a or a == ["status"]:
                if not a:
                    w.navigate("vault")
                return CommandResult("INFO", "Vault", {"state": "locked" if vault.is_locked() else "unlocked"})
            if a == ["unlock"]:
                w.vault_panel._unlock_vault()
            elif a == ["lock"]:
                vault.lock_vault()
                w.vault_panel._update_ui()
            elif a == ["list"]:
                return CommandResult("INFO", "Nombres de credenciales (sin valores)",
                                     [] if vault.is_locked() else vault.list_secrets())
            elif len(a) == 2 and a[0] == "add" and a[1] in ("nvidia", "openai", "anthropic"):
                w.vault_panel.add_provider_credential(a[1])
            else:
                raise ValueError()
            return CommandResult("INFO", "Operación Vault en diálogo seguro; nunca argumentos secretos")

        if name == "vault_create":
            w.vault_panel._create_vault()
            return CommandResult("OK", "Asistente de creación abierto")

        if name == "vault_unlock":
            w.vault_panel._unlock_vault()
            return CommandResult("OK", "Diálogo de desbloqueo abierto")

        if name == "vault_lock":
            vault.lock_vault()
            w.vault_panel._update_ui()
            return CommandResult("OK", "Vault bloqueado")

        if name == "vault_recovery":
            if not a or a == ["status"]:
                w.vault_panel._open_recovery_center()
                return CommandResult("OK", "Recovery Center abierto")
            if a == ["setup"]:
                if vault.is_locked():
                    raise ValueError("Vault debe estar desbloqueado para configurar recuperación")
                w.vault_panel._open_recovery_center()
                return CommandResult("OK", "Setup de recuperación abierto")
            if a == ["recover"]:
                w.vault_panel._unlock_vault()
                return CommandResult("OK", "Diálogo de recuperación abierto")
            if a == ["regenerate"]:
                if vault.is_locked():
                    raise ValueError("Vault debe estar desbloqueado para regenerar clave")
                w.vault_panel._open_recovery_center()
                return CommandResult("OK", "Regeneración de clave abierta")
            if a == ["revoke"]:
                if vault.is_locked():
                    raise ValueError("Vault debe estar desbloqueado para revocar clave")
                w.vault_panel._open_recovery_center()
                return CommandResult("OK", "Revocar clave abierta")
            raise ValueError("Subcomando recovery: status|setup|recover|regenerate|revoke")

        if name == "vault_password":
            if a == ["reset"]:
                w.vault_panel._unlock_vault()
                return CommandResult("OK", "Diálogo de reset de contraseña abierto")
            w.vault_panel._change_password()
            return CommandResult("OK", "Diálogo de cambio de contraseña abierto")

        if name == "vault_reset":
            w.vault_panel._unlock_vault()
            return CommandResult("OK", "Diálogo de reinicialización de emergencia abierto")
        pages = {"home": "inicio", "terminal": "terminal", "memory": "memoria", "knowledge": "knowledge",
                 "missions": "misiones", "tools": "herramientas", "settings": "config",
                 "hardware": "hardware", "storage": "disco", "logs": "logs"}
        if name in pages:
            if a:
                raise ValueError()
            w.navigate(pages[name])
            self.notify()
            return CommandResult("OK", "Navegación: " + name)
        if name in ("profiles", "profile", "specialists", "specialist", "team"):
            if not self.profile_manager:
                return CommandResult("BLOCKED", "Profile Manager pendiente de fase C")
            return self.profile_manager.command(name, a)
        if name == "debug":
            if len(a) > 1 or a and a[0] not in ("status", "events", "page", "float", "dock"):
                raise ValueError()
            if a == ["status"]:
                return CommandResult("INFO", "Estado del motor", self.snapshot())
            if a == ["events"]:
                return CommandResult("INFO", "Eventos administrativos (sin prompts)", self.events[-30:])
            w.show_control(a[0] if a else "dock")
            return CommandResult("OK", "MOSI CONTROL CENTER")
        if name in ("classic", "workspace", "command"):
            if a:
                raise ValueError()
            w.set_mode(name)
            self.notify()
            return CommandResult("OK", "Modo visual: " + name)
        if name in ("status", "version", "benchmark", "about"):
            if a:
                raise ValueError()
            from ui3.version import SHORT
            data = self.snapshot()
            data.update(version=SHORT, benchmark=w.benchmark)
            return CommandResult("INFO", "Diagnóstico local; no red, no claves, no archivos privados", data)
        if name == "doctor":
            if a:
                raise ValueError()
            from ui3.version import SHORT
            from mosi_security.vault import vault
            snap = self.snapshot()
            lines = [f"MOSI NEXUS DOCTOR v{SHORT}", ""]
            checks = []
            
            # Aplicación
            checks.append(("Aplicación", "OK"))
            
            # Controlador
            checks.append(("Controlador", "OK"))
            
            # Router
            checks.append(("Router", "OK"))
            
            # Vault
            vault_state = "BLOQUEADO" if vault.is_locked() else "DESBLOQUEADO"
            checks.append((f"Vault: {vault_state}", "OK" if not vault.is_locked() else "ACTION"))
            
            # Proveedor activo
            p = self.router.get_active_provider()
            prov_name = p.provider_type.upper() if p else "NINGUNO"
            checks.append((f"Proveedor: {prov_name}", "OK" if p and p.provider_type != "demo" else "WARN"))
            
            # Modelo
            model = p.config.model if p else "N/A"
            checks.append((f"Modelo: {model}", "OK" if model != "demo-offline" and model != "N/A" else "ACTION"))
            
            # Guardian
            g_pending = w.controller.guardian.get_pending_count()
            checks.append((f"Guardian: {'PENDIENTES: '+str(g_pending) if g_pending else 'OK'}", "OK"))
            
            # Perfil
            checks.append((f"Perfil: {w._current_profile}", "OK"))
            
            # Modo visual
            checks.append((f"Modo visual: {w._mode}", "OK"))
            
            # Próximo paso
            next_step = "Desbloquear Vault" if vault.is_locked() else \
                        ("Seleccionar modelo real" if (not p or p.provider_type == "demo") else \
                        ("Autorizar catálogo NVIDIA" if self.router.modality.value != "demo_offline" and p and p.provider_type == "nvidia" and p.status.value != "connected" else "Listo"))
            checks.append((f"Próximo paso: {next_step}", "INFO"))
            
            for label, status in checks:
                lines.append(f"  [{status}] {label}")
            lines.append("")
            lines.append("Use /help para lista completa de comandos.")
            lines.append(f"Versión: {SHORT} · {w.benchmark}")
            return CommandResult("INFO", "MOSI NEXUS DOCTOR", {"checks": [{"label": l, "status": s} for l, s in checks], "next_step": next_step})
        if name == "clear":
            if a:
                raise ValueError()
            if source == "console":
                w.console.clear()
            else:
                w.chat.clear()
            return CommandResult("OK", "Pantalla limpiada")
        if name in ("restart", "exit", "export"):
            if a:
                raise ValueError()
            if name == "restart":
                w._reset_conversation()
                w.chat.clear()
            elif name == "exit":
                w.close()
            else:
                w.chat._export()
            return CommandResult("OK", "Operación local: " + name)
        if name in ("scenario", "guide"):
            if name == "guide" and a or len(a) > 1:
                raise ValueError()
            text, _ = w.controller.engine.process("/" + name + (" " + a[0] if a else ""), "", "")
            return CommandResult("INFO", text)
        raise ValueError()
