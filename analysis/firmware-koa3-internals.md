# Firmware KOA3 5.18.2.1.1 — Analisi Tecnica

## 1. Panoramica Firmware

| Campo | Valore |
|-------|--------|
| File sorgente | `update_kindle_all_new_oasis_v2_5.18.2.1.1.bin` (360 MB) |
| Formato | Amazon SP01 (signed + encrypted update package) |
| Piattaforma | **Zelda** — NXP i.MX7 Dual (ARM Cortex-A7 dual-core) |
| Dispositivo | Kindle Oasis 3 (2019), codename KOA3 |
| Versione firmware | 5.18.2.1.1 |
| Build string | `015-juno_18020101_stinger_zelda-482111` |
| Build date | Fri Jul 17 07:11:13 UTC 2026 |
| Package ID | `com.lab126.eink.stinger.os` |
| Varianti target | 6 KOA3: WiFi/4G × 8GB/32GB × Global/Japan/India/Champagne |
| Firma | RSA-2048 (`pubprodkey02.pem`), file `.sig` da 256 byte |

### Modelli target (dal manifest update-payload.dat)

Tutti i file immagine risiedono sotto il prefisso `imx7d_zelda/`, confermando il SoC i.MX7 Dual.

---

## 2. Pipeline di Estrazione

### 2.1 Strumento: KindleTool

Compilato da sorgente in `repos/KindleTool/KindleTool/Release/kindletool` (v1.6.6-GIT). Dipendenze: zlib, libarchive, nettle.

### 2.2 Passi

```
SP01 binary (360 MB)
  │
  ├─ kindletool convert -i -k firmware.bin
  │   → tar.gz (343 MB) + metadati Recovery V2
  │
  └─ tar xzf converted.tar.gz
      → file individuali (vedi inventario)
```

Il comando `kindletool info` richiede un serial number del device (16 char). Il comando `extract -u` fallisce perché assume package unsigned — il formato SP01 è sempre firmato. La via corretta è `convert -k` che stripa l'envelope SP01 producendo un tar.gz standard.

### 2.3 Inventario file estratti

| File | Dimensione | Ruolo |
|------|-----------|-------|
| `rootfs.img.gz` | 327 MB | Filesystem root compresso (gzip) |
| `imx7d_zelda/boot.img` | 12 MB | Kernel Linux + initramfs |
| `imx7d_zelda/u-boot.bin` | 507 KB | Bootloader U-Boot |
| `data.stgz` | 9.3 MB | Dati partizione utente (signed tar.gz, formato SP01 annidato) |
| `imx7d_zelda/bios.bin` | 96 KB | Firmware BIOS low-level |
| `imx7d_zelda/s-bios.bin` | 31 KB | Secure BIOS |
| `update-payload.dat` | 441 B | Script di update (checksum MD5 + destinazione per ogni immagine) |
| `*.sig` | 256 B ciascuno | Firme RSA-2048 per ogni file sopra |

### 2.4 update-payload.dat

Formato: `<block_size> <md5> <source_path> <flags> <dest_command>`

```
128 ca60449f...  imx7d_zelda/bios.bin    0    bios.bin
128 d7ea7c7c...  imx7d_zelda/s-bios.bin  0    s-bios.bin
128 4339df07...  imx7d_zelda/u-boot.bin  3    bootloader_bin
128 87f602f8...  imx7d_zelda/boot.img    94   update_image_boot
128 bb3814fc...  rootfs.img.gz           2612 update_image_rootfs
128 0d6077bd...  data.stgz               74   update_data_data
```

I comandi `update_image_*` e `update_data_*` sono handler interni del sistema di update Amazon.

---

## 3. Filesystem Root (rootfs)

### 3.1 Formato immagine

- **rootfs.img.gz** → gunzip → **rootfs.img** (512 MB)
- Tipo: **ext3** (magic `0x53EF` a offset 0x438)
- UUID: `40cc8e2c-8bb9-4c16-876b-e90a55ed591f`
- Linux rev 1.0, per GNU/Linux 2.6.32
- Esplorato con `debugfs` (read-only, non richiede root)

### 3.2 Struttura directory root

```
/
├── app/          # applicazioni Amazon (framework Java/JNI)
├── bin/          # binari base (BusyBox symlinks)
├── chroot/       # ambiente chroot per sandboxing
├── dev/          # device nodes
├── etc/          # configurazione sistema
├── keys/         # chiavi RSA per verifica update
├── lib/          # librerie core (glibc 2.20, ld-linux-armhf)
├── mnt/          # mountpoint (vedi sotto)
├── opt/          # pacchetti opzionali
├── pdata/        # dati persistenti
├── proc/         # procfs
├── sbin/         # binari di sistema
├── sys/          # sysfs
├── system/       # configurazione sistema Amazon
├── tmp/          # temporanei
├── tts/          # text-to-speech engine
├── usr/          # binari e librerie principali
│   ├── bin/      # webreader, kfxreader, browser, etc.
│   └── lib/      # libwebkitgtk, libYJSDK, Lab126 libs
└── var/          # dati variabili (log, stato)
```

### 3.3 Mount points (/etc/fstab)

| Device | Mount | Tipo | Note |
|--------|-------|------|------|
| `/dev/mmcblk0p1` | `/` | ext3 | Root partition, rw,noatime |
| `/dev/loop/0` | `/mnt/base-us` | vfat | Storage utente (loop device), noexec |
| `/dev/mmcblk1p1` | `/mnt/base-mmc` | vfat | SD card esterna (se presente) |
| `fsp#/mnt/base-us` | `/mnt/us` | FUSE | User-facing mount (filtro FUSE), noexec |
| `fsp#/mnt/base-mmc` | `/mnt/mmc` | FUSE | SD card user-facing, exec |
| `proc` | `/proc` | proc | — |
| `sysfs` | `/sys` | sysfs | — |
| `devpts` | `/dev/pts` | devpts | — |

La partizione utente `/mnt/us` è montata **noexec** via FUSE — i binari non possono essere eseguiti direttamente da lì. SpiderCat aggira questo usando `system()` su un comando shell composto, e kfx-dedrm piazza i nativi in un path dove vengono copiati/eseguiti con workaround.

Directory sotto `/mnt`:
- `us` — storage utente visibile via USB
- `base-us` — mount reale sottostante (vfat)
- `mmc` — SD card esterna
- `base-mmc` — mount reale SD
- `rwfs` — filesystem read-write
- `wfm` — waveform data (e-ink display)
- `kfxcache` — cache formato KFX

### 3.4 Readers installati

| Binario | Funzione |
|---------|----------|
| `webreader` | Reader KF8/MOBI (WebKit-based, target SpiderCat) |
| `kfxreader` | Reader KFX (formato moderno, usa libYJSDK) |
| `pdfreader` | Reader PDF |
| `app_ereader` | Reader legacy |
| `WebReaderViewer` | Wrapper/viewer per webreader |
| `browser` | Browser web sperimentale |

---

## 4. Binari Chiave Estratti

Tutti estratti in `firmware/KOA3-5.18.2.1.1/extracted/`.

### 4.1 webreader

| Proprietà | Valore |
|-----------|--------|
| Dimensione | 382 KB |
| Tipo | ELF 32-bit LSB executable, ARM EABI5, ARMHF |
| Linker | `/lib/ld-linux-armhf.so.3` |
| Compilato per | GNU/Linux 2.6.32 |
| Stripped | Sì |
| MD5 | `fa261939a890c0710fb0bcbdf63e8585` |
| e_entry | `0x15b80` |

#### Sezioni rilevanti

| Sezione | VAddr | Dimensione | Permessi |
|---------|-------|-----------|----------|
| `.rel.dyn` | `0x11cd8` | `0xb8` | r-- |
| `.rel.plt` | `0x11d90` | `0x1458` | r-- |
| `.plt` | `0x131f4` | `0x1e98` | r-x |
| `.text` | `0x15090` | `0x38960` | r-x |
| `.rodata` | `0x4d9f8` | `0x14cbb` | r-- |
| `.dynamic` | `0x6e028` | `0x1c8` | rw- |
| **.got** | **`0x6e1f0`** | **`0xa3c`** | **rw-** |
| `.data` | `0x6ec30` | `0x544` | rw- |
| `.bss` | `0x6f178` | `0x938` | rw- |

La GOT si estende da `0x6e1f0` a `0x6ec2c` (0x6e1f0 + 0xa3c), confermando il range `webreader_got_lo=0x6e000` / `webreader_got_hi=0x70000` di offsets.json.

#### Librerie linkate (30 totali)

Principali:
- `libwebkitgtk-1.0.so.0` — engine WebKit (target dell'exploit UAF)
- `libc.so.6` — glibc (contiene `system()`)
- `libMobi.so.1` — parsing formato MOBI/AZW
- `liblipc.so.1` — Lab126 IPC
- `liblab126utils.so.1` — utility Lab126
- `libwinMgrUtils.so.1` — window manager
- `libcjson.so` — JSON parsing
- `liblz4.so` — compressione LZ4
- `libgtk-x11-2.0.so.0` — GTK+ 2 UI
- `libcairo.so.2` — rendering 2D
- `libsoup-2.4.so.1` — HTTP client
- `libpango-1.0.so.0` — text layout
- `libfontconfig.so.1` — font configuration
- `libglib-2.0.so.0` — GLib (contiene `g_strcmp0`)

#### Import chiave per SpiderCat

| Simbolo | PLT address | GOT slot | Ruolo nell'exploit |
|---------|-------------|----------|-------------------|
| `g_strcmp0` | `0x1457c` | **`0x6e878`** | GOT slot sovrascritto con `system()` |
| `LipcSetIntProperty` | `0x13328` | — | Usato nel payload per screensaver |

La PLT stub a `0x1457c` per `g_strcmp0`:
```asm
add  ip, pc, 0, 12       ; ip = pc (page-aligned)
add  ip, ip, 0x5a000     ; ip += offset high
ldr  pc, [ip, 0x2f4]!    ; pc = GOT[0x6e878], jump
```

Reloc confermato: `0x6e878 R_ARM_JUMP_SLOT g_strcmp0`

#### Stringhe notevoli in .rodata

- Manipolazione CSS/font via JavaScript iniettato nei documenti KF8
- Path `/mnt/us/system/kf8` per storage KF8
- Messaggi LIPC: "Webreader cannot open lipC", "Set Lipc Property Error"
- Gestione cache con limiti di memoria sistema

### 4.2 libc.so.6 (glibc 2.20)

| Proprietà | Valore |
|-----------|--------|
| Dimensione | 1.2 MB |
| Tipo | ELF 32-bit LSB shared object, ARM EABI5 |
| MD5 | `a6f3aea40bb4acbe3150ad09a3af61ad` |
| e_entry | `0x166b8` |
| Versione glibc | 2.20 (`libc-2.20.so`, symlinked da `libc.so.6`) |

#### Simboli target SpiderCat

| Simbolo | Offset | Tipo | Note |
|---------|--------|------|------|
| `system` / `__libc_system` | **`0x39b48`** | GLOBAL/WEAK FUNC, 44 byte | Scritto nel GOT di g_strcmp0 |
| `__environ` | **`0x130bb0`** | GLOBAL OBJ, 4 byte | Usato per leak stack pointer |

`system()` è a soli 44 byte — un wrapper minimo che chiama `do_system()` con `/bin/sh -c`. L'exploit SpiderCat sovrascrive il GOT slot di `g_strcmp0` con `libc_base + 0x39b48`, facendo sì che ogni chiamata a `g_strcmp0(str)` equivalga a `system(str)`.

### 4.3 libwebkitgtk-1.0.so.0

| Proprietà | Valore |
|-----------|--------|
| Dimensione | 20 MB |
| Tipo | ELF 32-bit LSB shared object, ARM |
| MD5 | `84765632c93ccdf0f3af87442b632b06` |
| Storage | Dentro `webkit-gtk.sqsh` (squashfs v4.0, zlib, 5.9 MB) nella rootfs |
| File reale | `libwebkitgtk-1.0.so.0.7.2` (symlink chain: `.so.0` → `.so.0.7.2`) |
| Squashfs | 2 inodes, blocksize 131072 |

Questa è la libreria WebKit che contiene la vulnerabilità UAF in `JSArray::sort()` sfruttata da SpiderCat. La versione è basata su WebKitGTK+ molto datata (1.0 API), con engine JavaScriptCore integrato.

La libreria è compressa in un squashfs separato probabilmente per ridurre l'occupazione in RAM — viene loop-mounted on demand.

### 4.4 libYJSDK-shared.so

| Proprietà | Valore |
|-----------|--------|
| Dimensione | 3.1 MB (3,238,156 byte) |
| Tipo | ELF 32-bit LSB shared object, ARM EABI5, GNU/Linux |
| Stripped | Sì |
| Ruolo | Amazon KFX SDK — parsing, rendering e DRM dei libri KFX |

#### Librerie linkate

| Libreria | Ruolo |
|----------|-------|
| `libssl.so.1.0.0` | OpenSSL SSL |
| `libcrypto.so.1.0.0` | OpenSSL crypto (target PLT hook) |
| `libYJFastMetricsShared.so` | Metriche Amazon |
| `libicui18n.so.65` | ICU internazionalizzazione |
| `libicuuc.so.65` | ICU unicode |
| `libicuio.so.65` | ICU I/O |
| `libicudata.so.65` | ICU data |
| `libstdc++.so.6` | C++ standard library |
| `libm.so.6` | Math |
| `libpthread.so.0` | Threading |
| `libdl.so.2` | Dynamic loading |
| `librt.so.1` | Realtime extensions |

#### Import OpenSSL (target PLT hooking kfx-dedrm)

Queste sono le funzioni che kfx-dedrm intercetta tramite PLT hooking per catturare chiavi e plaintext AES:

**Crittografia simmetrica (AES-CBC):**
- `EVP_CIPHER_CTX_new` — allocazione contesto cifratura
- `EVP_CIPHER_CTX_free` — deallocazione
- `EVP_aes_128_cbc` — selezione AES-128-CBC
- `EVP_aes_256_cbc` — selezione AES-256-CBC
- **`EVP_DecryptUpdate`** — decriptazione incrementale (hook primario)
- **`EVP_DecryptFinal_ex`** — finalizzazione decriptazione (hook primario)

**Hashing e HMAC:**
- `EVP_sha256` — selezione SHA-256
- `EVP_DigestInit` / `EVP_DigestUpdate` / `EVP_DigestFinal` — pipeline digest
- `EVP_MD_CTX_create` / `EVP_MD_CTX_destroy` — contesto digest
- `HMAC` — HMAC one-shot
- `EVP_get_digestbyname` — lookup digest per nome

**Verifica firma:**
- `EVP_PKEY_CTX_new` / `EVP_PKEY_CTX_free` — contesto chiave pubblica
- `EVP_PKEY_verify_init` / `EVP_PKEY_verify` — verifica firma RSA
- `EVP_PKEY_CTX_ctrl` — parametri verifica
- `EVP_PKEY_free` — deallocazione chiave

#### Namespace esportati

- `yjsdk::` — SDK principale (IonWriter, PropertyValue, CoreObject, RubyContent, SharedUnicodeBuf)
- `yjds::` — data structures (PropertyList, ImmutableString, StringTable, Range)
- `yjio::` — I/O (SimpleIStream, SimpleOStream, FilenameUtils)
- `boost::filesystem::` — operazioni filesystem

---

## 5. Verifica Offset SpiderCat

L'entry `KOA3-5.18.2.1.1` è presente nel database `offsets.json` di SpiderCat. Tutti i valori sono stati verificati contro i binari reali estratti dal firmware.

### 5.1 Tabella di verifica

| Campo | Valore offsets.json | Valore verificato | Match |
|-------|-------------------|-------------------|-------|
| `e_entry` | `0x15b80` | `0x15b80` (rizin `iH`) | ✅ |
| `g_strcmp0_got` | `0x6e878` | `0x6e878` (R_ARM_JUMP_SLOT reloc) | ✅ |
| `system` | `0x39b48` | `0x39b48` (symbol export libc) | ✅ |
| `__environ` | `0x130bb0` | `0x130bb0` (symbol export libc) | ✅ |
| `webreader_base` | `0x8000` | — (virtual base, non verificabile staticamente) | — |
| `webreader_got_lo` | `0x6e000` | GOT sezione a `0x6e1f0` (dentro range) | ✅ |
| `webreader_got_hi` | `0x70000` | GOT+data+bss fino a `0x6fab0` (dentro range) | ✅ |
| `free_got` | `0x6e5f0` | — (reloc non verificato singolarmente) | — |
| `libc_md5` | `a6f3aea40bb4acbe3150ad09a3af61ad` | Identico (`md5sum libc.so.6`) | ✅ |
| `webreader_md5` | `fa261939a890c0710fb0bcbdf63e8585` | Identico (`md5sum webreader`) | ✅ |
| `webkit_md5` | `84765632c93ccdf0f3af87442b632b06` | Identico (`md5sum libwebkitgtk-1.0.so.0`) | ✅ |
| `webkit_index` | `11` | Undicesima libreria nella lista NEEDED | ✅ |
| `libc_index` | `31` | — (posizione nella link map runtime) | — |

### 5.2 Modelli che condividono lo stesso e_entry (0x15b80)

Tutti i firmware 5.18.x su 4 modelli diversi hanno lo stesso webreader binary (stessa e_entry):

1. PW4-5.18.1
2. PW4-5.18.1.1.1
3. PW6-5.18.1 / 5.18.2 / 5.18.3 / 5.18.4 / 5.18.4.0.1
4. KT4-5.18.1
5. **KOA3-5.18.1 / 5.18.2 / 5.18.2.1.1**

### 5.3 Copertura KOA3 nel database

Il database contiene 15 entry KOA3, coprendo 3 generazioni di webreader (3 diversi e_entry):

| e_entry | Firmware | Note |
|---------|----------|------|
| `0x160dc` | 5.16.3 → 5.16.8 | Generazione più vecchia |
| `0x15af8` | 5.16.9 → 5.17.1.0.3 | Intermedia |
| `0x15b80` | 5.18.1 → 5.18.2.1.1 | Corrente (nostro firmware) |

### 5.4 Offset candidati GOT per ASLR bypass

L'entry include 8 simboli "O" (candidati GOT slot per il probing ASLR) con i rispettivi offset noti in libc:

| GOT slot (webreader) | Offset libc | Simbolo |
|----------------------|-------------|---------|
| — | `0x5e988` | `fwrite` |
| — | `0x46b9c` | `fprintf` |
| — | `0x5d404` | `fclose` |
| — | `0x5e3ac` | `fread` |
| — | `0x5d928` | `fflush` |
| — | `0x5e210` | `fputs` |
| — | `0x78760` | `memset` |
| — | `0x7e140` | `memcpy` |

L'exploit legge il valore risolto di questi GOT slot a runtime, sottrae l'offset noto, e ottiene `libc_base`. Da lì calcola `system = libc_base + 0x39b48`.

---

## 6. Verifica kfx-dedrm

### 6.1 Target confermato

`libYJSDK-shared.so` è presente nel firmware e importa direttamente le funzioni OpenSSL `EVP_DecryptUpdate` e `EVP_DecryptFinal_ex` tramite PLT da `libcrypto.so.1.0.0`.

Il tool nativo di kfx-dedrm (compilato per ARMHF) esegue PLT hooking di queste due funzioni per intercettare:
- **Chiave AES** passata a `EVP_DecryptInit_ex` (catturata indirettamente)
- **Ciphertext** e **plaintext** durante `EVP_DecryptUpdate`
- **Padding finale** durante `EVP_DecryptFinal_ex`

### 6.2 Versione OpenSSL

Il firmware usa **OpenSSL 1.0.x** (`libssl.so.1.0.0` / `libcrypto.so.1.0.0`), una versione datata. Il PLT hooking funziona perché le funzioni EVP hanno un'ABI stabile tra minor versions di OpenSSL 1.0.

### 6.3 ABI compatibilità

Il firmware usa **ARMHF** (hard-float ABI):
- webreader: `interpreter /lib/ld-linux-armhf.so.3`
- libc: `ld-linux-armhf.so.3`
- libYJSDK: ELF EABI5

kfx-dedrm include 4 varianti binarie (ARMHF/soft × c11/old) per coprire diversi firmware. Per KOA3-5.18.2.1.1, serve la variante **ARMHF c11**.

---

## 7. Ecosistema Lab126

### 7.1 Librerie proprietarie

| Libreria | Funzione |
|----------|----------|
| `liblipc.so.1` | Lab126 IPC (Inter-Process Communication) — il bus messaggi del Kindle |
| `liblipc++.so.1` | Wrapper C++ per LIPC |
| `liblipc_python.so.1` | Binding Python per LIPC |
| `liblab126utils.so.1` | Utility generiche Lab126 |
| `liblab126utils_advanced.so.1` | Utility avanzate |
| `liblab126utils_weblab.so.1` | Utility per esperimenti web |
| `liblab126graphics.so.1` | Grafica e rendering e-ink |
| `liblab126IGL.so.1` | Graphics layer (IGL = Internal Graphics Layer?) |
| `liblab126_convert.so.1` | Conversione formati |
| `libMobi.so.1` | Parsing MOBI/AZW/PRC |
| `libwinMgrUtils.so.1` | Window manager utilities |
| `libmetrics.so.1` | Telemetria Amazon |
| `libtodoKindle.so.1` | Task management (note, segnalibri?) |
| `libmesquitelipc.so.1` | LIPC per framework Mesquite |
| `libYJSDK-shared.so` | KFX SDK (parsing, DRM, rendering Ion) |
| `libYJFastMetricsShared.so` | Metriche veloci per KFX |

### 7.2 Stack software

- **Init**: upstart/sysv
- **Shell**: BusyBox ash (POSIX-sh only, no bash)
- **Display**: GTK+ 2 su X11 (`libgtk-x11-2.0.so.0`, `libgdk-x11-2.0.so.0`)
- **Rendering**: Cairo 2 (`libcairo.so.2`)
- **Text**: Pango + FreeType + Fontconfig
- **Web**: WebKitGTK+ 1.0 (molto datato), libsoup 2.4
- **HTTP**: libcurl (per download contenuti)
- **Crypto**: OpenSSL 1.0.x (`libssl.so.1.0.0`, `libcrypto.so.1.0.0`)
- **Unicode**: ICU 65
- **Compressione**: zlib, LZ4, LZMA
- **JSON**: cJSON
- **Immagini**: libjpeg 8, libpng 1.6, libjpegXR
- **IPC**: LIPC (proprietario Lab126)
- **C library**: glibc 2.20

---

## 8. Path su disco

| Risorsa | Path locale |
|---------|-------------|
| Firmware originale | `~/Downloads/update_kindle_all_new_oasis_v2_5.18.2.1.1.bin` |
| Firmware estratto | `firmware/KOA3-5.18.2.1.1/` |
| rootfs.img | `firmware/KOA3-5.18.2.1.1/rootfs.img` |
| Binari estratti | `firmware/KOA3-5.18.2.1.1/extracted/` |
| webreader | `extracted/webreader` |
| libc.so.6 | `extracted/libc.so.6` |
| libwebkitgtk | `extracted/libwebkitgtk-1.0.so.0` |
| libYJSDK | `extracted/libYJSDK-shared.so` |
| webkit squashfs | `extracted/webkit-gtk.sqsh` → `extracted/webkit-gtk/` |
| KindleTool | `repos/KindleTool/KindleTool/Release/kindletool` |
| SpiderCat offsets | `repos/SpiderCat/offsets.json` |

---

## 9. Analisi Ghidra Headless — webreader

Analisi automatica con Ghidra 12.2 (ARM:LE:32:v7, Cortex-A7).

### 9.1 Statistiche generali

| Metrica | Valore |
|---------|--------|
| Funzioni identificate | **2006** |
| Image base | `0x8000` (confermato `webreader_base` in offsets.json) |
| .text size | 231,776 bytes (0x15090–0x4d9ef) |
| .rodata size | 85,179 bytes (0x4d9f8–0x626b2) |
| .got size | 2,620 bytes (0x6e1f0–0x6ec2b) |
| PLT entries | 7,832 bytes = ~651 simboli importati (0x131f4–0x1508b) |

### 9.2 g_strcmp0 — il GOT target dell'exploit

| Dato | Valore |
|------|--------|
| PLT stub | `0x1457c: adr r12, 0x14584` → `add r12, r12, #0x5a000` → `ldr pc, [r12, #0x2f4]!` |
| GOT slot | `0x6e878` (R_ARM_JUMP_SLOT) |
| Valore GOT (pre-risoluzione) | `0x0007026c` (punta a stub EXTERNAL) |
| **Cross-references totali** | **80 chiamate** da 20+ funzioni |
| Funzioni chiamanti (sample) | FUN_0001b3e4 (5×), FUN_0001c75c (3×), FUN_0001fab0 (4×), FUN_0003c138 (2×), FUN_000407ac |

SpiderCat sovrascrive questo GOT slot con l'indirizzo di `system()` in libc. Poiché `g_strcmp0` è chiamata 80 volte in webreader, qualsiasi confronto di stringhe successivo alla sovrascrittura invocherà `system()` con il primo argomento come comando.

### 9.3 PLT Mechanism (ARM)

```asm
; g_strcmp0 PLT stub
0x1457c: adr   r12, 0x14584       ; r12 = PC + offset = 0x14584
0x14580: add   r12, r12, #0x5a000 ; r12 = 0x14584 + 0x5a000 = 0x6e584
0x14584: ldr   pc, [r12, #0x2f4]! ; pc = *(0x6e584 + 0x2f4) = *(0x6e878)
                                   ; 0x6e878 = GOT slot per g_strcmp0
```

Lazy binding: al primo uso, il GOT contiene l'indirizzo dello stub di risoluzione (0x0007026c → `_dl_runtime_resolve`). Dopo la risoluzione, il GOT conterrà l'indirizzo reale di `g_strcmp0` in libglib. SpiderCat sovrascrive con `system@libc`.

### 9.4 Funzioni più grandi (candidati per rendering engine)

| Address | Size | Note |
|---------|------|------|
| FUN_00021a7c | 5,916 B | Probabile rendering/layout principale |
| FUN_00045844 | 4,492 B | |
| FUN_0002fab0 | 4,364 B | |
| FUN_00049f54 | 4,220 B | In .rodata zone (helper/init) |
| FUN_00046b18 | 3,408 B | |
| FUN_00044abc | 3,268 B | |
| FUN_0001a108 | 3,012 B | |
| FUN_0004b2d0 | 2,788 B | |
| FUN_0003f694 | 2,448 B | |
| FUN_0001ff90 | 2,320 B | |

### 9.5 Entry point

```
entry @0x15b80 (48 bytes) → _start → __libc_start_main(main, ...)
```

L'entry point è il classico `_start` CRT0 che chiama `__libc_start_main` passando il puntatore a `main()`.

### 9.6 Progetto Ghidra

Il progetto Ghidra con l'analisi completa di webreader è salvato in `/tmp/ghidra-kindle-project/kindle_analysis.rep/`. Può essere riaperto con Ghidra GUI per navigazione interattiva dei disassembly e decompilazioni.

---

## 10. Init System e Servizi

### 10.1 Upstart

Il Kindle usa **Upstart** come init system (non systemd/sysvinit). I file `.conf` sono in `/etc/upstart/`.

**Servizi chiave:**

| Servizio | Trigger | Note |
|----------|---------|------|
| `framework.conf` | `contentpack_font_ready` | Java framework principale, respawn. **Flag kill: `/mnt/us/DONT_START_FRAMEWORK`** |
| `webreader.conf` | `contentpack_font_ready` | WebKit reader, `nice -n -2`, respawn, stderr → `/tmp/webreader.err` |
| `kfxreader.conf` | `started lab126_gui` / `framework_ready` | Reader KFX, registra app notebook |
| `contentpackd.conf` | — | Content pack daemon |
| `dbus.conf` | — | D-Bus system bus |
| `audiomgrd.conf` | — | Audio manager |
| `btd.conf` / `btfd.conf` | — | Bluetooth |
| `cron.conf` | — | Cron daemon |

**Variabili environment** (`/etc/upstart/env`):
- `DISPLAY=:0.0` (X11 display)
- `HOME=/tmp/root`
- `LANG` / `LC_ALL` da `/var/local/system/locale`
- `KINDLE_TZ` da `/var/local/system/tzVar`

### 10.2 Flag `/mnt/us/DONT_START_FRAMEWORK`

Se presente su user partition, il `framework.conf` esegue `stop` → il Java framework non parte → si può interagire via USB shell. Meccanismo noto usato nei jailbreak per diagnostica.

### 10.3 BusyBox e shell

- `/bin/sh` → symlink a `/bin/busybox` (ash shell, POSIX-sh only)
- `/bin/busybox` è un binario regolare (non symlink)

### 10.4 Librerie crittografiche

| Libreria | Versione | Uso |
|----------|----------|-----|
| `libssl.so.1.0.0` + `libcrypto.so.1.0.0` | OpenSSL 1.0.x | DRM (libYJSDK), TLS |
| `libssl3.so` | NSS 3.x | Browser/networking |
| `libmbedcrypto.so` | mbed TLS | Lightweight crypto |
| `libxmlsec1-openssl.so.1.2.16` | XML Security | Firma XML |

---

## 11. Note per analisi futura

- Il rootfs.img può essere esplorato ulteriormente con `debugfs` per estrarre altri binari, configurazioni, script di init
- Per analisi Ghidra approfondita dei binari, usare `ghidra-headless` con architettura ARM:LE:32:v7 (Cortex-A7)
- I file `.sig` permettono di verificare l'integrità delle immagini con la chiave pubblica Amazon (non inclusa nel firmware, è nel bootloader/TEE)
- `data.stgz` è un altro package SP01 annidato che contiene dati per la partizione `/mnt/us`
- `boot.img` può essere estratto con `unpackbootimg` per separare kernel e initramfs
