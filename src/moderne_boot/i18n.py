import os
from pathlib import Path

TEXTS = {
    "fr": {
        "title": "Choisissez un système", "timeout": "Démarrage automatique dans %d s",
        "hints": "↑ ↓ choisir   ·   Entrée démarrer   ·   e éditer   ·   c console",
        "reboot": "Redémarrer", "shutdown": "Éteindre", "theme": "Thème",
        "adv": "options avancées", "rec": "récupération", "mem": "Test mémoire", "ser": "série",
        "uefi": "Paramètres UEFI", "light": "Clair", "snap": "Instantanés", "contrast": "Contraste élevé",
    },
    "es": {
        "title": "Elige un sistema", "timeout": "Arranque automático en %d s",
        "hints": "↑ ↓ elegir   ·   Intro arrancar   ·   e editar   ·   c consola",
        "reboot": "Reiniciar", "shutdown": "Apagar", "theme": "Tema",
        "adv": "opciones avanzadas", "rec": "recuperación", "mem": "Prueba de memoria", "ser": "serie",
        "uefi": "Ajustes UEFI", "light": "Claro", "snap": "Instantáneas", "contrast": "Alto contraste",
    },
    "de": {
        "title": "System auswählen", "timeout": "Automatischer Start in %d s",
        "hints": "↑ ↓ wählen   ·   Enter starten   ·   e bearbeiten   ·   c Konsole",
        "reboot": "Neustart", "shutdown": "Herunterfahren", "theme": "Design",
        "adv": "erweiterte Optionen", "rec": "Wiederherstellung", "mem": "Speichertest", "ser": "seriell",
        "uefi": "UEFI-Einstellungen", "light": "Hell", "snap": "Snapshots", "contrast": "Hoher Kontrast",
    },
    "it": {
        "title": "Scegli un sistema", "timeout": "Avvio automatico tra %d s",
        "hints": "↑ ↓ scegli   ·   Invio avvia   ·   e modifica   ·   c console",
        "reboot": "Riavvia", "shutdown": "Spegni", "theme": "Tema",
        "adv": "opzioni avanzate", "rec": "ripristino", "mem": "Test della memoria", "ser": "seriale",
        "uefi": "Impostazioni UEFI", "light": "Chiaro", "snap": "Snapshot", "contrast": "Alto contrasto",
    },
    "pt": {
        "title": "Escolha um sistema", "timeout": "Inicialização automática em %d s",
        "hints": "↑ ↓ escolher   ·   Enter iniciar   ·   e editar   ·   c console",
        "reboot": "Reiniciar", "shutdown": "Desligar", "theme": "Tema",
        "adv": "opções avançadas", "rec": "recuperação", "mem": "Teste de memória", "ser": "série",
        "uefi": "Configurações UEFI", "light": "Claro", "snap": "Snapshots", "contrast": "Alto contraste",
    },
    "en": {
        "title": "Choose an operating system", "timeout": "Booting automatically in %d s",
        "hints": "↑ ↓ select   ·   Enter boot   ·   e edit   ·   c console",
        "reboot": "Reboot", "shutdown": "Shut down", "theme": "Theme",
        "adv": "advanced options", "rec": "recovery", "mem": "Memory test", "ser": "serial",
        "uefi": "UEFI settings", "light": "Light", "snap": "Snapshots", "contrast": "High contrast",
    },
}


def shell_value(path, key):
    path = Path(path)
    if not path.is_file():
        return None
    value = None
    for line in path.read_text(errors="replace").splitlines():
        name, sep, raw = line.strip().partition("=")
        if sep and name == key:
            value = raw.strip().strip('"').strip("'")
    return value


def system_lang(prefix=""):
    for name in ("etc/default/locale", "etc/locale.conf"):
        path = Path(prefix or "/") / name
        if path.is_file():
            return shell_value(path, "LANG") or os.environ.get("LANG", "")
    return os.environ.get("LANG", "")


def detect(lang, prefix=""):
    if lang != "auto":
        return lang
    return system_lang(prefix) or "en"


def texts(lang, prefix="", title=""):
    code = detect(lang, prefix)
    words = dict(next((v for k, v in TEXTS.items() if code.startswith(k)), TEXTS["en"]))
    if title:
        words["title"] = title
    return words
