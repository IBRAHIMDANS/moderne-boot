COMMANDS = ["install", "uninstall", "gui", "test", "entries", "reboot", "refind", "config", "status", "doctor",
            "repair", "history", "rollback", "theme", "preset", "completion"]
KEYS = ["STYLE=", "ACCENT=", "FONT=", "COUNTDOWN=", "TIMEOUT=", "THEME_LANG=", "BACKGROUND=", "PANEL=", "ICONS=",
        "TITLE=", "DEFAULT_ENTRY=", "HIDE_ENTRIES=", "ENTRY_NAMES=", "ENTRY_ICONS=", "SHORT_NAMES=", "PLYMOUTH=",
        "PROTECT_ENTRIES=", "EDIT_PASSWORD="]

BASH = """_moderne_boot() {
  local cur=${COMP_WORDS[COMP_CWORD]} prev=${COMP_WORDS[1]}
  if [ "$COMP_CWORD" -eq 1 ]; then
    COMPREPLY=($(compgen -W "%s" -- "$cur")); return
  fi
  case $prev in
    install) COMPREPLY=($(compgen -W "--dry-run %s" -- "$cur")); compopt -o nospace ;;
    uninstall) COMPREPLY=($(compgen -W "--dry-run" -- "$cur")) ;;
    theme) COMPREPLY=($(compgen -W "list add remove" -- "$cur")) ;;
    preset) COMPREPLY=($(compgen -W "export import" -- "$cur")) ;;
    refind) COMPREPLY=($(compgen -W "--uninstall --accent --scale --timeout" -- "$cur")) ;;
    test) COMPREPLY=($(compgen -W "--screenshot --install-deps" -- "$cur")) ;;
    completion) COMPREPLY=($(compgen -W "bash zsh" -- "$cur")) ;;
    reboot) COMPREPLY=($(compgen -W "--firmware --cancel" -- "$cur")) ;;
  esac
}
complete -F _moderne_boot moderne-boot
""" % (" ".join(COMMANDS), " ".join(KEYS))

ZSH = """#compdef moderne-boot
_moderne_boot() {
  if (( CURRENT == 2 )); then
    compadd %s
    return
  fi
  case $words[2] in
    install) compadd -S '' -- --dry-run %s ;;
    uninstall) compadd -- --dry-run ;;
    theme) compadd list add remove ;;
    preset) compadd export import ;;
    refind) compadd -- --uninstall --accent --scale --timeout ;;
    completion) compadd bash zsh ;;
    reboot) compadd -- --firmware --cancel ;;
  esac
}
_moderne_boot "$@"
""" % (" ".join(COMMANDS), " ".join(KEYS))
