from dataclasses import dataclass
import shlex
from mosi_control.registry import ALIASES, REGISTRY


@dataclass(frozen=True)
class Parsed:
    kind: str
    name: str = ""
    args: tuple[str, ...] = ()
    error: str = ""


def parse(text, console=False):
    text = text.strip()
    if not text:
        return Parsed("empty")
    if not console and not text.startswith("/"):
        return Parsed("generative")
    try:
        words = shlex.split(text[1:] if text.startswith("/") else text)
    except ValueError:
        return Parsed("invalid", error="Argumentos mal formados; cierre las comillas")
    if not words:
        return Parsed("empty")
    name = ALIASES.get(words[0].casefold())
    if name is None:
        return Parsed("unknown", error="Comando desconocido. Use /help (no se envió a IA)")
    # Never allow credentials in command arguments, including shell-looking tails.
    args = tuple(words[1:])
    if any(any(token in arg.casefold() for token in ("nvapi-", "sk-", "api_key=", "password=", "bearer "))
           for arg in args):
        return Parsed("invalid", error="No se aceptan secretos como argumentos; use diálogos Vault")
    return Parsed("command", name, args)
