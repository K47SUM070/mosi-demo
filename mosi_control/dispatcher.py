from mosi_control.parser import parse
from mosi_control.result import CommandResult


class Dispatcher:
    def __init__(self, controller):
        self.controller = controller

    def dispatch(self, text, source="console"):
        parsed = parse(text, console=source == "console")
        if parsed.kind in ("empty", "generative"):
            return None
        if parsed.kind != "command":
            return CommandResult("ERROR", parsed.error)
        try:
            result = self.controller.execute(parsed.name, parsed.args, source)
            # Deliberately retain only validated command names, never raw inputs.
            result.safe_command = "/" + parsed.name
            return result
        except (ValueError, KeyError):
            return CommandResult("ERROR", "Argumentos inválidos o recurso no disponible. Use /help " + parsed.name)
