# kfx-dedrm Scriptlet — Analisi Tecnica Completa

## Repo
- **URL**: https://github.com/jadehawk/kfx-dedrm
- **Clone locale**: `repos/kfx-dedrm/`
- **Versione**: 0.2.2
- **Autori**: jadehawk (shell scripts/packaging) + Satsuoni (binari nativi DeDRM v10.0.28)

## Panoramica

Scriptlet per Kindle jailbroken che appare nella libreria come un "libro", e quando aperto esegue la decriptazione DRM dei libri KFX/MOBI direttamente sul device. Si appoggia su:
- **SH_Integration** (dal Universal Hotfix) per il lancio
- **kterm** (emulatore terminale) per l'interfaccia utente
- **Binari nativi ARM** di Satsuoni per la decriptazione vera e propria

---

## Architettura a 3 livelli

```
┌─────────────────────────────────────────────────────────┐
│ Livello 1: LAUNCHER (KFX DeDRM.sh)                     │
│ - Visibile in libreria Kindle via SH_Integration        │
│ - Environment setup, kterm discovery, ABI validation    │
│ - Config persistence bridge                             │
│ - Loop riapertura kterm                                 │
├─────────────────────────────────────────────────────────┤
│ Livello 2: MENU TUI (menu.sh dentro kterm)              │
│ - Interfaccia utente: menu, sottomenu, paginazione      │
│ - Parsing menu.json (output scan)                       │
│ - Settings UI                                           │
│ - Comunicazione col launcher via file temporanei        │
├─────────────────────────────────────────────────────────┤
│ Livello 3: BINARI NATIVI (kfxdedrm*)                    │
│ - 4 varianti (ARMHF/soft × c11/old ABI)                │
│ - PLT hooking di OpenSSL in libYJSDK-shared.so          │
│ - Parser Amazon Ion per strutture KFX/DRM               │
│ - Decriptazione AES-CBC, decompressione LZMA            │
└─────────────────────────────────────────────────────────┘
```

**Comunicazione tra livelli:**
- File config: `/mnt/us/extensions/kfxdedrm-scriptlet/config`
- File temporaneo bridge: `/tmp/kfxdedrm-config-request`
- menu.json: scritto dai binari durante scan, letto da menu.sh
- Exit code e stdout

---

## Path sul Kindle

```
/mnt/us/
├── documents/
│   └── KFX DeDRM.sh                        ← Scriptlet (launcher)
└── extensions/
    ├── kfxdedrm-scriptlet/
    │   ├── config                           ← Configurazione utente
    │   ├── VERSION                          ← "0.2.2"
    │   ├── menu.json                        ← Menu KUAL-compatibile + scan results
    │   └── bin/
    │       ├── menu.sh                      ← Menu TUI interattivo
    │       ├── run_cmd.sh                   ← Wrapper esecuzione binari
    │       ├── kfxdedrmhf_c11              ← Binario ARMHF C++11
    │       ├── kfxdedrmhf_old              ← Binario ARMHF old ABI
    │       ├── kfxdedrm_c11                ← Binario soft-float C++11
    │       └── kfxdedrm_old                ← Binario soft-float old ABI
    └── kterm/                               ← Terminal emulator (bundled)
        └── bin/kterm
```

---

## Livello 1: KFX DeDRM.sh (Launcher)

### Metadati SH_Integration
```sh
#!/bin/sh
# Name: KFX DeDRM
# Author: Satsuoni & Jadehawk
# Icon: data:image/png;base64,iVBORw0KGgo...  (250x391px, ~65 KB base64)
```
L'icona PNG è inline nello script come data URI base64 — per questo lo script è ~75 KB.

### Funzioni principali

#### `find_scriptlet_base()`
Cerca la directory dello Scriptlet in ordine:
1. `$KFXDEDRM_BASE` (env var, se definita)
2. `/mnt/us/extensions/kfxdedrm-scriptlet`
3. `/mnt/us/kfxdedrm-scriptlet` (layout legacy pre-0.2.1)
4. Glob: `/mnt/us/*/kfxdedrm-scriptlet`, `/mnt/us/*/*/kfxdedrm-scriptlet`

Validazione: deve contenere `bin/menu.sh` eseguibile.

#### `ensure_config_file()`
Se il config non esiste, lo crea con default:
```
SCAN_PATH=/mnt/us/documents
DEDRM_OUTPUT=/mnt/us/dedrm
KEYFILE_OUTPUT=/mnt/us/dedrm/keyfile.txt
KTERM_PATH=
```
Se esiste ma mancano chiavi (upgrade da versione precedente), le aggiunge in append.

#### `find_kterm()`
Ordine di ricerca:
1. `$KTERM_PATH` (env var o dal config)
2. `/mnt/us/extensions/kterm/bin/kterm`
3. `/mnt/us/kterm/bin/kterm`
4. Glob: `/mnt/us/extensions/*/bin/kterm`
5. Glob: `/mnt/us/*/bin/kterm`
6. Path relativo: `$SCRIPT_DIR/../extensions/kterm/bin/kterm`

#### `validate_kterm()`
Due controlli critici:

**1. Posizione**: kterm DEVE essere sotto `/mnt/us/extensions/`. Se trovato altrove → rifiutato. Testato on-device: la tastiera on-screen di kterm non funziona fuori da quella directory.

**2. Compatibilità ABI**: ispeziona il binario kterm con `grep` per il dynamic linker:
- Contiene `/lib/ld-linux-armhf.so.3` → verifica che il loader esista
- Contiene `/lib/ld-linux.so.3` → verifica che il loader esista
- Loader mancante → blocca avvio, scrive `KFX DeDRM - ERROR.txt` con istruzioni

#### Migrazione layout legacy
Se lo Scriptlet è in `/mnt/us/extensions/kfxdedrm-scriptlet` ma esiste ancora `/mnt/us/kfxdedrm-scriptlet`:
- Copia `config` dalla vecchia alla nuova posizione
- Rimuove directory legacy + vecchio script `DeDRM KFX.sh`

#### Loop principale kterm
```sh
while :; do
    "$KTERM" -e "sh $MENU" -k 1 -o U -s 7 -t UTF-8 $KTERM_FONT_ARGS >/dev/null 2>&1
    status=$?
    if [ -f "$CONFIG_REQUEST" ]; then
        if save_requested_config; then
            continue   # riapre kterm col menu
        fi
    fi
    exit "$status"
done
```

**Parametri kterm:**
- `-e "sh $MENU"` — esegue menu.sh nel terminale
- `-k 1` — tastiera on-screen abilitata
- `-o U` — orientamento Up (portrait)
- `-s 7` — dimensione font
- `-t UTF-8` — codifica terminale

**Config save bridge:** quando l'utente salva settings in menu.sh:
1. menu.sh scrive `/tmp/kfxdedrm-config-request`
2. menu.sh fa `exit 0` → uccide kterm
3. Il launcher rileva il file request
4. `save_requested_config()` valida i path (sotto `/mnt/us`, scan path deve esistere)
5. Se valido → sovrascrive config preservando `KTERM_PATH`
6. `continue` → riapre kterm

Necessario perché menu.sh (dentro kterm) non ha permessi di scrittura diretti al config in certe configurazioni.

---

## Livello 2: menu.sh (Menu TUI)

### Variabili chiave
```sh
BASE=/mnt/us/extensions/kfxdedrm-scriptlet
RUNNER="$BASE/bin/run_cmd.sh"
CONFIG_FILE="$BASE/config"
CONFIG_REQUEST="/tmp/kfxdedrm-config-request"
MENU_JSON="$BASE/menu.json"
BOOKS_FILE="/tmp/kfxdedrm-books.$$"   # PID nel nome per isolamento
BOOKS_PER_PAGE=8
```

### Menu principale
```
============================================
              KFX DeDRM v0.2.2
    Jadehawk (Menu) & Satsuoni (DeDRM)
        Satsuoni DeDRM Tools v10.0.28
============================================

1. DeDRM all KFX
2. Create keyfile for KFX
3. Scan configured folder
4. Scan configured folder + truncate names
5. Settings
6. Credits
Q. Exit

Scan folder: /mnt/us/documents
```

### Routing comandi
| Opzione | Comando run_cmd.sh |
|---------|-------------------|
| 1 (DeDRM all) | `$RUNNER dedrm_all "$SCAN_PATH" "$DEDRM_OUTPUT"` |
| 2 (Keyfile) | `$RUNNER keyfile "$SCAN_PATH" "$KEYFILE_OUTPUT"` |
| 3 (Scan) | `$RUNNER scan "$SCAN_PATH"` → poi lista paginata |
| 4 (Scan trunc) | `$RUNNER scantruncate "$SCAN_PATH"` → poi lista paginata |

### Flusso scan e selezione libro
1. `scan_books()` → `$RUNNER scan "$SCAN_PATH"` — il binario nativo scansiona ricorsivamente, aggiorna `menu.json`
2. `extract_books()` — parsing di `menu.json` con `awk`:
   - Estrae coppie (titolo, path) dai campi `name` e `params` (dove params = `dedrm "path/to/book"`)
3. Risultati in `$BOOKS_FILE` come righe `numero\ttitolo\tpath`
4. `show_books_menu()` — lista paginata (8/pagina), navigazione: N=next, P=prev, R=refresh, B=back, Q=quit
5. Selezione per numero → `$RUNNER dedrm "$book_path" "$DEDRM_OUTPUT"`

### Settings — 4 sottomenu
1. **Scan Folder**: 6 path predefiniti + custom
   - `/mnt/us/documents`
   - `/mnt/us/documents/Items01`, `Items02`
   - `/mnt/us/documents/Downloads`
   - `/mnt/us/documents/Downloads/Items01`, `Items02`
2. **DeDRMed Books Output**: default `/mnt/us/dedrm` o custom
3. **Keyfile Output**: default `/mnt/us/dedrm/keyfile.txt` o custom
4. **kterm Information**: path rilevato, avviso se fuori da `/mnt/us/extensions`

Validazioni:
- Path sotto `/mnt/us`
- Scan folder deve esistere (directory)
- Se scan folder non esiste all'avvio → `SETTINGS_REQUIRED=1`, Settings si apre automaticamente

---

## Livello 3: Binari nativi

### Le 4 varianti

| Binario | ABI | Loader | Kernel min | Priorità probe |
|---------|-----|--------|-----------|----------------|
| `kfxdedrmhf_c11` | hard-float ARMHF | `/lib/ld-linux-armhf.so.3` | 4.1.0 | 1° (preferito) |
| `kfxdedrmhf_old` | hard-float ARMHF | `/lib/ld-linux-armhf.so.3` | 4.1.0 | 2° |
| `kfxdedrm_old` | soft-float | `/lib/ld-linux.so.3` | 3.0.35 | 3° |
| `kfxdedrm_c11` | soft-float | `/lib/ld-linux.so.3` | 3.0.35 | 4° |

Le varianti `_c11` vs `_old` differiscono nel `_GLIBCXX_USE_CXX11_ABI`.

### Meccanismo di probe (`run_cmd.sh`)

```sh
executable=$(check_exec "$SCRIPT_DIR/kfxdedrmhf_c11")
[ -n "$executable" ] || executable=$(check_exec "$SCRIPT_DIR/kfxdedrmhf_old")
[ -n "$executable" ] || executable=$(check_exec "$SCRIPT_DIR/kfxdedrm_old")
[ -n "$executable" ] || executable=$(check_exec "$SCRIPT_DIR/kfxdedrm_c11")
```

`check_exec()` verifica:
1. File eseguibile (`-x`)
2. `<binary> test` eseguito con successo (exit 0)

Il comando `test` nel binario:
1. `dlopen("libYJSDK-shared.so", RTLD_LAZY)` — libreria DRM proprietaria Amazon
2. Cerca il simbolo `_ZN5yjsdk13IBookSecurity11getInstanceERSt10shared_ptrIS0_E` (mangled C++)
3. Istanzia `IBookSecurity`
4. Chiama `setSec()` con parametri fittizi
5. Se tutto OK → return 0

Questo verifica compatibilità ABI + disponibilità del framework DRM Amazon.

### run_cmd.sh — Wrapper esecuzione

#### Rilevamento init system
```sh
if [ -d /etc/upstart ]; then
    INIT_TYPE="upstart"    # Kindle recenti
    . /etc/upstart/functions
else
    INIT_TYPE="sysv"       # Kindle vecchi
    . /etc/rc.d/functions
fi
```

#### Ricerca FBInk
FBInk = tool per scrivere sul framebuffer e-ink. Path di ricerca:
```
/var/tmp, /mnt/us/koreader, /mnt/us/libkh/bin, /mnt/us/linkss/bin,
/mnt/us/linkfonts/bin, /mnt/us/usbnet/bin
```
Fallback: `eips` (tool nativo Kindle) → `true` (noop) se nemmeno eips disponibile.

#### Routing comandi
```sh
case "$1" in
    scan|scantruncate)
        "$executable" "$1" "$2" "$SCRIPTLET_MENU"   # 3° arg = path menu.json
        ;;
    *)
        "$executable" "$@"   # pass-through diretto
        ;;
esac
```

### Comandi binario nativo

| Comando | Args | Funzione |
|---------|------|----------|
| `test` | — | Probe compatibilità (dlopen libYJSDK, test IBookSecurity) |
| `scan` | scan_path, menu_output | Scansiona ricorsivamente, genera menu.json con titoli completi |
| `scantruncate` | scan_path, menu_output | Come scan, titoli troncati a 40 codepoint UTF-8 |
| `keyfile` | scan_path, key_output | Estrae chiavi DRM e le salva in file |
| `dedrm` | book_path, output_folder | Decripta un singolo libro |
| `dedrm_all` | scan_path, output_folder | Decripta tutti i libri trovati |

**Output:**
- KFX → `.kfx-zip` (archivio ZIP dei file decriptati)
- MOBI/AZW3/AZW4 → copia in output folder, decriptato in-place

---

## Meccanismo di decriptazione (dal sorgente C++)

### Approccio: PLT hooking

Il binario usa **PLT hooking** per intercettare le funzioni OpenSSL usate dal framework DRM Amazon:

```
1. dlopen("libYJSDK-shared.so")     ← SDK DRM Amazon
2. dlopen("libcrypto.so")           ← OpenSSL del Kindle
3. plthook: sostituisce nella PLT di libYJSDK:
   - EVP_DecryptInit_ex   → cattura le chiavi AES-128 passate
   - EVP_DecryptUpdate     → monitora dati decriptati
   - EVP_DecryptFinal_ex   → cattura secret candidati
4. Crea libro fittizio (fake.voucher + fake.kfx) con voucher DRM hardcoded
5. Fa aprire il libro fittizio a libYJSDK
6. Cattura le chiavi AES che Amazon SDK usa per decriptarlo
7. Usa le chiavi catturate per decriptare i libri reali
```

### Formato KFX / Amazon Ion
I file KFX usano **Amazon Ion** (formato binario TLV). Il codice include un parser Ion che riconosce:
- `com.amazon.drm.Envelope@1.0/2.0`
- `com.amazon.drm.EncryptedPage@1.0/2.0`
- `com.amazon.drm.PlainText@1.0/2.0`
- `com.amazon.drm.Compressed@1.0`

**Crypto usata:**
- Decriptazione: AES-CBC (via plusaes)
- Decompressione: LZMA (via PocketLZMA)
- ZIP output: via miniz

### Dipendenze a compile-time (dal sorgente)
| Libreria | File | Uso |
|----------|------|-----|
| plthook | `plthook.h`, `plthook_elf.c` | PLT hooking |
| plusaes | `plusaes.hpp` | AES decryption |
| PocketLZMA | `pocketlzma.hpp` | LZMA decompression |
| miniz | `miniz.c`, `miniz.h` | ZIP creation |
| ghc::filesystem | `filesystem.hpp` | Portable C++ filesystem |
| nlohmann/json | **MANCANTE** nel repo | JSON parsing (menu.json) |

**Nota critica**: il sorgente in `third_party/satsuoni/kindle_device/` **non è compilabile** così com'è:
- Manca `json.hpp` (nlohmann/json)
- Manca la configurazione di cross-compilation ARM
- I 4 binari distribuiti sono quelli originali pre-compilati da Satsuoni

---

## menu.json — Struttura

Doppia natura:
- **Statica**: definisce il menu KUAL-compatibile con azioni fisse
- **Dinamica**: la sezione "Books" viene sovrascritta durante scan

```json
{
  "items": [{
    "name": "KFX DeDRM Scriptlet",
    "priority": -1,
    "items": [
      { "name": "DeDRM all KFX", "priority": 1, "action": "bin/run_cmd.sh" },
      { "name": "Create keyfile for KFX", "priority": 2, "action": "bin/run_cmd.sh", "params": "keyfile" },
      { "name": "Books", "priority": 6,
        "items": [
          { "name": "Scan documents folder", "action": "bin/run_cmd.sh", "params": "scan" },
          { "name": "Scan documents folder (truncate names)", "action": "...", "params": "scantruncate" }
        ]
      }
    ]
  }]
}
```

Dopo scan, il binario aggiunge entries dentro `Books.items`:
```json
{ "name": "Titolo Libro", "action": "bin/run_cmd.sh", "params": "dedrm \"/mnt/us/documents/.../libro.kfx\"" }
```

---

## Sistema di configurazione

### File config
Path: `/mnt/us/extensions/kfxdedrm-scriptlet/config`

```
SCAN_PATH=/mnt/us/documents
DEDRM_OUTPUT=/mnt/us/dedrm
KEYFILE_OUTPUT=/mnt/us/dedrm/keyfile.txt
KTERM_PATH=
```

| Chiave | Default | Descrizione |
|--------|---------|-------------|
| `SCAN_PATH` | `/mnt/us/documents` | Root scansione ricorsiva |
| `DEDRM_OUTPUT` | `/mnt/us/dedrm` | Output libri decriptati |
| `KEYFILE_OUTPUT` | `/mnt/us/dedrm/keyfile.txt` | File chiavi DRM |
| `KTERM_PATH` | (vuoto = autodetect) | Override path kterm |

### Bridge pattern per il salvataggio
```
menu.sh → scrive /tmp/kfxdedrm-config-request → exit 0
       ↓ (kterm muore)
launcher → rileva file request → valida → scrive config reale → riapre kterm
```

Necessario perché menu.sh (dentro kterm, processo figlio) potrebbe non avere permessi di scrittura al config.

---

## Integrazione kterm

kterm v2.6 (bfabiszewski) — emulatore terminale per Kindle con tastiera on-screen touch.

### Varianti bundled nei pacchetti di rilascio
- **ARMHF**: per Kindle con loader `ld-linux-armhf.so.3` (modelli recenti)
- **Legacy**: per Kindle con loader `ld-linux.so.3` (modelli vecchi)
- **no-kterm**: per chi ha già kterm installato

### Script kterm.sh (dal bundle)
Autodetect DPI per layout tastiera:
```sh
DPI=$(cat /var/log/Xorg.0.log | grep DPI | sed -n 's/.*(\([0-9]\+\), [0-9]\+).*/\1/p')
if [ ${DPI} -gt 290 ]; then
  PARAM="-l ${EXTENSION}/layouts/keyboard-300dpi.xml"
elif [ ${DPI} -gt 200 ]; then
  PARAM="-l ${EXTENSION}/layouts/keyboard-200dpi.xml"
fi
```

### Vincolo posizionamento
kterm **deve** essere sotto `/mnt/us/extensions/` → altrimenti la tastiera on-screen non funziona (confermato con test on-device). Lo Scriptlet blocca il lancio se kterm è fuori.

### Menu touch nascosto
Dual-touch swipe apre: Font+, Font-, Reverse Colors, Toggle Keyboard, Reset Terminal, Quit.

---

## Gestione UTF-8/CJK

### Nel binario C++ (scantruncate)
Troncamento UTF-8-safe a 40 codepoint:
- Conta i byte leader per determinare la larghezza di ogni carattere (1-4 byte)
- Se >40 codepoint: primi 16 + "..." + ultimi 17 = 36 visibili
- Preserva l'integrità dei caratteri multi-byte

### In menu.sh (display_book_title)
Implementazione POSIX-sh pura con `od` + `awk`:
- `od -An -v -tu1` converte in byte decimali
- `awk` conta codepoint riconoscendo i lead byte (< 128 o >= 192)
- Se >40 codepoint: `dd` taglia per byte offset ai confini di carattere

### Lancio kterm con `-t UTF-8`
Forza codifica terminale UTF-8. La variabile `KTERM_FONT` permette font CJK opzionale.

---

## Sistema di build

### build.bat (Windows)
Produce 3 pacchetti ZIP:

1. `kfx-dedrm-v{version}-kterm-armhf.zip` — con kterm ARMHF
2. `kfx-dedrm-v{version}-kterm-legacy.zip` — con kterm Legacy
3. `kfx-dedrm-v{version}-no-kterm.zip` — senza kterm

**Flusso:**
1. Legge versione da `VERSION`
2. Verifica presenza package kterm (ARMHF e Legacy)
3. **Controllo line ending**: PowerShell verifica che tutti gli `.sh` sotto `src/` abbiano LF (non CRLF). Blocca build se trova CRLF.
4. Per ogni variante: copia `src/` + licenze + sorgenti + eventualmente kterm

### Struttura ZIP
```
COPY TO KINDLE ROOT/            ← SOLO QUESTO va sul Kindle
  documents/
    KFX DeDRM.sh
  extensions/
    kfxdedrm-scriptlet/
      VERSION, menu.json
      bin/
        menu.sh, run_cmd.sh, kfxdedrm*
    kterm/                       ← solo nelle varianti kterm
LICENSE
README.md
THIRD_PARTY_NOTICES.md
VERSION
licenses/kterm-2.6/COPYING
source/
  kterm-2.6/kterm-v2.6-source.zip
  satsuoni-kfx-dedrm-10.0.28-scriptlet/kindle_device/
```

### Compilazione binari nativi
I binari **non sono compilabili** dal repo corrente:
- Manca `json.hpp` (nlohmann/json) — dev'essere scaricato separatamente
- Serve un cross-compiler ARM (es. `arm-linux-gnueabihf-g++` per ARMHF)
- Non c'è Makefile o CMakeLists.txt nel repo
- I 4 binari distribuiti sono quelli originali di Satsuoni v10.0.28

Per ricompilare servirebbe:
1. Scaricare `json.hpp` da https://github.com/nlohmann/json
2. Cross-compiler ARM con supporto per le due ABI
3. Link con `-ldl` (per dlopen)
4. Accesso a headers libYJSDK (non pubblici, sul device in `/usr/include/` o estratti dal firmware)

---

## Ambiente di esecuzione Kindle

- **Shell**: `/bin/sh` (BusyBox ash, NON bash) → solo sintassi POSIX-sh
- **Filesystem root utente**: `/mnt/us/` (partizione USB)
- **Init system**: upstart (recenti) o sysv (vecchi), rilevato a runtime
- **Nessun** bash, python, apt — solo BusyBox e utility ridotte
- **Librerie DRM**: `libYJSDK-shared.so` (proprietaria Amazon), `libcrypto.so` (OpenSSL)
- **LIPC**: Lab126 IPC per comunicazione inter-processo (usato anche da SpiderCat)

---

## Note per lavoro futuro

- Il binario nativo è il componente critico ma non ricompilabile dal repo → se serve una modifica, va fatto reverse engineering o si usa il sorgente come reference
- Il config bridge pattern è un'architettura interessante per le limitazioni di permessi del Kindle
- La scansione è ricorsiva a partire dalla cartella configurata
- Il formato KFX è basato su Amazon Ion — serve un parser Ion per manipolare i file
- La chiave DRM è derivata dal device tramite libYJSDK → non trasferibile ad altri device
- kterm è GPL v3+ → le varianti bundled includono il sorgente come richiesto dalla licenza
