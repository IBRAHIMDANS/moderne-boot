import os
import re
import subprocess
import sys
from pathlib import Path

from . import config, entries, preset, state
from .catalog import translate
from .installer import list_entries
from .reboot import reboot_to
from .resources import data_dir
from .system import Error, as_root, password_hash, self_command, which

LANG = (os.environ.get("LANGUAGE", "").split(":")[0] or os.environ.get("LANG", "") or "en")[:2]
ACCENT_CHOICES = ["auto", "wallpaper", *config.ACCENTS, "custom"]
TOGGLE_LABELS = {
    "STYLE_MENU": ("Choix du thème depuis le menu GRUB", "Switch theme from the GRUB menu"),
    "SEAMLESS": ("Démarrage sans clignotement", "Flicker-free boot"),
    "POWER_ENTRIES": ("Entrées Redémarrer / Éteindre", "Reboot / Shut down entries"),
    "OS_PROBER": ("Détecter les autres systèmes", "Detect other systems"),
    "SHORT_NAMES": ("Noms d'entrées courts", "Short entry names"),
    "PLYMOUTH": ("Écran de démarrage Plymouth", "Plymouth boot splash"),
    "SHOW_VERSION": ("Afficher la version de GRUB", "Show GRUB version"),
    "RECOVERY": ("Entrées de récupération", "Recovery entries"),
    "TUNE": ("Bip au démarrage", "Startup beep"),
    "HIDE_MENU": ("Masquer le menu si un seul système", "Hide menu with a single system"),
}
HIDDEN_LABELS = {
    "memtest": ("Test mémoire", "Memory test"),
    "advanced": ("Options avancées (anciens noyaux)", "Advanced options (older kernels)"),
    "firmware": ("Paramètres UEFI", "UEFI settings"),
}


def t(fr, en):
    return translate(LANG, fr, en)


class Dialog:
    def __init__(self):
        self.tool = which("whiptail") or which("dialog")
        if not self.tool:
            raise Error("moderne-boot needs whiptail or dialog (sudo apt install whiptail)")

    def run(self, *args):
        result = subprocess.run([self.tool, "--backtitle", "Moderne Boot", *args], stderr=subprocess.PIPE, text=True)
        return result.stderr.strip() if result.returncode == 0 else None

    def message(self, text, height=8, width=60):
        self.run("--msgbox", text, str(height), str(width))

    def confirm(self, text, height=9, width=70, title=""):
        return self.run("--title", title, "--yesno", text, str(height), str(width)) is not None

    def text(self, title, prompt, value, height=10, width=70):
        return self.run("--title", title, "--inputbox", prompt, str(height), str(width), value)

    def password(self, title, prompt):
        return self.run("--title", title, "--passwordbox", prompt, "9", "60")

    def menu(self, title, prompt, items, height=14, width=70, extra=()):
        flat = [part for item in items for part in item]
        rows = min(len(items), height - 8)
        return self.run(*extra, "--title", title, "--menu", prompt, str(height), str(width), str(rows), *flat)

    def radio(self, title, prompt, items, current, height=16, width=60, rows=8):
        flat = []
        for key, label in items:
            flat += [key, label, "ON" if key == current else "OFF"]
        return self.run("--title", title, "--radiolist", prompt, str(height), str(width), str(rows), *flat)

    def checklist(self, title, items, selected, height=18, width=72):
        flat = []
        for key, label in items:
            flat += [key, label, "ON" if key in selected else "OFF"]
        out = self.run("--title", title, "--separate-output", "--checklist", "", str(height), str(width),
                       str(len(items)), *flat)
        return None if out is None else [line.strip('"') for line in out.split()]


def pause(prompt):
    try:
        input(prompt)
    except EOFError:
        pass


def clear():
    subprocess.run(["clear"])


class Manager:
    def __init__(self):
        self.ui = Dialog()
        self.conf = config.load(os.environ.get("PREFIX", ""), environ={})
        self.password_hash = ""

    def pick(self, title, key, values):
        value = self.ui.radio(title, t("Choisir avec Espace, valider avec Entrée", "Select with Space, confirm with Enter"),
                              [(v, "") for v in values], self.conf[key])
        if value:
            self.conf[key] = value

    def ask(self, title, key, prompt):
        value = self.ui.text(title, prompt, self.conf[key])
        if value is not None:
            self.conf[key] = value

    def toggles(self):
        items = [(key, t(*TOGGLE_LABELS[key])) for key in config.TOGGLES]
        chosen = self.ui.checklist(t("Options", "Options"), items, [k for k in config.TOGGLES if self.conf[k] == "1"])
        if chosen is None:
            return
        for key in config.TOGGLES:
            self.conf[key] = "1" if key in chosen else "0"

    def pick_accent(self):
        current = self.conf["ACCENT"]
        if current.startswith("#"):
            self.conf["ACCENT"] = "custom"
        self.pick(t("Couleur (auto = selon la distribution, wallpaper = tirée du fond)",
                    "Color (auto = from the distribution, wallpaper = from the background)"), "ACCENT", ACCENT_CHOICES)
        if self.conf["ACCENT"] != "custom":
            return
        if not current.startswith("#"):
            current = "#3584e4"
        value = self.ui.text(t("Couleur personnalisée", "Custom color"),
                             t("Code hexadécimal, par exemple #3584e4", "Hex code, for example #3584e4"), current, width=60)
        if value is not None and re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            self.conf["ACCENT"] = value
            return
        if value is not None:
            self.ui.message(t("Code invalide : couleur inchangée.", "Invalid code: color unchanged."), width=50)
        self.conf["ACCENT"] = current

    def pick_background(self):
        choice = self.ui.menu(t("Fond", "Background"), "", [
            ("style", t("Fond du style", "Style background")),
            ("desktop", t("Fond d'écran du bureau (flouté)", "Desktop wallpaper (blurred)")),
            ("file", t("Image au choix…", "Choose an image…")),
            ("folder", t("Dossier d'images (une nouvelle à chaque démarrage)", "Image folder (a new one at each boot)")),
        ])
        if choice == "style":
            self.conf["BACKGROUND"] = ""
        elif choice == "desktop":
            self.conf["BACKGROUND"] = "desktop"
        elif choice == "file":
            self.ask(t("Fond", "Background"), "BACKGROUND", t("Chemin d'une image PNG/JPG", "Path to a PNG/JPG image"))
        elif choice == "folder":
            self.ask(t("Fond", "Background"), "BACKGROUND", t("Chemin d'un dossier d'images", "Path to a folder of images"))

    def pick_entry(self, title, current=""):
        try:
            found = list_entries(os.environ.get("PREFIX", ""))
        except Error:
            found = []
        if not found:
            self.ui.message(t("Aucune entrée trouvée dans grub.cfg.", "No entry found in grub.cfg."))
            return None
        items = [(str(i), entry[:64]) for i, entry in enumerate(found)]
        current_index = str(found.index(current)) if current in found else ""
        choice = self.ui.radio(title, "", items, current_index, height=20, width=78, rows=12)
        return found[int(choice)] if choice else None

    def pick_default(self):
        title = t("Système par défaut", "Default system")
        choice = self.ui.menu(title, "", [("auto", t("Le dernier utilisé ou le premier", "Last used or first one")),
                                          ("entry", t("Toujours le même…", "Always the same…"))], height=12)
        if choice == "auto":
            self.conf["DEFAULT_ENTRY"] = ""
        elif choice == "entry":
            picked = self.pick_entry(title, self.conf["DEFAULT_ENTRY"])
            if picked:
                self.conf["DEFAULT_ENTRY"] = picked

    def pick_hidden(self):
        items = [(key, t(*label)) for key, label in HIDDEN_LABELS.items()]
        chosen = self.ui.checklist(t("Entrées à masquer", "Entries to hide"), items, self.conf["HIDE_ENTRIES"].split(),
                                   height=14, width=70)
        if chosen is not None:
            self.conf["HIDE_ENTRIES"] = " ".join(chosen)

    def set_password(self):
        title = t("Mot de passe d'édition", "Edit password")
        choice = self.ui.menu(title, t("Protège les touches e et c (utilisateur : admin). Démarrer un système reste libre.",
                                       "Protects the e and c keys (user: admin). Booting a system stays free."),
                              [("set", t("Définir un mot de passe", "Set a password")),
                               ("protect", t("Entrées protégées…", "Protected entries…")),
                               ("off", t("Aucun mot de passe", "No password"))], width=76)
        if choice == "protect":
            items = [("recovery", t("Mode de récupération (shell root)", "Recovery mode (root shell)")),
                     ("firmware", t("Paramètres UEFI", "UEFI settings")),
                     ("windows", "Windows"),
                     ("memtest", t("Test mémoire", "Memory test")),
                     ("advanced", t("Options avancées", "Advanced options"))]
            chosen = self.ui.checklist(t("Entrées protégées", "Protected entries"), items,
                                       self.conf["PROTECT_ENTRIES"].replace(",", " ").split())
            if chosen is not None:
                self.conf["PROTECT_ENTRIES"] = " ".join(chosen)
                if chosen and self.conf["EDIT_PASSWORD"] != "1":
                    self.ui.message(t("Définissez aussi un mot de passe, sinon ces entrées restent libres.",
                                      "Set a password too, otherwise these entries stay free."), width=60)
            return
        if choice == "off":
            self.conf["EDIT_PASSWORD"], self.password_hash = "0", ""
            return
        if choice != "set":
            return
        first = self.ui.password(t("Mot de passe", "Password"), t("Nouveau mot de passe", "New password"))
        if first is None:
            return
        second = self.ui.password(t("Mot de passe", "Password"), t("Confirmer", "Confirm"))
        if second is None:
            return
        if not first or first != second:
            self.ui.message(t("Les mots de passe sont vides ou différents.", "Passwords are empty or do not match."))
            return
        hashed = password_hash(first)
        if not hashed:
            self.ui.message(f"grub-mkpasswd-pbkdf2 {t('a échoué', 'failed')}", width=50)
            return
        self.password_hash, self.conf["EDIT_PASSWORD"] = hashed, "1"

    def rename_entry(self):
        title = t("Renommer une entrée", "Rename an entry")
        picked = self.pick_entry(title)
        if not picked or ">" in picked:
            return
        names = entries.parse_table(self.conf["ENTRY_NAMES"])
        original = next((old for old, new in names.items() if new == picked), picked)
        value = self.ui.text(title, t("Nouveau nom (vide = nom d'origine)", "New name (empty = original name)"),
                             names.get(original, ""))
        if value is None:
            return
        names.pop(original, None)
        if value.strip():
            names[original] = value.strip()
        self.conf["ENTRY_NAMES"] = entries.dump_table(names)
        icon = self.ui.text(title, t("Icône (ex. arch, debian, windows ; vide = automatique)",
                                     "Icon (e.g. arch, debian, windows; empty = automatic)"),
                            entries.parse_table(self.conf["ENTRY_ICONS"]).get(value.strip() or original, ""))
        if icon is not None:
            icons = entries.parse_table(self.conf["ENTRY_ICONS"])
            icons.pop(picked, None)
            if icon.strip():
                icons[value.strip() or original] = icon.strip()
            self.conf["ENTRY_ICONS"] = entries.dump_table(icons)

    def show(self, command, title):
        result = subprocess.run([*self_command(), *command], capture_output=True, text=True)
        self.ui.run("--title", title, "--scrolltext", "--msgbox", (result.stdout + result.stderr).strip() or "-", "24", "90")

    def history(self):
        found = state.history(os.environ.get("PREFIX", ""))
        if not found:
            self.ui.message(t("Pas encore d'historique : il se remplit à chaque changement de réglages.",
                              "No history yet: it fills up each time the settings change."), width=70)
            return
        items = [(str(n), "  ".join(state.describe(path))) for n, path in enumerate(found, 1)]
        choice = self.ui.menu(t("Revenir à des réglages précédents", "Go back to previous settings"), "", items,
                              height=20, width=90)
        if choice and self.ui.confirm(t("Appliquer ces réglages maintenant ?", "Apply these settings now?")):
            clear()
            as_root([*self_command(), "rollback", choice])
            pause(t("Entrée pour revenir…", "Press Enter to go back…"))
            self.conf = config.load(os.environ.get("PREFIX", ""), environ={})

    def share(self):
        choice = self.ui.menu(t("Partager", "Share"), "", [
            ("export", t("Afficher le code de mes réglages", "Show the code of my settings")),
            ("import", t("Utiliser un code reçu", "Use a code I received")),
        ])
        if choice == "export":
            self.ui.message(preset.encode(self.conf), height=10, width=90)
        elif choice == "import":
            code = self.ui.text(t("Partager", "Share"), t("Code (mb1:…)", "Code (mb1:…)"), "")
            if code:
                try:
                    values = preset.decode(code)
                except Error as error:
                    self.ui.message(str(error))
                    return
                self.conf.update(values)
                self.ui.message(t("Réglages chargés. Choisissez « Appliquer » pour les installer.",
                                  'Settings loaded. Choose "Apply" to install them.'), height=9, width=70)

    def env(self):
        pairs = [f"{key}={value}" for key, value in self.conf.items()]
        if self.password_hash:
            pairs.append(f"EDIT_PASSWORD_HASH={self.password_hash}")
        return pairs

    def reboot(self):
        picked = self.pick_entry(t("Redémarrer sur…", "Reboot into…"))
        if picked and self.ui.confirm(f"{t('Redémarrer maintenant sur', 'Reboot now into')} « {picked} » ?"):
            try:
                reboot_to(picked)
            except Error as error:
                self.ui.message(str(error))

    def test(self):
        clear()
        env = dict(os.environ, **dict(pair.split("=", 1) for pair in self.env()))
        if subprocess.run([*self_command(), "test"], env=env).returncode != 0:
            pause(t("Entrée pour revenir…", "Press Enter to go back…"))

    def export(self):
        path = self.ui.text(t("Exporter", "Export"), t("Fichier de destination", "Destination file"),
                            str(Path.home() / "moderne-boot.conf"))
        if not path:
            return
        lines = ["# moderne-boot settings"] + sorted(f"{k}={v}" for k, v in self.conf.items())
        Path(path).write_text("\n".join(lines) + "\n")
        self.ui.message(f"{t('Réglages exportés dans', 'Settings exported to')} {path}", width=70)

    def import_(self):
        path = self.ui.text(t("Importer", "Import"), t("Fichier à importer", "File to import"),
                            str(Path.home() / "moderne-boot.conf"))
        if not path:
            return
        if not Path(path).is_file():
            self.ui.message(t("Fichier introuvable", "File not found"), width=50)
            return
        self.conf.update(config.read_file(path))
        self.ui.message(t("Réglages importés. Choisissez « Appliquer » pour les installer.",
                          'Settings imported. Choose "Apply" to install them.'), height=9, width=70)

    def preview(self):
        style = self.conf["STYLE"]
        name = f"style-{style}.png"
        if style == "moderne":
            name = "style-moderne-ring.png" if self.conf["COUNTDOWN"] == "ring" else "default.png"
        image = data_dir() / "previews" / name
        if (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")) and which("xdg-open") and image.is_file():
            subprocess.Popen(["xdg-open", str(image)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            self.ui.message(t("Aperçu : ", "Preview: ") + str(image), height=10, width=70)

    def apply(self):
        c = self.conf
        summary = (f"{t('Style', 'Style')}: {c['STYLE']}   {t('Couleur', 'Color')}: {c['ACCENT']}   "
                   f"{t('Police', 'Font')}: {c['FONT']}\n{t('Compte à rebours', 'Countdown')}: {c['COUNTDOWN']}, "
                   f"{c['TIMEOUT']} s   {t('Langue', 'Language')}: {c['THEME_LANG']}\n\n"
                   f"{t('Appliquer ces réglages au menu de démarrage ?', 'Apply these settings to the boot menu?')}")
        if not self.ui.confirm(summary, height=14, width=72, title=t("Appliquer", "Apply")):
            return
        clear()
        if as_root(["env", *self.env(), *self_command(), "install"]) == 0:
            pause(t("Terminé. Entrée pour revenir au menu…", "Done. Press Enter to go back…"))
        else:
            pause(t("Échec (voir ci-dessus). Entrée pour revenir…", "Failed (see above). Press Enter to go back…"))

    def uninstall(self):
        if not self.ui.confirm(t("Retirer le thème et revenir au menu GRUB d'origine ?",
                                 "Remove the theme and restore the original GRUB menu?"), height=10,
                               title=t("Désinstaller", "Uninstall")):
            return False
        clear()
        as_root([*self_command(), "uninstall"])
        pause(t("Entrée pour quitter…", "Press Enter to quit…"))
        return True

    def items(self):
        c = self.conf
        yes_no = t("oui", "yes") if c["EDIT_PASSWORD"] == "1" else t("non", "no")
        rows = [
            ("style", t("Style", "Style"), c["STYLE"]),
            ("accent", t("Couleur", "Color"), c["ACCENT"]),
            ("font", t("Police", "Font"), c["FONT"]),
            ("countdown", t("Compte à rebours", "Countdown"), c["COUNTDOWN"]),
            ("timeout", t("Délai (secondes)", "Timeout (seconds)"), c["TIMEOUT"]),
            ("lang", t("Langue", "Language"), c["THEME_LANG"]),
            ("title", t("Titre", "Title"), c["TITLE"] or t("(par défaut)", "(default)")),
            ("background", t("Fond", "Background"), c["BACKGROUND"] or "(style)"),
            ("icons", t("Icônes", "Icons"), c["ICONS"]),
            ("panel", t("Position du panneau", "Panel position"), c["PANEL"]),
            ("default", t("Système par défaut", "Default system"), c["DEFAULT_ENTRY"] or "auto"),
            ("hide", t("Entrées masquées", "Hidden entries"), c["HIDE_ENTRIES"] or t("aucune", "none")),
            ("password", t("Mot de passe d'édition", "Edit password"), yes_no),
            ("rename", t("Entrées renommées", "Renamed entries"), c["ENTRY_NAMES"] or t("aucune", "none")),
        ]
        items = [(key, f"{label:<24}{value}") for key, label, value in rows]
        return items + [
            ("options", t("Options…", "Options…")),
            ("preview", t("Aperçu du style", "Preview style")),
            ("test", t("Tester dans une machine virtuelle", "Test in a virtual machine")),
            ("export", t("Exporter les réglages", "Export settings")),
            ("import", t("Importer des réglages", "Import settings")),
            ("apply", t("▶ Appliquer", "▶ Apply")),
            ("share", t("Partager les réglages (code)", "Share settings (code)")),
            ("history", t("Historique / revenir en arrière", "History / go back")),
            ("doctor", t("Diagnostic", "Diagnostics")),
            ("reboot", t("Redémarrer sur…", "Reboot into…")),
            ("uninstall", t("Désinstaller", "Uninstall")),
        ]

    def loop(self):
        actions = {
            "style": lambda: self.pick(t("Style", "Style"), "STYLE", config.all_styles(os.environ.get("PREFIX", ""))),
            "accent": self.pick_accent,
            "font": lambda: self.pick(t("Police", "Font"), "FONT", config.FONTS),
            "countdown": lambda: self.pick(t("Compte à rebours", "Countdown"), "COUNTDOWN", ["bar", "ring"]),
            "timeout": lambda: self.ask(t("Délai", "Timeout"), "TIMEOUT",
                                        t("Secondes avant le démarrage automatique", "Seconds before booting automatically")),
            "lang": lambda: self.pick(t("Langue", "Language"), "THEME_LANG", config.LANGS),
            "title": lambda: self.ask(t("Titre", "Title"), "TITLE",
                                      t("Texte du titre (vide = par défaut)", "Title text (empty = default)")),
            "background": self.pick_background,
            "icons": lambda: self.pick(t("Icônes", "Icons"), "ICONS", ["color", "mono"]),
            "panel": lambda: self.pick(t("Position du panneau (Moderne)", "Panel position (Moderne)"), "PANEL",
                                       ["left", "center", "right"]),
            "default": self.pick_default,
            "hide": self.pick_hidden,
            "password": self.set_password,
            "rename": self.rename_entry,
            "share": self.share,
            "history": self.history,
            "doctor": lambda: self.show(["doctor"], t("Diagnostic", "Diagnostics")),
            "reboot": self.reboot,
            "options": self.toggles,
            "preview": self.preview,
            "test": self.test,
            "export": self.export,
            "import": self.import_,
            "apply": self.apply,
        }
        while True:
            choice = self.ui.menu(t("Configuration du démarrage", "Boot configuration"),
                                  t("Réglages actuels — choisissez un élément à modifier",
                                    "Current settings — pick an item to change"),
                                  self.items(), height=30, width=78, extra=("--cancel-button", t("Quitter", "Quit")))
            if choice is None:
                break
            if choice == "uninstall":
                if self.uninstall():
                    return
                continue
            actions[choice]()
        clear()


def main():
    if not sys.stdin.isatty():
        raise Error("the settings menu needs a terminal (or run 'moderne-boot gui')")
    Manager().loop()
    return 0
