"""Contenido inventado exclusivamente para la edición demostrativa."""
BANNER = "DEMO EDITION — OFFLINE — NO AI ENGINE"
PAGES = {
    "modelos": "Ámbar · catálogo ficticio de conversación. Ónice · catálogo ficticio de código.",
    "especialistas": "Lina · análisis de datos. Teo · diagnóstico de aplicaciones.",
    "encomiendas": "E-01 · Preparar una ficha de inventario para la biblioteca Aurora.",
    "misiones": "M-01 · Revisar tres fichas de Aurora, contar los campos incompletos y entregar un resumen.",
    "memoria": "Recuerdo ilustrativo · El equipo Aurora eligió fichas con título, fecha y responsable.",
    "knowledge": "Ficha K-01 · Una mediana es el valor central de una serie ordenada.",
    "guardian": "Solicitud ficticia → revisión de alcance → autorización humana → registro ilustrativo. La simulación termina aquí.",
    "logs": "09:00 · Apertura ficticia de Aurora. 09:01 · Vista previa de ficha K-01.",
    "documentos": "Acta Aurora · Se aprobaron tres fichas de muestra para el taller.",
    "superprompts": "Analista Aurora · Ordená los datos del ejemplo y explicá la mediana.",
    "red": "Mapamundi ilustrativo · El punto Aurora es ficticio.",
    "config": "El modo visual se conserva durante esta sesión.",
}
COMMANDS = dict(zip("help about models specialists hardware status missions memory knowledge guardian benchmark clear exit".split(),
                    "ayuda acerca modelos especialistas equipo estado misiones memoria conocimiento guardian rendimiento limpiar salir".split()))
EXAMPLES = {
    "análisis": "Las fichas tienen 2, 4 y 9 páginas. Ordenadas, el valor central es 4 páginas.",
    "programación": "La expresión Python sum([2, 4, 9]) devuelve 15. El ejemplo es texto estático.",
    "diagnóstico": "Caso Aurora · Una ficha aparece vacía. Revisá el campo título y compará con la plantilla.",
}

class Catalog:
    def common(self):
        return [dict(title=k.capitalize(), category="Aurora", text=k) for k in EXAMPLES]

    def profiles(self):
        return [dict(label="Analista Aurora", description="Análisis ilustrativo", name="aurora")]

    def read_profile(self, name):
        return PAGES["superprompts"] if name == "aurora" else ""

def command(message):
    word = message.strip().casefold().removeprefix("/")
    return next((key for key, alias in COMMANDS.items() if word in (key, alias)), None)

def reply(message, metrics, benchmark):
    key = command(message)
    pages = {"models":"modelos", "specialists":"especialistas", "missions":"misiones",
             "memory":"memoria", "knowledge":"knowledge", "guardian":"guardian"}
    if key in pages:
        return PAGES[pages[key]]
    if key == "help":
        return "\n".join(f"/{k} · /{v}" for k,v in COMMANDS.items())
    if key in ("hardware", "status"):
        return f"{BANNER}\n{metrics}"
    if key == "benchmark":
        return benchmark
    if key == "about":
        return "MOSI ASSIST 3.1.1 CLASSIC © 2026 · UNIVERSAL INTELLIGENCE · K47SUM070. Cooperation over competition."
    if message.startswith("/"):
        return "Comando desconocido. Consultá /ayuda."
    for topic, example in EXAMPLES.items():
        if topic in message.casefold():
            return example
    return "Hola desde Aurora. Elegí análisis, programación o diagnóstico para recorrer un caso ilustrativo."

SPECIALISTS = [("lina", "Lina", "Análisis de datos ficticios"),
               ("teo", "Teo", "Diagnóstico ilustrativo")]

def model_rows():
    return [dict(name="ambar", label="Ámbar", detail="Conversación ilustrativa"),
            dict(name="onice", label="Ónice", detail="Código de ejemplo")]
