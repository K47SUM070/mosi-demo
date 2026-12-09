from dataclasses import dataclass, field


@dataclass
class CommandResult:
    status: str
    message: str
    data: object = field(default_factory=dict)
    safe_command: str = ""

    def text(self):
        import json
        detail = "\n" + json.dumps(self.data, ensure_ascii=False, indent=2) if self.data else ""
        return f"[{self.status}] {self.message}{detail}"
