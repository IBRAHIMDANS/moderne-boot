<p align="center">
  <img src="src/moderne_boot/icon.svg" alt="Logo de Moderne Boot" width="112" height="112">
</p>

<h1 align="center">Moderne Boot</h1>

<p align="center">
  <b>Un thème de démarrage moderne pour GRUB, Plymouth et rEFInd, et l'application pour le régler.</b><br>
  Prévisualisé avant de toucher à quoi que ce soit, conservé après chaque mise à jour de GRUB, annulable en une commande.
</p>

<p align="center">
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/releases/latest"><img src="https://img.shields.io/github/v/release/IBRAHIMDANS/moderne-boot?label=version&color=7c5cff" alt="Dernière version"></a>
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/releases"><img src="https://img.shields.io/github/downloads/IBRAHIMDANS/moderne-boot/total?label=t%C3%A9l%C3%A9chargements&color=2f80ed" alt="Téléchargements"></a>
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/actions/workflows/ci.yml"><img src="https://github.com/IBRAHIMDANS/moderne-boot/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/test%C3%A9%20sur-GRUB%202.12-27ae60" alt="Testé sur GRUB 2.12">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-blue.svg" alt="Licence : MIT"></a>
</p>

<p align="center">
  <a href="README.md">English version</a>
</p>

<p align="center">
  <img src="docs/screenshots/default-fr.png" alt="Le menu GRUB Moderne : un panneau translucide sur un dégradé violet sombre, Ubuntu sélectionné" width="820"><br>
  <sub>Fond dégradé, menu translucide, une icône par système, une couleur d'accent pour la sélection et le compte à rebours.</sub>
</p>

| Fond personnalisé | Plymouth (déverrouillage du disque) | Variante rEFInd |
| --- | --- | --- |
| ![](docs/screenshots/custom-background.png) | ![](docs/screenshots/plymouth.png) | ![](docs/screenshots/refind.png) |

<p align="center">
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/releases/latest"><img src="https://img.shields.io/badge/T%C3%A9l%C3%A9charger-.deb%20%C2%B7%20fichier%20unique-7c5cff?style=for-the-badge&logo=linux&logoColor=white" alt="Télécharger la dernière version"></a>
</p>

<p align="center">
  <a href="#installation-grub--plymouth">Installer</a>
  ·
  <a href="#styles">Styles</a>
  ·
  <a href="#dépannage">Dépannage</a>
  ·
  <a href="CHANGELOG.md">Nouveautés</a>
  ·
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/issues/new/choose">Signaler un bug</a>
</p>

<p align="center">
  <sub>Si votre écran de démarrage vous plaît davantage, une ⭐ sur GitHub aide d'autres personnes à le trouver.</sub>
</p>

## Démarrage rapide

```bash
sudo apt install ./moderne-boot_1.0.1_all.deb   # Debian, Ubuntu, Mint, Pop!_OS…
moderne-boot install --dry-run                  # voir ce qui changerait, rien n'est modifié
moderne-boot                                    # choisir un style, puis « Appliquer »
```

Ou ouvrez **Moderne Boot** depuis le menu des applications. Pas de paquet ? Le binaire en un seul
fichier de la page Releases s'utilise tel quel : `chmod +x moderne-boot && ./moderne-boot`
([détails](#installation-grub--plymouth)).

## Sommaire

- [Ce qui le distingue](#ce-qui-le-distingue) · [Fonctionnalités](#fonctionnalités) · [Gestionnaire de configuration](#gestionnaire-de-configuration) · [Styles](#styles)
- [Installation](#installation-grub--plymouth) · [Garder un menu en bonne santé](#garder-un-menu-en-bonne-santé) · [Partager sa configuration](#partager-sa-configuration) · [Variante rEFInd](#variante-refind)
- [Dépannage](#dépannage) · [Développement](#développement) · [Notes techniques](#notes-techniques) · [Licence](#licence)

## Ce qui le distingue

La plupart des thèmes GRUB sont un dossier d'images et un `theme.txt` à copier à la main.
moderne-boot gère tout le menu de démarrage autour du thème :

- **Voir avant de toucher** : `moderne-boot install --dry-run` montre chaque fichier qui serait
  modifié, le diff de `/etc/default/grub` et le menu tel qu'il apparaîtra ; `moderne-boot test`
  ouvre le vrai menu dans une machine virtuelle.
- **Résiste aux mises à jour de GRUB** : un hook du gestionnaire de paquets remet le thème, les noms
  courts et les entrées masquées après chaque mise à jour de GRUB (`apt` et `pacman`), et
  `moderne-boot doctor` explique ce qui ne va pas quand le menu ne s'affiche pas.
- **N'importe quel thème, avec tous les extras** : `moderne-boot theme add` importe un thème GRUB
  depuis un dossier ou une archive ; il profite des noms courts, des entrées masquées, du mot de
  passe, des entrées Redémarrer / Éteindre et du changement de thème au démarrage, comme les styles
  intégrés.
- **Annuler en une commande** : chaque changement de réglages est conservé, `moderne-boot rollback`
  revient en arrière.
- **Partager une configuration en une ligne** : `moderne-boot preset export` affiche un code court
  `mb1:` que n'importe qui applique avec `moderne-boot preset import`.
- **Des entrées propres** : renommer n'importe quelle entrée, lui donner une icône, masquer celles
  qui ne servent jamais ; les instantanés Btrfs (grub-btrfs, Timeshift) ont une entrée courte
  « Instantanés » avec sa propre icône.
- **Accessible** : un style à fort contraste avec un texte plus grand.

## Fonctionnalités

- **Thème GRUB** avec icônes pour Ubuntu, Windows, Debian, Fedora, Arch, Mint, Manjaro, Pop!_OS,
  openSUSE, Kali, elementary, firmware, recovery, memtest, redémarrer et éteindre (logos des
  systèmes en couleur, ou tout en monochrome)
- **Noms d'entrées courts** : « Ubuntu · options avancées », « Linux 6.8.0-155 · récupération »,
  « Test mémoire » au lieu des longs titres par défaut ; test mémoire, options avancées et
  paramètres UEFI masquables
- **5 couleurs d'accent** : violet, bleu, vert, orange, rose
- **Version HiDPI / 4K**, choisie automatiquement selon la résolution
- **6 langues** (fr, en, es, de, it, pt), détectées depuis la langue du système
- **Menu à la taille de ses entrées**, barre de défilement seulement si nécessaire
- **Détection de Windows** (os-prober), avec une entrée courte « Windows » s'il est le seul autre système
- **Entrées Redémarrer / Éteindre**, **dernier choix retenu** (seulement si GRUB peut l'enregistrer)
- **Fond personnalisé**, assombri automatiquement pour garder le menu lisible
- **Écran Plymouth** assorti : barre de progression, messages et saisie du mot de passe des
  disques chiffrés
- **Dossier de fonds** : une image différente à chaque démarrage
- **Variante rEFInd** en grandes tuiles
- Installation en une commande, désinstallation qui restaure vos réglages

## Gestionnaire de configuration

Après la première installation, deux outils sont disponibles sur le système ; le dossier téléchargé
n'est plus nécessaire :

- **`moderne-boot`** : menus au clavier dans le terminal (style, couleur, police, compte à rebours,
  délai, langue, titre, fond, icônes, position du panneau, système par défaut, entrées masquées,
  mot de passe d'édition, options, aperçu, test, export/import, appliquer, redémarrer sur…,
  désinstaller). Fonctionne en SSH.
- **Moderne Boot** (menu des applications, ou `moderne-boot gui`) : fenêtre GTK 4 / libadwaita avec
  aperçu du style et un bouton « Aperçu exact » qui capture le vrai menu avec les réglages en cours.
  « Appliquer » demande le mot de passe administrateur.

<p align="center">
  <img src="docs/screenshots/gui-window.png" alt="La fenêtre Moderne Boot : aperçu du menu de démarrage à gauche, style, couleur, police et options du menu à droite" width="760">
</p>

- **`moderne-boot test`** (« Tester » dans les deux gestionnaires) : génère le thème avec les
  réglages choisis et ouvre le vrai menu GRUB, avec les entrées de ce PC, dans une fenêtre QEMU.
  Rien n'est modifié sur le système. Il faut QEMU, OVMF, xorriso, mtools et les modules EFI de GRUB :
  s'il en manque, les deux gestionnaires les listent et proposent de les installer (ou lancez
  `sudo moderne-boot test --install-deps`).

Les réglages s'exportent dans un fichier et s'importent sur un autre PC.

**Redémarrer une seule fois sur un autre système**, sans changer le système par défaut (via
`grub-reboot`) :

```bash
moderne-boot entries          # liste les entrées du menu
moderne-boot reboot windows   # première entrée qui contient « windows »
```

Aussi dans le menu du terminal et dans le menu de la fenêtre (« Redémarrer sur… »).

Raccourcis clavier dans le menu GRUB : `x` Windows, `t` Thème, `r` Redémarrer, `s` Éteindre (mêmes
touches en QWERTY, AZERTY et QWERTZ). Ils sont rappelés sous le menu.

Les deux lisent et écrivent `/etc/moderne-boot.conf` : relancer `moderne-boot install` sans option conserve
les réglages précédents. Les variables passées en ligne de commande sont prioritaires.

## Changer de thème au démarrage

Le menu contient une entrée **Thème** qui ouvre Moderne / Moderne · Clair / Sidebar / HUD. Le choix recharge le menu
immédiatement et est mémorisé pour les démarrages suivants (seulement là où GRUB peut l'enregistrer,
voir [Dépannage](#dépannage)). Désactivable avec `STYLE_MENU=0`. L'écran Plymouth garde le style
choisi à l'installation.

## Styles

Cinq dispositions, au choix avec `STYLE=` à l'installation, plus les thèmes importés. L'écran
Plymouth suit le même style.

| `moderne` (ici avec `COUNTDOWN=ring`) | `light` |
| --- | --- |
| ![moderne](docs/screenshots/style-moderne-ring.png) | ![light](docs/screenshots/style-light.png) |
| **`sidebar`** | **`hud`** |
| ![sidebar](docs/screenshots/style-sidebar.png) | ![hud](docs/screenshots/style-hud.png) |
| **`contrast`** | |
| ![contrast](docs/screenshots/style-contrast.png) | |

- **moderne** : panneau vitré, fond en dégradé (par défaut). `PANEL=left` ou `right` le décale sur le côté.
- **light** : la même disposition sur fond clair, texte foncé.
- **sidebar** : colonne vitrée sur toute la hauteur à gauche, fond étoilé avec constellation.
- **hud** : look terminal vert, police à chasse fixe, compte à rebours circulaire, coins en équerre. `ACCENT` est ignoré.
- **contrast** : fond noir, texte blanc en gras, sélection jaune, aides plus grandes. `ACCENT` est ignoré.

### Thèmes importés

```bash
sudo moderne-boot theme add ~/Téléchargements/un-theme-grub.tar.gz   # dossier, .tar.* ou .zip
sudo moderne-boot install STYLE=un-theme-grub
moderne-boot theme list
sudo moderne-boot theme remove un-theme-grub
```

Le thème garde son apparence ; moderne-boot ajoute ses fonctionnalités autour et complète les icônes
manquantes des entrées Redémarrer, Éteindre, Thème et Instantanés. Les scripts d'installation fournis
avec le thème ne sont jamais copiés ni exécutés.

## Installation (GRUB + Plymouth)

**Avec le paquet Debian/Ubuntu** (page Releases), puis appliquer le thème depuis le gestionnaire :

```bash
sudo apt install ./moderne-boot_1.0.1_all.deb && moderne-boot
```

**Arch Linux et Fedora** : `packaging/arch/PKGBUILD` (`makepkg -si`) et
`packaging/rpm/moderne-boot.spec` (`rpmbuild -ba`) empaquettent le binaire de la release, avec la page
de manuel et la complétion shell.

**Avec le binaire en un seul fichier** (aussi sur la page Releases, ne demande que Python 3) :

```bash
chmod +x moderne-boot
sudo ./moderne-boot install       # se copie aussi dans /usr/local/bin/moderne-boot
```

**Portable, seul le thème est installé** : le même fichier se lance depuis n'importe où, une clé
USB comprise. `./moderne-boot` et `./moderne-boot gui` ouvrent les gestionnaires directement depuis
le fichier, et `INSTALL_APP=0` applique le thème sans copier l'outil, l'entrée de menu ni le crochet
de mise à jour de GRUB (le thème n'est alors pas remis tout seul après une mise à jour de GRUB :
relancez le fichier).

```bash
./moderne-boot install --dry-run                 # aperçu, pas besoin d'être root
sudo ./moderne-boot install INSTALL_APP=0        # seulement le thème, l'outil reste sur la clé
sudo ./moderne-boot uninstall                    # retour au menu d'origine
```

**Depuis les sources** :

```bash
git clone https://github.com/IBRAHIMDANS/moderne-boot.git
cd moderne-boot
make bin                          # dist/moderne-boot
sudo dist/moderne-boot install
```

Pour voir d'abord ce qui changerait, sans rien toucher (pas besoin de root) :

```bash
moderne-boot install --dry-run STYLE=light
```

La commande liste les fichiers créés, modifiés ou désactivés, montre le diff de
`/etc/default/grub` et le menu de démarrage tel qu'il apparaîtra.

Après l'installation, redémarrez pour le voir. Les options s'écrivent `CLÉ=valeur` après `install` :

```bash
sudo moderne-boot install ACCENT=bleu TIMEOUT=10
sudo moderne-boot install STYLE=hud
sudo moderne-boot install BACKGROUND=~/Images/fond.jpg TITLE="Bienvenue"
sudo moderne-boot install BACKGROUND=desktop ACCENT=wallpaper   # assorti au fond d'écran du bureau
sudo moderne-boot install ACCENT='#3584e4'                      # n'importe quelle couleur
```

| Option | Valeurs (défaut en premier) | Effet |
| --- | --- | --- |
| `STYLE` | `moderne`, `light`, `sidebar`, `hud`, `contrast`, un thème importé | Disposition (voir [Styles](#styles)) |
| `COUNTDOWN` | `bar`, `ring` | Forme du compte à rebours pour les styles `moderne`, `light` et `contrast` |
| `PANEL` | `center`, `left`, `right` | Position du panneau pour les styles `moderne`, `light` et `contrast` |
| `ICONS` | `color`, `mono` | Logos des systèmes en couleur (Windows bleu, Ubuntu orange…) ou tous de la couleur du texte |
| `FONT` | `inter`, `noto`, `dejavu` | Police du texte (`hud` utilise toujours JetBrains Mono) |
| `STYLE_MENU` | `1` / `0` | Entrée **Thème** dans le menu GRUB pour changer de style au démarrage |
| `INSTALL_APP` | `1` / `0` | Installer le gestionnaire de configuration `moderne-boot` |
| `ACCENT` | `violet`, `bleu`, `vert`, `orange`, `rose`, `auto`, `wallpaper`, `#rrggbb` | Couleur de la sélection et du compte à rebours. `auto` suit la distribution (Ubuntu orange, Fedora bleu…), `wallpaper` la tire du fond |
| `BACKGROUND` | chemin d'une image PNG/JPG, un dossier, ou `desktop` | Votre fond (assombri automatiquement). Un dossier affiche une image différente à chaque démarrage. `desktop` reprend le fond d'écran GNOME, KDE ou Xfce actuel, flouté, et le suit : quand le fond d'écran change, le menu est mis à jour au prochain arrêt (`moderne-boot-sync.service`) |
| `SEAMLESS` | `1` / `0` | Garde le mode vidéo de GRUB pour Linux (`GRUB_GFXPAYLOAD_LINUX=keep`) : pas de clignotement avant l'écran de démarrage |
| `TITLE` | texte | Titre personnalisé à la place de « Choisissez un système » |
| `THEME_LANG` | `auto`, `fr`, `en`, `es`, `de`, `it`, `pt` | Langue des textes |
| `SCALE` | `auto`, `1`, `2` | `2` = écran 4K / HiDPI |
| `GFXMODE` | ex. `1920x1080` | Forcer la résolution de GRUB |
| `TIMEOUT` | `5` | Secondes avant démarrage automatique |
| `REMEMBER` | `auto`, `1`, `0` | Retenir le dernier choix (`auto` : seulement si `/boot` le permet) |
| `OS_PROBER` | `1`, `0` | Détecter les autres systèmes |
| `SHORT_NAMES` | `1`, `0` | Noms courts : « Windows » au lieu de « Windows Boot Manager (sur /dev/…) », « Ubuntu · options avancées », « Linux 6.8.0 · récupération », « Test mémoire », « Paramètres UEFI » |
| `HIDE_ENTRIES` | parmi `memtest advanced firmware` | Entrées à masquer (séparées par des espaces) |
| `ENTRY_NAMES` | `Ancien titre=Nouveau titre;…` | Renommer des entrées (titres listés par `moderne-boot entries`) |
| `ENTRY_ICONS` | `Titre=icône;…` | Icône d'une entrée : `arch`, `debian`, `fedora`, `windows`, `linux`… |
| `DEFAULT_ENTRY` | un titre d'entrée, par ex. `Windows` | Toujours démarrer cette entrée par défaut (`moderne-boot entries` liste les titres). Vide : dernier choix ou première entrée |
| `EDIT_PASSWORD` | `0`, `1` | Demande un mot de passe (utilisateur `admin`) avant de modifier une entrée (`e`) ou d'ouvrir la console (`c`). Le démarrage reste libre. La première fois, fournir le hachage dans `EDIT_PASSWORD_HASH` (issu de `grub-mkpasswd-pbkdf2`) ; les deux gestionnaires s'en chargent |
| `PROTECT_ENTRIES` | parmi `recovery firmware windows memtest advanced` | Avec `EDIT_PASSWORD=1`, ces entrées demandent aussi le mot de passe (sinon le mode de récupération ouvre un shell root à n'importe qui) |
| `POWER_ENTRIES` | `1`, `0` | Entrées Redémarrer / Éteindre |
| `RECOVERY` | `1`, `0` | `0` masque les entrées « recovery mode » |
| `HIDE_MENU` | `0`, `1` | `1` masque le menu s'il n'y a qu'un système (Échap pour l'afficher) |
| `MAX_VISIBLE` | `8` | Lignes visibles avant défilement |
| `SHOW_VERSION` | `1`, `0` | Version de GRUB en bas à droite |
| `TUNE` | `0`, `1` | Petite mélodie à l'apparition du menu |
| `PLYMOUTH` | `1`, `0` | Installer l'écran de démarrage assorti (ignoré sans Plymouth) |

Relancer `moderne-boot install` remplace l'installation précédente. Le relancer après l'ajout d'un système
pour que le menu soit redimensionné.

### Désinstaller

```bash
moderne-boot uninstall --dry-run   # ce qui serait retiré ou restauré
sudo moderne-boot uninstall
```

Restaure `/etc/default/grub`, retire le thème, les entrées ajoutées et le thème Plymouth, et remet
les scripts GRUB d'origine. Avec le paquet, `sudo apt remove moderne-boot` fait la même chose.

Les noms courts, les entrées masquées et le mot de passe d'édition passent par de petits relais
(`/etc/grub.d/*.moderne`) qui exécutent les scripts d'origine, rendus non exécutables. Si une mise à
jour de GRUB rend un original de nouveau exécutable, son relais s'efface ; le hook du gestionnaire
de paquets lance alors `moderne-boot repair`, qui réapplique le thème. Si `grub-mkconfig` échoue avec
les relais, l'installeur remet lui-même les originaux.

## Garder un menu en bonne santé

```bash
moderne-boot status           # ce qui est installé, réparation auto, synchro du fond, prochain démarrage
moderne-boot doctor           # version de GRUB, UEFI / Secure Boot, menu masqué, os-prober, place sur /boot, durée du dernier démarrage…
sudo moderne-boot repair      # réappliquer le thème si une mise à jour de GRUB en a défait une partie
moderne-boot history          # réglages précédents, du plus récent au plus ancien
sudo moderne-boot rollback    # revenir aux réglages précédents (rollback 3 : trois changements en arrière)
moderne-boot reboot --firmware   # redémarrer dans les paramètres UEFI
moderne-boot reboot --cancel     # annuler un démarrage unique prévu avec « reboot <entrée> »
```

## Partager sa configuration

```bash
moderne-boot preset export                  # affiche mb1:eNo…
sudo moderne-boot preset import mb1:eNo…    # appliquer le look de quelqu'un d'autre (--dry-run pour voir)
```

Le code ne contient que l'apparence : chemins des fonds, entrée par défaut, entrées renommées et mot
de passe en sont exclus.

## Variante rEFInd

rEFInd est un autre gestionnaire de démarrage, qui affiche de grandes tuiles côte à côte.

```bash
sudo apt install refind          # répondre Oui pour l'installer sur la partition EFI
sudo moderne-boot refind         # options : --accent, --scale, --timeout
sudo moderne-boot refind --uninstall
```

rEFInd devient l'entrée de démarrage par défaut ; GRUB reste installé et accessible depuis rEFInd.
Pour remettre GRUB par défaut : menu de démarrage du firmware ou `efibootmgr -o`.

Limites : rEFInd n'est pas traduit et ses polices ne contiennent que l'ASCII, les libellés restent
en anglais sans accents. Le paquet Ubuntu n'est pas signé par Microsoft : avec Secure Boot, l'installer
avec `sudo refind-install --shim /boot/efi/EFI/ubuntu/shimx64.efi` puis enrôler la clé au redémarrage.

## Dépannage

- **« error: sparse file not allowed » en choisissant une entrée** : GRUB ne peut pas enregistrer
  son choix sur ce disque (Btrfs, ZFS, LVM, RAID ou `/boot` chiffré). `REMEMBER=auto` le détecte ;
  sinon réinstaller avec `REMEMBER=0`.
- **Écran noir ou texte minuscule** : forcer la résolution avec `GFXMODE=1920x1080` ou `SCALE=1`.
- **Windows absent** : installer `os-prober` et relancer `moderne-boot install`.
- **Icône manquante** : lister les classes du menu avec
  `sudo grep -o -- '--class [a-z0-9_-]*' /boot/grub/grub.cfg | sort -u`, puis ajouter
  `<classe>.png` dans `boot/grub/themes/Moderne/<style>/icons/`, ou ajouter un alias dans
  `tools/build_assets/icons.py` et régénérer.
- **Tester Plymouth sans redémarrer**, depuis une console texte (Ctrl+Alt+F3) :
  `sudo plymouthd; sudo plymouth --show-splash; sleep 5; sudo plymouth quit`

## Développement

```
src/moderne_boot/      l'application (installeur, filtre des entrées, menu terminal, fenêtre GTK, test en VM)
tools/build_assets/    génère images, polices et icônes dans src/moderne_boot/data/
themes/plymouth/       sources du thème Plymouth
packaging/             paquets Debian, Arch et Fedora, page de manuel
tests/                 tests unitaires et instantanés de référence d'une installation sur un faux système
```

Prérequis : Python 3 avec Pillow 12.1.1 (`pip install Pillow==12.1.1` ; d'autres versions dessinent
des pixels légèrement différents), `grub-mkfont` (paquet `grub-common`) et les polices DejaVu, Noto
Sans et JetBrains Mono (Inter est fournie dans `tools/fonts/`).

```bash
make test        # génère les fichiers et lance les tests
make dist        # dist/moderne-boot, le .deb et l'archive des sources, copiés dans ~/moderne-boot-dist
make previews    # docs/screenshots, nécessite les outils de `moderne-boot test`
PYTHONPATH=src python3 -m moderne_boot entries   # lancer depuis les sources
```

`man moderne-boot` documente chaque commande ; `moderne-boot completion bash|zsh` affiche la
complétion shell (installée avec les paquets et par `moderne-boot install`).

`tests/snapshot.py` réécrit les instantanés de référence après un changement voulu.
Pousser une étiquette `v*` construit le binaire et le paquet et les joint à une release GitHub.

## Notes techniques

Le moteur de thèmes de GRUB a quelques comportements non documentés que ce thème contourne :

- **Les barres de progression font au moins 28 px** (valeur codée en dur dans `gui_progress_bar.c`).
  Les images de la barre ont un haut et un bas transparents : seule une bande fine est visible.
- **La ligne sélectionnée est décalée de la marge de son cadre.** GRUB décale le contenu d'une ligne
  des marges de son image ; les lignes non sélectionnées ont un cadre transparent aux mêmes marges
  (`item_*.png`) pour que rien ne bouge au défilement.
- **Lignes visibles** = `(hauteur + espacement - 2 × item_padding - marges des cadres) /
  (item_height + espacement)`. L'installeur compte les entrées de `grub.cfg` et dimensionne le menu
  avec cette formule.
- **`grub-mkfont` ajoute le style au nom de la police** (`-n "Nom Bold"` donne « Nom Bold Bold ») :
  les polices sont générées avec `-n Moderne`.
- **Les composants image sont dessinés au-dessus du menu** : impossible d'assombrir par un calque,
  le fond personnalisé est donc assombri à l'installation.
- **Scripts Plymouth** : une variable assignée dans une fonction est locale, les sprites durables
  sont dans `global.*`. Les images sont étirées sans découpe en 9, le champ du mot de passe est
  donc dessiné à sa taille finale.
- **Polices rEFInd** : les glyphes doivent être noirs, rEFInd les inverse en blanc sur fond sombre.

Testé sous QEMU/OVMF avec GRUB 2.12, Plymouth sur Ubuntu 24.04 (noyau 6.8) et rEFInd 0.13.2.

## Licence

Réalisé par [@ibrahimdans](https://github.com/IBRAHIMDANS) (Ibrahima DANSOKO).

[MIT](LICENSE). Les icônes des systèmes sont des dessins au trait simplifiés, pas les logos officiels, sauf le logo Windows, marque de Microsoft, utilisé pour identifier le système.
Polices : Inter, Noto Sans et JetBrains Mono sous licence SIL Open Font License, DejaVu sous licence
Bitstream Vera ; les textes sont dans [`licenses/`](licenses).
