import re
import subprocess

FILTER = r'''
function braces(line,   o, c) { o = gsub(/[{]/, "{", line); c = gsub(/[}]/, "}", line); return o - c }
function retitle(line, pattern, title,   q) {
  if (!match(line, pattern)) return line
  q = substr(line, RSTART, 1)
  return substr(line, 1, RSTART - 1) q title q substr(line, RSTART + RLENGTH)
}
function title_of(line,   q, rest, e) {
  if (!match(line, /[\047"]/)) return ""
  q = substr(line, RSTART, 1); rest = substr(line, RSTART + 1); e = index(rest, q)
  return e ? substr(rest, 1, e - 1) : ""
}
function set_title(line, title,   start, q, rest, e) {
  if (!match(line, /[\047"]/)) return line
  start = RSTART; q = substr(line, start, 1); rest = substr(line, start + 1); e = index(rest, q)
  if (!e) return line
  return substr(line, 1, start) title substr(rest, e)
}
function add_class(line, class,   start, q, rest, e) {
  if (!match(line, /[\047"]/)) return line
  start = RSTART; q = substr(line, start, 1); rest = substr(line, start + 1); e = index(rest, q)
  if (!e) return line
  return substr(line, 1, start + e) " --class " class substr(rest, e + 1)
}
function table(spec, map,   n, i, k, pairs) {
  n = split(spec, pairs, ";")
  for (i = 1; i <= n; i++) { k = index(pairs[i], "="); if (k > 1) map[substr(pairs[i], 1, k - 1)] = substr(pairs[i], k + 1) }
}
BEGIN { table(names, rename); table(icons, icon) }
skip { depth += braces($0); if (depth <= 0) skip = 0; next }
/^[[:space:]]*submenu[[:space:]]/ && hideadv && /(Advanced options for|Options avancées pour) / {
  depth = braces($0); skip = depth > 0; next
}
/^[[:space:]]*menuentry[[:space:]]/ && hidemem && /--class memtest/ { depth = braces($0); skip = depth > 0; next }
/^[[:space:]]*(menuentry|submenu)[[:space:]]/ {
  prot = 0
  if (index(protect, " recovery ") && /(recovery mode|mode de dépannage|mode de récupération)/) prot = 1
  if (index(protect, " firmware ") && /(uefi-firmware|UEFI Firmware Settings|Paramètres du micrologiciel UEFI)/) prot = 1
  if (index(protect, " memtest ") && /--class memtest/) prot = 1
  if (index(protect, " windows ") && /--class windows/) prot = 1
  if (index(protect, " advanced ") && /^[[:space:]]*submenu[[:space:]]/ && /(Advanced options for|Options avancées pour) /) prot = 1
  if (short) {
    if (match($0, /[\047"](Advanced options for|Options avancées pour) /)) {
      q = substr($0, RSTART, 1); rest = substr($0, RSTART + RLENGTH); e = index(rest, q)
      $0 = substr($0, 1, RSTART) substr(rest, 1, e - 1) " · " adv substr(rest, e)
    }
    if (match($0, /[\047"][^\047"]*, (with|avec) Linux /)) $0 = substr($0, 1, RSTART) "Linux " substr($0, RSTART + RLENGTH)
    sub(/ \((recovery mode|mode de dépannage|mode de récupération)\)/, " · " rec)
    if (/serial console|console série/) $0 = retitle($0, "[\047\"](Memory test|Test de mémoire) \\(memtest86\\+[^\047\"]*\\)[\047\"]", mem " · " ser)
    else $0 = retitle($0, "[\047\"](Memory test|Test de mémoire) \\(memtest86\\+[^\047\"]*\\)[\047\"]", mem)
    $0 = retitle($0, "[\047\"](UEFI Firmware Settings|Paramètres du micrologiciel UEFI)[\047\"]", uefi)
  }
  t = title_of($0)
  if (t ~ /[Ss]napshots?$/ && /^[[:space:]]*submenu[[:space:]]/) {
    if (short) { $0 = set_title($0, snap); t = snap }
    if ($0 !~ /--class snapshot/) $0 = add_class($0, "snapshot")
  }
  if (t in rename) { $0 = set_title($0, rename[t]); t = rename[t] }
  if (t in icon) $0 = add_class($0, icon[t])
  if (unres && !prot && $0 !~ /--unrestricted/) sub(/\{[[:space:]]*$/, "--unrestricted {")
}
{ print }'''

HIDDEN_CHOICES = ("memtest", "advanced", "firmware")


def hidden(settings, word):
    return word in settings["HIDE_ENTRIES"].replace(",", " ").split()


def clean(spec):
    return re.sub(r"[\\'\"]", "", spec)


def parse_table(spec):
    table = {}
    for pair in spec.split(";"):
        key, sep, value = pair.partition("=")
        if sep and key:
            table[key] = value
    return table


def dump_table(table):
    return ";".join(f"{key}={value}" for key, value in table.items())


PROTECT_CHOICES = ("recovery", "firmware", "memtest", "windows", "advanced")


def protect_list(settings):
    words = [w for w in settings["PROTECT_ENTRIES"].replace(",", " ").split() if w in PROTECT_CHOICES]
    return f" {' '.join(words)} " if words and settings["EDIT_PASSWORD"] == "1" else ""


def filter_args(settings, words, unrestricted_only=False):
    short = settings["SHORT_NAMES"]
    hideadv = "1" if hidden(settings, "advanced") else "0"
    hidemem = "1" if hidden(settings, "memtest") else "0"
    unres = "1" if settings["EDIT_PASSWORD"] == "1" else "0"
    if unrestricted_only:
        short = hideadv = hidemem = "0"
    values = {"short": short, "hideadv": hideadv, "hidemem": hidemem, "unres": unres, "adv": words["adv"],
              "rec": words["rec"], "mem": words["mem"], "ser": words["ser"], "uefi": words["uefi"],
              "snap": words["snap"], "names": clean(settings["ENTRY_NAMES"]), "icons": clean(settings["ENTRY_ICONS"]),
              "protect": protect_list(settings)}
    args = []
    for key, value in values.items():
        args += ["-v", f"{key}={value}"]
    return args


def filter_text(text, settings, words, unrestricted_only=False):
    command = ["awk", *filter_args(settings, words, unrestricted_only), FILTER]
    return subprocess.run(command, input=text, capture_output=True, text=True, check=True).stdout


def braces(line):
    return line.count("{") - line.count("}")


def title(line):
    match = re.search(r"['\"]([^'\"]*)['\"]", line)
    return match.group(1) if match else ""


def list_entries(text):
    entries, parent, depth, skip = [], "", 0, False
    for line in text.splitlines():
        if re.match(r"### BEGIN .*moderne_(style|styles|power|password) ###", line):
            skip = True
            continue
        if line.startswith("### END "):
            skip = False
            continue
        if skip:
            continue
        first = line.split()[0] if line.split() else ""
        if re.match(r"(menuentry|submenu)\s", line):
            if first == "menuentry":
                entries.append(title(line))
            else:
                parent = title(line)
            depth = braces(line)
            continue
        if depth > 0:
            if first == "menuentry" and parent:
                entries.append(f"{parent}>{title(line)}")
            depth += braces(line)
            if depth <= 0:
                parent = ""
    return entries


def count_entries(text):
    count, depth, in_sub = 0, 0, False
    for line in text.splitlines():
        if in_sub:
            depth += braces(line)
            if depth <= 0:
                in_sub = False
            continue
        if re.match(r"\s*submenu\s", line):
            count += 1
            depth = braces(line)
            in_sub = depth > 0
            continue
        if re.match(r"\s*menuentry\s", line):
            count += 1
    return count or 6
