import re
import subprocess

FILTER = r'''
function braces(line,   o, c) { o = gsub(/[{]/, "{", line); c = gsub(/[}]/, "}", line); return o - c }
function retitle(line, pattern, title,   q) {
  if (!match(line, pattern)) return line
  q = substr(line, RSTART, 1)
  return substr(line, 1, RSTART - 1) q title q substr(line, RSTART + RLENGTH)
}
skip { depth += braces($0); if (depth <= 0) skip = 0; next }
/^[[:space:]]*submenu[[:space:]]/ && hideadv && /(Advanced options for|Options avancées pour) / {
  depth = braces($0); skip = depth > 0; next
}
/^[[:space:]]*menuentry[[:space:]]/ && hidemem && /--class memtest/ { depth = braces($0); skip = depth > 0; next }
/^[[:space:]]*(menuentry|submenu)[[:space:]]/ {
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
  if (unres && $0 !~ /--unrestricted/) sub(/\{[[:space:]]*$/, "--unrestricted {")
}
{ print }'''

HIDDEN_CHOICES = ("memtest", "advanced", "firmware")


def hidden(settings, word):
    return word in settings["HIDE_ENTRIES"].replace(",", " ").split()


def filter_args(settings, words, unrestricted_only=False):
    short = settings["SHORT_NAMES"]
    hideadv = "1" if hidden(settings, "advanced") else "0"
    hidemem = "1" if hidden(settings, "memtest") else "0"
    unres = "1" if settings["EDIT_PASSWORD"] == "1" else "0"
    if unrestricted_only:
        short = hideadv = hidemem = "0"
    values = {"short": short, "hideadv": hideadv, "hidemem": hidemem, "unres": unres, "adv": words["adv"],
              "rec": words["rec"], "mem": words["mem"], "ser": words["ser"], "uefi": words["uefi"]}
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
