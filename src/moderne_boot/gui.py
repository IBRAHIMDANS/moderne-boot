import locale
import os
import subprocess
import sys
from importlib.resources import files
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from . import config, desktop, preset, state, vmtest
from .app import APP_ID
from .catalog import translate
from .installer import list_entries as read_entries
from .reboot import tool as reboot_tool
from .resources import cache_root, data_dir
from .system import Error, password_hash, self_command

CONF_FILE = Path(os.environ.get("PREFIX", "") + "/etc/moderne-boot.conf")
LANG = (locale.getlocale()[0] or os.environ.get("LANG", "") or "en")[:2]


def t(fr, en):
    return translate(LANG, fr, en)

DEFAULTS = config.DEFAULTS
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "moderne-boot"
PRESETS = {"violet": (124, 92, 255), "bleu": (47, 128, 237), "vert": (39, 174, 96),
           "orange": (242, 128, 32), "rose": (232, 67, 147)}
CHOICES = {
    "STYLE": [("moderne", "Moderne"), ("light", t("Moderne clair", "Moderne light")),
              ("sidebar", "Sidebar"), ("hud", "HUD"), ("contrast", t("Contraste élevé", "High contrast"))]
             + [(name, name.replace("-", " ").title()) for name in config.external_styles()],
    "ICONS": [("color", t("Logos en couleur", "Colored logos")), ("mono", t("Monochromes", "Monochrome"))],
    "PANEL": [("left", t("À gauche", "Left")), ("center", t("Au centre", "Center")),
              ("right", t("À droite", "Right"))],
    "ACCENT": [("auto", t("Selon la distribution", "From the distribution")),
               ("wallpaper", t("Tirée du fond", "From the background")),
               ("violet", "Violet"), ("bleu", t("Bleu", "Blue")), ("vert", t("Vert", "Green")),
               ("orange", "Orange"), ("rose", t("Rose", "Pink")),
               ("custom", t("Personnalisée…", "Custom…"))],
    "FONT": [("inter", "Inter"), ("noto", "Noto Sans"), ("dejavu", "DejaVu Sans")],
    "COUNTDOWN": [("bar", t("Barre", "Bar")), ("ring", t("Anneau", "Ring"))],
    "THEME_LANG": [("auto", t("Automatique", "Automatic")), ("fr", "Français"), ("en", "English"),
                   ("es", "Español"), ("de", "Deutsch"), ("it", "Italiano"), ("pt", "Português")],
    "BACKGROUND": [("", t("Fond du style", "Style background")),
                   ("desktop", t("Fond d'écran du bureau", "Desktop wallpaper")),
                   ("file", t("Image au choix…", "Choose an image…"))],
}
TOGGLES = [
    ("STYLE_MENU", "Choix du thème depuis le menu GRUB", "Switch theme from the GRUB menu"),
    ("SEAMLESS", "Démarrage sans clignotement", "Flicker-free boot"),
    ("POWER_ENTRIES", "Entrées Redémarrer / Éteindre", "Reboot / Shut down entries"),
    ("OS_PROBER", "Détecter les autres systèmes", "Detect other systems"),
    ("SHORT_NAMES", "Noms d'entrées courts", "Short entry names"),
    ("PLYMOUTH", "Écran de démarrage Plymouth", "Plymouth boot splash"),
    ("SHOW_VERSION", "Afficher la version de GRUB", "Show GRUB version"),
    ("RECOVERY", "Entrées de récupération", "Recovery entries"),
    ("TUNE", "Bip au démarrage", "Startup beep"),
    ("HIDE_MENU", "Masquer le menu si un seul système", "Hide menu with a single system"),
]


HIDDEN = [("memtest", "Masquer le test mémoire", "Hide the memory test"),
          ("advanced", "Masquer les options avancées", "Hide advanced options"),
          ("firmware", "Masquer les paramètres UEFI", "Hide UEFI settings")]


def list_entries():
    try:
        return read_entries(os.environ.get("PREFIX", ""))
    except Error:
        return []


def read_conf(path):
    conf = dict(DEFAULTS)
    if path.is_file():
        for line in path.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and key in conf:
                conf[key] = value
    return conf


def distro_accent():
    return desktop.distro_accent()


def nearest_preset(hex_color):
    rgb = tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return min(PRESETS, key=lambda name: sum((a - b) ** 2 for a, b in zip(PRESETS[name], rgb)))


def preview_path(conf):
    accent = conf["ACCENT"]
    if accent.startswith("#"):
        accent = nearest_preset(accent)
    elif accent not in PRESETS:
        accent = distro_accent()
    if conf["STYLE"] in ("hud", "contrast"):
        name = conf["STYLE"]
    elif conf["STYLE"] not in config.STYLES:
        return config.themes_dir() / conf["STYLE"] / "preview.png"
    elif conf["STYLE"] in ("moderne", "light") and conf["COUNTDOWN"] == "ring":
        name = f"{conf['STYLE']}-ring-{accent}"
    else:
        name = f"{conf['STYLE']}-{accent}"
    return data_dir() / "previews" / "gui" / f"{name}.jpg"


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Moderne Boot", default_width=1240, default_height=760)
        self.conf = read_conf(CONF_FILE)
        self.rows = {}
        self.entries = list_entries()
        self.password_hash = ""
        self.exact = None

        self.toasts = Adw.ToastOverlay()
        view = Adw.ToolbarView()
        header = Adw.HeaderBar()
        self.apply_button = Gtk.Button(label=t("Appliquer", "Apply"), css_classes=["suggested-action"])
        self.apply_button.connect("clicked", self.on_apply)
        header.pack_end(self.apply_button)
        self.test_button = Gtk.Button(label=t("Tester", "Test"),
                                      tooltip_text=t("Ouvrir le vrai menu GRUB dans une machine virtuelle",
                                                     "Open the real GRUB menu in a virtual machine"))
        self.test_button.connect("clicked", self.on_test)
        header.pack_end(self.test_button)
        self.spinner = Gtk.Spinner()
        header.pack_end(self.spinner)
        header.pack_start(self.build_menu_button())
        view.add_top_bar(header)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, position=660, shrink_start_child=False)
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24, margin_bottom=24,
                       margin_start=24, margin_end=12)
        self.picture = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, vexpand=True)
        self.preview_note = Gtk.Label(css_classes=["dim-label", "caption"], wrap=True)
        left.append(self.picture)
        bottom = Gtk.Box(spacing=12)
        self.preview_note.set_hexpand(True)
        self.preview_note.set_xalign(0)
        bottom.append(self.preview_note)
        self.exact_button = Gtk.Button(label=t("Aperçu exact", "Exact preview"), valign=Gtk.Align.CENTER,
                                       tooltip_text=t("Capturer le vrai menu GRUB avec ces réglages (environ 30 s)",
                                                      "Capture the real GRUB menu with these settings (about 30 s)"))
        self.exact_button.connect("clicked", self.on_exact_preview)
        bottom.append(self.exact_button)
        left.append(bottom)
        paned.set_start_child(left)
        self.settings_holder = Adw.Bin()
        paned.set_end_child(self.settings_holder)
        view.set_content(paned)
        self.toasts.set_child(view)
        self.set_content(self.toasts)
        self.rebuild()

    def build_menu_button(self):
        menu = Gio.Menu()
        menu.append(t("Exporter les réglages…", "Export settings…"), "win.export")
        menu.append(t("Importer des réglages…", "Import settings…"), "win.import")
        menu.append(t("Partager mes réglages (code)", "Share my settings (code)"), "win.share")
        menu.append(t("Utiliser un code…", "Use a code…"), "win.code")
        menu.append(t("Historique…", "History…"), "win.history")
        menu.append(t("Diagnostic", "Diagnostics"), "win.doctor")
        menu.append(t("Redémarrer sur…", "Reboot into…"), "win.reboot")
        menu.append(t("Désinstaller le thème…", "Uninstall the theme…"), "win.uninstall")
        for name, handler in (("export", self.on_export), ("import", self.on_import), ("reboot", self.on_reboot),
                              ("uninstall", self.on_uninstall), ("share", self.on_share), ("code", self.on_use_code),
                              ("history", self.on_history), ("doctor", self.on_doctor)):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", handler)
            self.add_action(action)
        return Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu)

    def rebuild(self):
        self.settings_holder.set_child(self.build_settings())
        self.refresh()

    def combo(self, key, title, value=None, on_change=None):
        values = CHOICES[key]
        ids = [v for v, _ in values]
        current = self.conf[key] if value is None else value
        row = Adw.ComboRow(title=title, model=Gtk.StringList.new([label for _, label in values]))
        row.set_selected(ids.index(current) if current in ids else 0)

        def changed(r, _):
            if on_change:
                on_change(ids[r.get_selected()])
            else:
                self.conf[key] = ids[r.get_selected()]
            self.refresh()
        row.connect("notify::selected", changed)
        return row

    def build_settings(self):
        page = Adw.PreferencesPage()

        look = Adw.PreferencesGroup(title=t("Apparence", "Appearance"))
        look.add(self.combo("STYLE", t("Style", "Style")))
        accent = self.conf["ACCENT"]
        look.add(self.combo("ACCENT", t("Couleur", "Color"), "custom" if accent.startswith("#") else accent,
                            self.on_accent))
        self.rows["color"] = Adw.ActionRow(title=t("Couleur personnalisée", "Custom color"))
        self.color_button = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False), valign=Gtk.Align.CENTER)
        rgba = Gdk.RGBA()
        rgba.parse(accent if accent.startswith("#") else "#3584e4")
        self.color_button.set_rgba(rgba)
        self.color_button.connect("notify::rgba", self.on_color)
        self.rows["color"].add_suffix(self.color_button)
        look.add(self.rows["color"])
        look.add(self.combo("FONT", t("Police", "Font")))
        look.add(self.combo("COUNTDOWN", t("Compte à rebours", "Countdown")))
        look.add(self.combo("ICONS", t("Icônes", "Icons")))
        look.add(self.combo("PANEL", t("Position du panneau", "Panel position")))
        page.add(look)

        menu = Adw.PreferencesGroup(title=t("Menu", "Menu"))
        timeout = Adw.SpinRow.new_with_range(0, 60, 1)
        timeout.set_title(t("Délai (secondes)", "Timeout (seconds)"))
        timeout.set_value(int(self.conf["TIMEOUT"] or 5))
        timeout.connect("notify::value", lambda r, _: self.conf.__setitem__("TIMEOUT", str(int(r.get_value()))))
        menu.add(timeout)
        menu.add(self.combo("THEME_LANG", t("Langue", "Language")))
        title = Adw.EntryRow(title=t("Titre (vide = par défaut)", "Title (empty = default)"), text=self.conf["TITLE"])
        title.connect("changed", lambda e: self.conf.__setitem__("TITLE", e.get_text()))
        menu.add(title)
        background = self.conf["BACKGROUND"]
        menu.add(self.combo("BACKGROUND", t("Fond", "Background"),
                            background if background in ("", "desktop") else "file", self.on_background_mode))
        self.rows["file"] = Adw.ActionRow(title=t("Image ou dossier (une image par démarrage)", "Image or folder (one image per boot)"),
                                          subtitle=background if background not in ("", "desktop") else "")
        choose = Gtk.Button(icon_name="document-open-symbolic", valign=Gtk.Align.CENTER)
        choose.connect("clicked", self.on_choose_background)
        self.rows["file"].add_suffix(choose)
        folder = Gtk.Button(icon_name="folder-open-symbolic", valign=Gtk.Align.CENTER)
        folder.connect("clicked", self.on_choose_folder)
        self.rows["file"].add_suffix(folder)
        menu.add(self.rows["file"])
        page.add(menu)

        systems = Adw.PreferencesGroup(title=t("Systèmes", "Systems"))
        auto_label = t("Le dernier utilisé ou le premier", "Last used or first one")
        names = [auto_label] + self.entries
        default = Adw.ComboRow(title=t("Système par défaut", "Default system"), model=Gtk.StringList.new(names))
        if self.conf["DEFAULT_ENTRY"] in self.entries:
            default.set_selected(self.entries.index(self.conf["DEFAULT_ENTRY"]) + 1)
        default.connect("notify::selected", lambda r, _: self.conf.__setitem__(
            "DEFAULT_ENTRY", "" if r.get_selected() == 0 else self.entries[r.get_selected() - 1]))
        systems.add(default)
        hidden = self.conf["HIDE_ENTRIES"].split()
        for key, fr, en in HIDDEN:
            row = Adw.SwitchRow(title=t(fr, en), active=key in hidden)
            row.connect("notify::active", lambda r, _, k=key: self.on_hidden(k, r.get_active()))
            systems.add(row)
        protect = Adw.SwitchRow(title=t("Mot de passe pour modifier le menu", "Password to edit the menu"),
                                subtitle=t("Touches e et c protégées (utilisateur : admin), démarrage libre",
                                           "Keys e and c protected (user: admin), booting stays free"),
                                active=self.conf["EDIT_PASSWORD"] == "1")
        systems.add(protect)
        self.rows["password"] = Adw.PasswordEntryRow(title=t("Nouveau mot de passe", "New password"))
        self.rows["password"].set_visible(protect.get_active())
        protect.connect("notify::active", self.on_protect)
        systems.add(self.rows["password"])
        page.add(systems)

        options = Adw.PreferencesGroup(title=t("Options", "Options"))
        for key, fr, en in TOGGLES:
            row = Adw.SwitchRow(title=t(fr, en), active=self.conf[key] == "1")
            row.connect("notify::active", lambda r, _, k=key: self.conf.__setitem__(k, "1" if r.get_active() else "0"))
            options.add(row)
        page.add(options)
        return page

    def refresh(self):
        accent = self.conf["ACCENT"]
        self.rows["color"].set_visible(accent.startswith("#"))
        background = self.conf["BACKGROUND"]
        self.rows["file"].set_visible(background not in ("", "desktop"))
        path = preview_path(self.conf)
        if path.is_file():
            self.picture.set_filename(str(path))
        approximate = (accent.startswith("#") or accent == "wallpaper" or background or self.conf["FONT"] != "inter"
                       or self.conf["ICONS"] != "color" or self.conf["PANEL"] != "center")
        self.preview_note.set_label(
            t("Aperçu approché : « Aperçu exact » capture le vrai menu avec ces réglages.",
              "Approximate preview: « Exact preview » captures the real menu with these settings.")
            if approximate else "")

    def on_hidden(self, key, active):
        hidden = [k for k in self.conf["HIDE_ENTRIES"].split() if k != key]
        if active:
            hidden.append(key)
        self.conf["HIDE_ENTRIES"] = " ".join(hidden)

    def on_protect(self, row, _):
        self.conf["EDIT_PASSWORD"] = "1" if row.get_active() else "0"
        self.rows["password"].set_visible(row.get_active())

    def on_exact_preview(self, _):
        self.with_test_tools(self.exact_button, self.exact_preview)

    def exact_preview(self):
        CACHE.mkdir(parents=True, exist_ok=True)
        shot = CACHE / "exact-preview.png"
        self.exact_button.set_sensitive(False)
        self.spinner.start()
        self.preview_note.set_label(t("Capture du vrai menu en cours…", "Capturing the real menu…"))
        argv = ["env", *self.settings_env(), *self_command(), "test", "--screenshot", str(shot)]
        proc = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)

        def finished(p, result):
            _, out, _ = p.communicate_utf8_finish(result)
            self.spinner.stop()
            self.exact_button.set_sensitive(True)
            if p.get_successful() and shot.is_file():
                self.picture.set_file(None)
                self.picture.set_filename(str(shot))
                self.preview_note.set_label(t("Aperçu exact : capture du vrai menu GRUB.",
                                              "Exact preview: capture of the real GRUB menu."))
            else:
                self.refresh()
                self.show_log(t("L'aperçu exact a échoué", "Exact preview failed"), out or "")
        proc.communicate_utf8_async(None, None, finished)

    def on_reboot(self, *_):
        if not self.entries:
            self.toasts.add_toast(Adw.Toast(title=t("Aucune entrée trouvée dans grub.cfg", "No entry found in grub.cfg")))
            return
        dialog = Adw.AlertDialog(heading=t("Redémarrer sur…", "Reboot into…"),
                                 body=t("Une seule fois : le système par défaut ne change pas.",
                                        "Just once: the default system does not change."))
        drop = Gtk.DropDown(model=Gtk.StringList.new(self.entries))
        dialog.set_extra_child(drop)
        dialog.add_response("cancel", t("Annuler", "Cancel"))
        dialog.add_response("reboot", t("Redémarrer", "Reboot"))
        dialog.set_response_appearance("reboot", Adw.ResponseAppearance.SUGGESTED)

        def chosen(d, result):
            if d.choose_finish(result) != "reboot":
                return
            cmd = reboot_tool()
            entry = self.entries[drop.get_selected()]
            self.run(["sh", "-c", 'pkexec "$0" "$1" && systemctl reboot', cmd, entry], None,
                     t("Le redémarrage a échoué", "Reboot failed"), self.apply_button)
        dialog.choose(self, None, chosen)

    def on_accent(self, value):
        if value == "custom":
            self.conf["ACCENT"] = self.rgba_hex()
        else:
            self.conf["ACCENT"] = value

    def rgba_hex(self):
        c = self.color_button.get_rgba()
        return "#%02x%02x%02x" % (round(c.red * 255), round(c.green * 255), round(c.blue * 255))

    def on_color(self, *_):
        if self.conf["ACCENT"].startswith("#"):
            self.conf["ACCENT"] = self.rgba_hex()
            self.refresh()

    def on_background_mode(self, value):
        if value == "file":
            current = self.conf["BACKGROUND"]
            self.conf["BACKGROUND"] = current if current not in ("", "desktop") else ""
            self.rows["file"].set_visible(True)
            if not self.conf["BACKGROUND"]:
                self.on_choose_background(None)
        else:
            self.conf["BACKGROUND"] = value

    def on_choose_background(self, _):
        dialog = Gtk.FileDialog(title=t("Choisir une image", "Choose an image"))
        images = Gtk.FileFilter(name="Images")
        for pattern in ("*.png", "*.jpg", "*.jpeg"):
            images.add_pattern(pattern)
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(images)
        dialog.set_filters(filters)

        def done(d, result):
            try:
                path = d.open_finish(result).get_path()
            except GLib.Error:
                return
            self.conf["BACKGROUND"] = path
            self.rows["file"].set_subtitle(path)
            self.refresh()
        dialog.open(self, None, done)

    def on_choose_folder(self, _):
        dialog = Gtk.FileDialog(title=t("Choisir un dossier d'images", "Choose a folder of images"))

        def done(d, result):
            try:
                path = d.select_folder_finish(result).get_path()
            except GLib.Error:
                return
            self.conf["BACKGROUND"] = path
            self.rows["file"].set_subtitle(path)
            self.refresh()
        dialog.select_folder(self, None, done)

    def on_share(self, *_):
        code = preset.encode(self.conf)
        self.get_clipboard().set(code)
        self.toasts.add_toast(Adw.Toast(title=t("Code copié : envoyez-le pour partager vos réglages",
                                                "Code copied: send it to share your settings"), timeout=5))

    def on_use_code(self, *_):
        dialog = Adw.AlertDialog(heading=t("Utiliser un code", "Use a code"),
                                 body=t("Collez un code mb1:… reçu de quelqu'un.", "Paste an mb1:… code you received."))
        entry = Gtk.Entry(placeholder_text="mb1:…")
        dialog.set_extra_child(entry)
        dialog.add_response("cancel", t("Annuler", "Cancel"))
        dialog.add_response("load", t("Charger", "Load"))
        dialog.set_response_appearance("load", Adw.ResponseAppearance.SUGGESTED)

        def chosen(d, result):
            if d.choose_finish(result) != "load":
                return
            try:
                self.conf.update(preset.decode(entry.get_text()))
            except Error as error:
                self.toasts.add_toast(Adw.Toast(title=str(error)))
                return
            self.rebuild()
            self.toasts.add_toast(Adw.Toast(title=t("Réglages chargés : « Appliquer » pour les installer",
                                                    "Settings loaded: « Apply » to install them")))
        dialog.choose(self, None, chosen)

    def on_history(self, *_):
        found = state.history(os.environ.get("PREFIX", ""))
        if not found:
            self.toasts.add_toast(Adw.Toast(title=t("Pas encore d'historique", "No history yet")))
            return
        dialog = Adw.AlertDialog(heading=t("Revenir en arrière", "Go back"),
                                 body=t("Réappliquer des réglages précédents.", "Apply previous settings again."))
        drop = Gtk.DropDown(model=Gtk.StringList.new(["  ".join(state.describe(path)) for path in found]))
        dialog.set_extra_child(drop)
        dialog.add_response("cancel", t("Annuler", "Cancel"))
        dialog.add_response("apply", t("Appliquer", "Apply"))
        dialog.set_response_appearance("apply", Adw.ResponseAppearance.SUGGESTED)

        def chosen(d, result):
            if d.choose_finish(result) != "apply":
                return
            number = str(drop.get_selected() + 1)
            self.run(["pkexec", *self_command(), "rollback", number], t("Réglages précédents appliqués.", "Previous settings applied."),
                     t("Le retour en arrière a échoué", "Going back failed"), self.apply_button)
        dialog.choose(self, None, chosen)

    def on_doctor(self, *_):
        result = subprocess.run([*self_command(), "doctor"], capture_output=True, text=True)
        self.show_log(t("Diagnostic", "Diagnostics"), result.stdout + result.stderr)

    def settings_env(self):
        env = [f"{key}={value}" for key, value in self.conf.items()]
        return env + ([f"EDIT_PASSWORD_HASH={self.password_hash}"] if self.password_hash else [])

    def run(self, argv, success, failure, busy_button, then=None):
        busy_button.set_sensitive(False)
        self.spinner.start()
        proc = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDOUT_PIPE
                                  | Gio.SubprocessFlags.STDERR_MERGE)

        def finished(p, result):
            _, out, _ = p.communicate_utf8_finish(result)
            self.spinner.stop()
            busy_button.set_sensitive(True)
            if p.get_successful():
                if success:
                    self.toasts.add_toast(Adw.Toast(title=success, timeout=5))
                if then:
                    then()
            else:
                self.show_log(failure, out or "")
        proc.communicate_utf8_async(None, None, finished)

    def show_log(self, heading, text):
        dialog = Adw.AlertDialog(heading=heading)
        view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        view.get_buffer().set_text(text.strip()[-4000:])
        dialog.set_extra_child(Gtk.ScrolledWindow(child=view, min_content_height=260, min_content_width=560))
        dialog.add_response("close", t("Fermer", "Close"))
        dialog.present(self)

    def on_apply(self, _):
        password = self.rows["password"].get_text()
        if self.conf["EDIT_PASSWORD"] == "1" and password:
            self.password_hash = password_hash(password) or ""
            if not self.password_hash:
                self.show_log(t("Mot de passe", "Password"), "grub-mkpasswd-pbkdf2 " + t("a échoué", "failed"))
                return
        self.run(["pkexec", "env", *self.settings_env(), *self_command(), "install"],
                 t("Thème appliqué. Il s'affichera au prochain démarrage.", "Theme applied. It will show on the next boot."),
                 t("L'application a échoué", "Applying failed"), self.apply_button)

    def on_test(self, _):
        self.with_test_tools(self.test_button, lambda: self.run(
            ["env", *self.settings_env(), *self_command(), "test"], None,
            t("Le test n'a pas pu démarrer", "The test could not start"), self.test_button))

    def with_test_tools(self, button, then):
        needed = vmtest.missing()
        if not needed:
            then()
            return
        can_install = vmtest.install_command() is not None
        body = t("Le test dans une machine virtuelle a besoin de :", "The virtual machine test needs:") + "\n" + ", ".join(needed)
        if can_install:
            body += "\n\n" + t("Les installer maintenant ? Le mot de passe administrateur sera demandé.",
                                 "Install them now? The administrator password will be asked.")
        else:
            body += "\n\n" + t("Installez-les avec le gestionnaire de paquets de votre système.",
                                 "Install them with your system's package manager.")
        dialog = Adw.AlertDialog(heading=t("Outils de test manquants", "Missing test tools"), body=body)
        dialog.add_response("cancel", t("Annuler", "Cancel"))
        if can_install:
            dialog.add_response("install", t("Installer", "Install"))
            dialog.set_response_appearance("install", Adw.ResponseAppearance.SUGGESTED)
            dialog.set_default_response("install")

        def chosen(d, result):
            if d.choose_finish(result) == "install":
                self.run(["pkexec", *self_command(), "test", "--install-deps"],
                         t("Outils de test installés.", "Test tools installed."),
                         t("L'installation des outils a échoué", "Installing the tools failed"), button, then)
        dialog.choose(self, None, chosen)

    def on_export(self, *_):
        dialog = Gtk.FileDialog(title=t("Exporter les réglages", "Export settings"), initial_name="moderne-boot.conf")

        def done(d, result):
            try:
                path = Path(d.save_finish(result).get_path())
            except GLib.Error:
                return
            path.write_text("# moderne-boot settings\n" + "".join(f"{k}={v}\n" for k, v in sorted(self.conf.items())))
            self.toasts.add_toast(Adw.Toast(title=t("Réglages exportés", "Settings exported")))
        dialog.save(self, None, done)

    def on_import(self, *_):
        dialog = Gtk.FileDialog(title=t("Importer des réglages", "Import settings"))

        def done(d, result):
            try:
                path = Path(d.open_finish(result).get_path())
            except GLib.Error:
                return
            self.conf = read_conf(path)
            self.rebuild()
            self.toasts.add_toast(Adw.Toast(title=t("Réglages importés : « Appliquer » pour les installer",
                                                    "Settings imported: « Apply » to install them")))
        dialog.open(self, None, done)

    def on_uninstall(self, *_):
        dialog = Adw.AlertDialog(heading=t("Désinstaller le thème ?", "Uninstall the theme?"),
                                 body=t("Le menu GRUB d'origine sera restauré.", "The original GRUB menu will be restored."))
        dialog.add_response("cancel", t("Annuler", "Cancel"))
        dialog.add_response("remove", t("Désinstaller", "Uninstall"))
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)

        def chosen(d, result):
            if d.choose_finish(result) == "remove":
                self.run(["pkexec", *self_command(), "uninstall"], t("Thème désinstallé.", "Theme uninstalled."),
                         t("La désinstallation a échoué", "Uninstall failed"), self.apply_button)
        dialog.choose(self, None, chosen)


def save_screenshot(window, path):
    def capture():
        paintable = Gtk.WidgetPaintable.new(window)
        snapshot = Gtk.Snapshot()
        paintable.snapshot(snapshot, window.get_width(), window.get_height())
        texture = window.get_native().get_renderer().render_texture(snapshot.to_node(), None)
        texture.save_to_png(path)
        window.get_application().quit()
        return False
    GLib.timeout_add(1500, capture)


def use_bundled_icon():
    theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
    if theme.has_icon(APP_ID):
        return
    folder = cache_root() / "icons"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{APP_ID}.svg").write_bytes((files(__package__) / "icon.svg").read_bytes())
    except OSError:
        return
    theme.add_search_path(str(folder))


def main(args):
    screenshot = args[1] if len(args) == 2 and args[0] == "--screenshot" else None
    app = Adw.Application(application_id=APP_ID)
    Gtk.Window.set_default_icon_name(APP_ID)

    def activate(a):
        use_bundled_icon()
        window = Window(a)
        window.present()
        if screenshot:
            save_screenshot(window, screenshot)
    app.connect("activate", activate)
    return app.run([sys.argv[0]])
