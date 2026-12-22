# Firmware Kindle Paperwhite 2026 (5.20.3) — Analisi Tecnica

## 1. Panoramica Firmware

| Campo | Valore |
|-------|--------|
| File sorgente | `update_kindle_paperwhite_2026_5.20.3.bin` (606 MB) |
| Formato | Amazon SP01 (signed + encrypted update package) |
| Piattaforma | **Amaro5** (codename Platao5) — MediaTek MT8512 (ARM Cortex-A53) |
| Dispositivo | Kindle Paperwhite 2026 |
| Versione firmware | 5.20.3 |
| Build string | `081-juno_2003_amaro_platao5-497790` |
| Build date | Fri Nov 27 04:04:26 PM UTC 2026 |
| Package ID | `com.lab126.eink.amaro.os` |
| Varianti target | 9 device ID: 0x18B8, 0x18B7, 0x18B6, 0x1723–0x1725, 0x1720–0x1722 |
| Codename u-boot | **Bellatrix** |
| Firma | RSA-2048, file `.sig` da 256 byte |

---

## 2. Pipeline di Estrazione

### 2.1 Strumento: KindleTool

Compilato da sorgente in `repos/KindleTool/KindleTool/Release/kindletool`.

### 2.2 Passi

```
SP01 binary (606 MB)
  │
  ├─ kindletool convert -i -k firmware.bin
  │   → tar.gz (~580 MB) + metadati Recovery V2
  │
  └─ tar xzf converted.tar.gz
      → file individuali
```

### 2.3 Inventario file estratti

| File | Dimensione | Ruolo |
|------|-----------|-------|
| `rootfs.img.gz` | 456 MB | Filesystem root compresso (gzip) |
| `rootfs.img` | 1.3 GB | Filesystem root decompresso (ext2) |
| `boot_images/boot.img` | 10.6 MB | Kernel + initramfs (FIT image come DTB) |
| `boot_images/u-boot.bin` | 717 KB | Bootloader U-Boot (FIT image) |
| `boot_images/bl2.img` | 183 KB | MediaTek BL2 bootloader (EMMC_BOOT header) |
| `boot_images/tee.img` | 630 KB | OP-TEE Trusted Execution Environment (FIT image) |
| `boot_images/quickboot.img` | 213 KB | Fast boot image (FIT image) |
| `data.stgz` | 142 MB | Dati partizione utente (formato SP01 annidato) |
| `update-payload.dat` | 586 B | Manifest update con MD5 per ogni immagine |
| `metadata.txt` | 112 B | Versioni bootloader |

### 2.4 update-payload.dat

```
128 a3ef31aa...  metadata.txt              0    metadata
128 7b31e356...  boot_images/u-boot.bin    5    bootloader_bin
128 0e71ad00...  boot_images/boot.img      81   update_image_boot
128 6659946e...  boot_images/bl2.img       1    update_image_bl2
128 8fbc71b2...  boot_images/tee.img       4    update_image_tee
128 2de638aa...  boot_images/quickboot.img 1    update_image_quickboot
128 6555b70e...  rootfs.img.gz             3645 update_image_rootfs
128 6f0d2c54...  data.stgz                 1134 update_data_data
```

### 2.5 metadata.txt (versioni bootloader)

```
bootloader_version.kernel=2
bootloader_version.quickboot=1
bootloader_version.lk=1
bootloader_version.tee=1
bootloader_version.u-boot=2
```

---

## 3. Boot Chain

Catena di boot **completamente diversa** dal KOA3 (che aveva solo u-boot + boot.img). Il PW2026 usa un boot flow MediaTek multi-stage:

```
bl2.img (MediaTek BL2, EMMC_BOOT)
  → tee.img (OP-TEE, ARM TrustZone)
    → u-boot.bin (U-Boot "Bellatrix")
      → boot.img (Linux kernel 5.15.41 + initramfs)
        → quickboot.img (fast resume from suspend)
```

### 3.1 bl2.img — MediaTek Boot ROM Stage 2

- **Formato**: raw binary con header `EMMC_BOOT` + `BRLYT` + `FILE_INFO`
- **Ruolo**: primo codice eseguito dopo la ROM. Inizializza DRAM, carica TEE e U-Boot
- **Anti-rollback**: firmato, non modificabile senza chiave OEM

### 3.2 tee.img — OP-TEE (Trusted Execution Environment)

- **Formato**: FIT image (Device Tree Blob v17)
- **Contenuto**: OP-TEE OS per ARM TrustZone
- **Stringhe chiave**: `mediatek_sip_svc`, `arm_arch_svc`, `opteed_std`, `opteed_fast`, `tee_ta_open_session`, `tee_ta_close_session`
- **Dimensione**: 630 KB
- **Ruolo**: isola operazioni crittografiche, gestione chiavi DRM, Secure Boot verification

### 3.3 u-boot.bin — U-Boot "Bellatrix"

- **Formato**: FIT image (DTB v17)
- **Stringhe chiave**: `U-Boot fitImage for Bellatrix`, `MediaTek`, `bootcmd=booteink;`, `Android Fastboot`, `bootdelay=2`
- **Supporta**: Android Verified Boot (`libavb`), fastboot, boot da mmc0boot0/mmc0boot1
- **Boot counter**: `bootcount reached MAX (%u)` — recovery automatico dopo boot falliti

### 3.4 boot.img — Kernel Linux

- **Formato**: FIT image (DTB v17, 10.6 MB)
- **Kernel**: `5.15.41-lab126` (LTS 5.15 con patch Lab126)
- **Init**: `mkdosfs` integrato per formattazione partizione utente al primo boot
- **AVB**: Android Verified Boot con `root=PARTUUID=$(ANDROID_SYSTEM_PARTUUID)` e dm-verity (`root=/dev/dm-%lld`)
- **Nota**: `dm-verity` suggerisce filesystem root verificato crittograficamente — ostacolo significativo per modifiche rootfs

### 3.5 quickboot.img

- **Formato**: FIT image (DTB v17, 213 KB)
- **Ruolo**: snapshot di stato per resume rapido da suspend (bypass del boot completo)

---

## 4. Filesystem Root (rootfs)

### 4.1 Formato immagine

- **rootfs.img.gz** → gunzip → **rootfs.img** (1.3 GB)
- Tipo: **ext2** (no journal, a differenza di ext3 su KOA3)
- UUID: `6a913eeb-8de9-4f25-bd08-d437b1bd1844`
- Block size: 4096
- Inodes: 42,240 (32,421 liberi)
- Blocchi: 322,489 (141,446 liberi = ~44% libero)

### 4.2 Layout partizioni (da /etc/fstab)

| Device | Mount | Tipo | Note |
|--------|-------|------|------|
| `/dev/mmcblk0p1` | `/` | ext3 | Rootfs, rw,noatime,nodiratime |
| `/dev/mmcblk1p1` | `/mnt/base-mmc` | vfat | SD card esterna (se presente) |
| `fsp#/mnt/base-us` | `/mnt/us` | fuse | Partizione utente (FAT32 via fsp) |
| `fsp#/mnt/base-mmc` | `/mnt/mmc` | fuse | SD card via fsp |
| `/proc`, `/sys`, `/dev/pts`, `/proc/bus/usb` | standard | | |

**Differenza da KOA3**: mmcblk**0** (non mmcblk2), no partizione `/var/local/` separata (era mmcblk2p6 su KOA3). Partizione singola + fuse overlay.

### 4.3 Struttura directory root

```
/
├── app/                    # Applicazioni Java/React Native Kindle
│   ├── bin/                # KPPMainApp, whisperstore, KindleSyncService, ...
│   ├── lib/                # NDK shared libs (ReactNative, MyScript, hermes, ...)
│   ├── info/               # Dove vengono registrate le app
│   ├── registry/           # Install scripts per app registrate
│   ├── KPPPillow/          # UI framework Pillow
│   ├── KPPMainApp/         # App principale
│   ├── KPPStore/           # Store
│   └── version_*.txt       # ~50 file versione componenti
├── bin/                    # Shell e utilities base
│   ├── bash                # ← NUOVO: bash completo (KOA3 solo busybox ash)
│   ├── busybox             # BusyBox multi-call
│   ├── chattr.e2fsprogs    # ← NUOVO: chattr con nome esplicito
│   └── ...
├── chroot-edgeai/          # Chroot 64-bit per EdgeAI/ASR (vuoto nel rootfs, popolato a runtime)
├── keys/                   # Directory chiavi (vuota nel rootfs)
├── lib/
│   ├── libc.so.6           # glibc 2.35 (KOA3: glibc 2.??)
│   ├── modules/5.15.41-lab126/
│   ├── firmware/            # WiFi, touch, haptics firmware blobs
│   └── optee_armtz/         # 5 Trusted Applications per OP-TEE
├── opt/
│   ├── amazon/             # Data whitelists, demo, ebook config, kug
│   ├── zbluetooth/         # Bluetooth config
│   └── var/
├── sbin/
│   ├── mntroot             # Toggle rootfs rw/ro (come KOA3)
│   ├── volumd              # Volume daemon
│   ├── usbnetwork          # Script wrapper USB networking
│   └── ...
├── system/bin/sh           # Shell minimale (Android-style path)
├── tts/conf/               # Voci TTS: Joanna, Salli (en_US), Lea (fr), Lucia (es), Bianca (it), Vicki (de), Vitória (pt_BR)
├── usr/
│   ├── bin/                # ~400+ binari (reader, browser, daemons, tools)
│   ├── java/               # OpenJDK 21.0.13 (KOA3: Java più vecchio)
│   ├── lib/                # ~500+ shared libraries
│   ├── local/sbin/         # Vuoto nel rootfs (dropbear installato da jailbreak?)
│   └── sbin/               # System daemons (volumd, telnetd, sshd tools, iptables, ...)
└── etc/
    └── upstart/            # 130+ service definitions
```

---

## 5. Kernel e Moduli

### 5.1 Versione

- **Kernel**: `5.15.41-lab126` (Linux LTS 5.15, con patch Amazon Lab126)
- **Architettura**: ARM 32-bit (armhf) nonostante il SoC MT8512 sia ARMv8/64-bit
- **Confronto KOA3**: `4.1.15-lab126` (Linux 4.1, molto più vecchio)

### 5.2 Moduli kernel

#### In-tree (`kernel/`)

| Modulo | Path | Ruolo |
|--------|------|-------|
| `evbug.ko` | drivers/input | Debug input events |
| `focaltech` (dir) | drivers/input/touchscreen | Touchscreen Focaltech |
| `pt5` (dir) | drivers/input/touchscreen | Touchscreen alternativo |
| `ili211x` (dir) | drivers/input/touchscreen | Touchscreen ILI211x |
| `mediatek/` | drivers/misc | Driver MediaTek platform |
| `mediatek/cfa/` | drivers/misc | Content-aware frame adaptation |
| `mediatek/et/` | drivers/misc | E-ink timing? |
| `mediatek/hwtcon_v2/` | drivers/misc | **Hardware TCON v2** (e-ink controller) |
| `libcomposite.ko` | drivers/usb/gadget | USB gadget composite |
| `usb/gadget/function/` | drivers/usb | USB gadget functions |
| `usb/gadget/legacy/` | drivers/usb | Legacy USB gadget |
| `usb/phy/` | drivers/usb | USB PHY |
| `configfs/` | fs | Config filesystem |
| `wireless/` | net | WiFi stack |

#### Out-of-tree (`extra/`)

| Modulo | Dimensione | Ruolo |
|--------|-----------|-------|
| `falcon.ko` | — | Amazon device monitoring/security |
| `wmt_drv.ko` | — | MediaTek WMT (Wireless Management Toolkit) driver |
| `wmt_chrdev_wifi.ko` | — | WMT WiFi character device |
| `wlan_drv_gen4m.ko` | — | **WiFi driver Gen4M** (MediaTek MT76xx) |
| `wmt_cdev_bt.ko` | — | WMT Bluetooth character device |

### 5.3 Firmware blobs (`/lib/firmware/`)

| File | Ruolo |
|------|-------|
| `WMT_SOC.cfg`, `WMT_STEP.cfg` | MediaTek WMT config |
| `wifi.cfg` | WiFi configuration |
| `soc2_1_ram_mcu_2_1_hdr.bin` | MediaTek combo chip MCU firmware |
| `soc2_1_ram_bt_2_1_hdr.bin` | Bluetooth firmware |
| `soc2_1_patch_mcu_2_1_hdr.bin` | MCU patch |
| `soc2_1_ram_wifi_2_1_hdr.bin` | WiFi firmware |
| `WIFI_RAM_CODE_soc2_1_2_1.bin` | WiFi RAM code |
| `regulatory.db` | Regulatory database |
| `touch/` | Firmware touch: Focaltech, Goodix, 7010_tt |
| `haptics/` | 2 config files per attuatore aptico |

### 5.4 OP-TEE Trusted Applications (`/lib/optee_armtz/`)

5 TA files (UUID-based):
- `2bc36ea4-80bc-44d9-a63d-356f79701060.ta`
- `2f2811b2-2f2a-4894-aee8-b5d26087975e.ta`
- `5a8fcf35-8e6d-4196-9a52-c3eb1429b5a5.ta`
- `75c028e4-c9b3-415b-a189-fe8cfb01eefd.ta`
- `a6f722d3-faec-4906-bfc4-e8938373faab.ta`

Ruoli probabili: secure storage, key management, DRM key unwrap, device attestation, fscrypt key derivation.

---

## 6. Binari Chiave — Analisi

### 6.1 webreader (436 KB)

| Campo | Valore |
|-------|--------|
| Tipo | ELF 32-bit ARM, dynamically linked, stripped |
| Entry | 0x34a98 |
| Ruolo | Reader principale per contenuti Kindle (KFX, MOBI, AZW) |

**Dipendenze principali**:
- `libwebkitgtk-1.0.so.0` — WebKit engine (per rendering contenuti HTML/KFX)
- `libMobi.so.1` — Parsing formato MOBI/AZW
- `liblipc.so.1.0` — Lab126 IPC
- `libcjson.so.1`, `liblz4.so.1` — JSON parsing, compressione
- `libicuuc.so.65` — ICU Unicode
- GTK+2 / Cairo / Pango / libsoup stack

**Stringhe rilevanti**: API WebKit estese (`webkit_set_kindle_resource_guid`, `webkit_web_view_render_to_cairo_surface_full`, `webkit_decode_bitmap_image_with_id`), integrazione Mobi.

### 6.2 WebReaderViewer (73 KB)

Viewer secondario, stesso stack di webreader (WebKitGTK + libMobi + GTK+2). Aggiunge `libxml2.so.2`.

### 6.3 pdfreader (48 KB)

| Campo | Valore |
|-------|--------|
| Tipo | ELF 32-bit ARM, dynamically linked, stripped |
| Ruolo | Reader PDF con engine Foxit |

**Dipendenze chiave**:
- `libFoxitWrapper.so.1` — Wrapper Foxit SDK
- `libfpdfemb.so` — Foxit PDF embedded
- `libcrypto.so.3`, `libssl.so.3` — **OpenSSL 3** (per PDF con DRM Adobe)
- `liblab126graphics.so.1.0`, `libdevice-cap.so.1`

### 6.4 app_ereader (400 KB) — LEGACY

| Campo | Valore |
|-------|--------|
| Tipo | ELF 32-bit ARM, EABI5 |
| Linker | `/lib/ld-linux.so.3` (vecchio, non armhf) |
| Compilato per | GNU/Linux **2.6.16** |
| Timestamp | **5 Apr 2016** |
| Ruolo | BSA (Broadcom/Bluetooth Stack Application) server |

**Questo binario è del 2016**, compilato per kernel 2.6.16. NON è un e-reader nonostante il nome — è il server BSA per Bluetooth (`BSA_SERVER`, `app_av_build_notification_response`, `Amazon Fulfillment Service`). Probabilmente un legacy binary incluso per compatibilità Bluetooth.

### 6.5 chromium.sqsh (108 MB) — Browser Chromium/CEF

| Campo | Valore |
|-------|--------|
| Tipo | SquashFS v4.0, zlib compressed |
| Dimensione | 108 MB compresso, 272 inodes |
| Engine | **CEF (Chromium Embedded Framework)** |
| Versione CEF | **1.0.423.0** (build 6548426409) |
| App | KindleEinkBrowser J20.3 |
| Binary | `kindle_cef_browser` (212 KB) |
| Core | `libcef.so` (**137 MB** decompresso!) |

**Contenuto SquashFS**:
- `kindle_cef_browser` — launcher con API `kindle::KindleChromiumRuntime`, `kindle::KindleWebView`
- `libcef.so` (137 MB) — Chromium core
- `libKindleWebView.so.1.0` (1.4 MB) — API Kindle per il browser
- `libEGL.so` (1.4 MB), `libGLESv2.so` (7.4 MB) — GPU rendering
- `libvk_swiftshader.so` (2.6 MB), `libvulkan.so.1` (1.2 MB) — Vulkan software rasterizer
- `chrome-sandbox` (59 KB, **SUID root**) — sandbox process
- `v8_context_snapshot.bin` — V8 JavaScript engine snapshot
- `icudtl.dat` (10.8 MB) — ICU data
- `chrome_100_percent.pak`, `chrome_200_percent.pak` — risorse UI
- `locales/` — 70+ localizzazioni
- `libatk-bridge-2.0.so`, `libatspi.so` — accessibilità

**API KindleWebView** (da strings): `LoadUrl`, `GoBack/Forward`, `StopLoading`, `Reload`, `SetDarkMode`, `SetJavascriptEnabled`, `SetImagesEnabled`, `LoadArticleMode`, `LoadWebMode`, `ClearAllCookies`, `NotifyMemoryPressure`, `RegisterSchemeHandler`, `IsDistillerUrl`.

**Questo è un upgrade MASSIVO**: KOA3 usava solo WebKitGTK (18 MB). PW2026 ha **ENTRAMBI**: WebKitGTK per il reader + Chromium/CEF per il browser web. Il browser è in squashfs montato a loop per risparmiare spazio rootfs.

### 6.6 libYJSDK-shared.so (5.2 MB)

| Campo | Valore |
|-------|--------|
| Tipo | ELF 32-bit ARM, shared object, stripped |
| Dimensione | 5,432,152 byte (KOA3: 3.1 MB → **+70%**) |

**Dipendenze**: ICU 65, SQLite3, pthreads, libYJFastMetricsShared.

**Stringhe chiave (C++ demangled)**:
- Namespace `yjsdk::` — SDK principale
- `yjfp::Key` — gestione chiavi crittografiche con hashtable
- `yjsdk::StreamParser`, `yjsdk::IonWriter`, `yjsdk::YJCanonicalIonWriter` — parser/writer Amazon Ion
- `yjsdk::IKFXObject`, `yjsdk::KFXObject` — oggetti formato KFX
- `yjsdk::DigitalBook` — rappresentazione libro digitale
- `yjsdk::VersionInfo`, `yjsdk::SDLVersionStructHandler` — versioning SDL
- `yjsdk::SymbolManager`, `yjds::IStringTable` — symbol tables
- `yjsdk::KFXIDToEIDMap`, `yjsdk::KFXWriterOptions` — mapping ID KFX
- `yjsdk::ClonerContext` — clonazione contenuti

**Confronto con KOA3**: stessi namespace e pattern, ma 70% più grande → più funzionalità KFX e probabilmente KFX v2/v3 support.

### 6.7 libMobi.so (1.1 MB)

Libreria per formato MOBI/AZW. Usata da webreader e WebReaderViewer.

### 6.8 libFoxitWrapper.so (260 KB)

Wrapper attorno a `libReadFoxitPDFSDK_9x_Wrappers_shared.so` (274 KB) — Foxit SDK **9.x** per rendering PDF.

### 6.9 minerva_service (14 KB)

| Campo | Valore |
|-------|--------|
| Tipo | ELF 32-bit ARM, dynamically linked, stripped |
| Ruolo | Amazon Minerva metrics/telemetry service |

**Dipendenze**: ACE (Amazon Common Ecosystem) framework — `libace_aipc`, `libace_minerva_core`, `libace_dispatcher`, `libacehal_device_info`, `libacehal_kv_storage`, `libace_osal`, `libaceipc`.

**Funzionalità**: upload metriche, flush buffer, purge dati (14 giorni retention), LIPC integration via `com.acs.minerva`.

### 6.10 einkttsdaemon (135 KB)

| Campo | Valore |
|-------|--------|
| Ruolo | Text-to-Speech daemon per e-ink |

**Dipendenze chiave**:
- `libIvonaEInkAPI.so.1.0`, `libIvonaEInkCommon.so.1.0` — Engine TTS Ivona (acquisita da Amazon → Polly)
- `libaudioClient.so.1.0`, `libmixerAPI.so.1` — Audio output
- `libbroadcast.so.1`, `libipcf4.so`, `libipcn.so.0` — IPC inter-processo

**Voci disponibili** (`/tts/conf/`): Joanna, Salli (en_US), Lea (fr_FR), Lucia (es_ES), Bianca (it_IT), Vicki (de_DE), Vitória (pt_BR).

### 6.11 tee-supplicant (35 KB)

Client-side daemon per OP-TEE. Gestisce richieste dal TEE secure world verso il normal world (file I/O, storage, RPC). Dipende da `libteec.so.1`.

### 6.12 libc.so.6 (1.5 MB)

- **glibc 2.35** (KOA3: versione più vecchia)
- Linker: `ld-linux-armhf.so.3`

---

## 7. AI/ML Stack — Novità Assoluta

Il PW2026 introduce un intero stack AI/ML assente sul KOA3:

### 7.1 EdgeAI ASR (Automatic Speech Recognition)

- **Upstart**: `edgeai-chroot-asr.conf` — servizio in **chroot 64-bit** (`/chroot-edgeai/`)
- **Dipendenze**: `audiomgrd`, `voicetranscriptiond`, `kb` (keyboard)
- **Hardware**: NPU (Neural Processing Unit) con 4 DLAs + CII session
- **Startup**: ~45 secondi (caricamento modello NPU)
- **Gate**: condizionato su `apu_driver_loaded` (APU = AI Processing Unit)
- **Monitoraggio**: pmond con limiti RAM, `eink-ai-service.pid`
- **Logging**: tag `com.amazon.edgeai` via syslog

### 7.2 Minerva (Telemetry/Analytics)

- **3 servizi**: `minerva_service.conf`, `minervad.conf`, `minervaproxy.conf`
- Metriche locali con upload periodico, purge a 14 giorni

### 7.3 TTS (Text-to-Speech)

- **3 servizi**: `eink_ttsd.conf`, `ttsorchestrator.conf`, `xasr.conf`
- Engine: Ivona (Amazon Polly)
- 7 voci in 6 lingue
- Integrazione con `audiomgrd` per output audio

### 7.4 Audio Stack

- **Servizi**: `audiomgrd.conf`, `usb_audio_setup.conf`
- **Hardware**: ALSA (`libasound`), codec audio integrato
- **GStreamer plugins**: `libgstaudiblesrc.so` (Audible audiobooks!), `libgstmixersink.so`, `libgstttssrc.so`
- **Bluetooth A2DP**: `audio.a2dp.default.so`, `libbt-vendor.so`
- **Nota**: Il PW2026 ha audio (speaker/BT) — il KOA3 non aveva audio nativo

---

## 8. Sicurezza e DRM

### 8.1 Boot verificato

- **Android Verified Boot (AVB)**: integrato in u-boot (`libavb`)
- **dm-verity**: rootfs verificata con `root=/dev/dm-%lld`
- **Boot counter**: protezione contro boot loop
- **Secure Boot**: bl2 → TEE → u-boot chain-of-trust

### 8.2 OP-TEE

- 5 Trusted Applications in `/lib/optee_armtz/`
- `tee-supplicant` daemon per comunicazione normal/secure world
- `libteec.so` — GlobalPlatform TEE Client API
- `libtz_efuse.so` — eFuse access via TrustZone
- `fscryptctl` in `/usr/bin/` — filesystem encryption

### 8.3 Protezione contenuti

- **libYJSDK-shared.so** (5.2 MB) — DRM KFX con chiavi in `yjfp::Key` hashtable
- **NO Widevine** — coerente con e-reader senza video streaming
- **NO CDM** di terze parti
- `libcrypto.so.3` / `libssl.so.3` — OpenSSL 3.x
- **fbe_key** in `/usr/local/sbin/` — File-Based Encryption key management

### 8.4 Anti-tamper

- `falcon.ko` kernel module — Amazon device monitoring
- `integrity_listener` daemon — integrity checking
- `chattr.e2fsprogs` / `lsattr.e2fsprogs` — attributi immutabili (come su KOA3 per proteggere directory)
- `fscryptctl` — crittografia filesystem livello file

### 8.5 SSH

- `sshd.conf` upstart job presente — usa **Dropbear** (`/usr/local/sbin/dropbear`)
- Genera chiavi RSA al primo avvio in `/var/local/etc/dropbear/`
- `/usr/local/sbin/` vuota nel rootfs → Dropbear non preinstallato, placeholder per jailbreak/developer mode

---

## 9. USB Networking — Built-in

A differenza del KOA3 dove USB networking era completamente custom:

### 9.1 usbnetd (nativo)

- **`usbnetd.conf`** — daemon USB networking nativo in `/usr/local/sbin/usbnetd`
- **`usbnet-autostart.conf`** — avvio automatico se `/mnt/base-us/ENABLE_USBNET` esiste
- **API LIPC**: `com.lab126.usbnetd` con `cmConnect` / `cmDisconnect`
- **Configurazione**: file `ENABLE_USBNET` sulla partizione utente, con IP opzionale nell'ultima riga

### 9.2 Confronto con KOA3

| Aspetto | KOA3 | PW2026 |
|---------|------|--------|
| USB Networking | Custom (g_ether + ifconfig) | Built-in `usbnetd` daemon |
| Attivazione | `;usbnet` custom script | File `ENABLE_USBNET` su USB storage |
| SSH | No (solo telnetd manuale) | Dropbear (sshd.conf, ma non installato di default) |
| Auto-start | Custom upstart job | Nativo `usbnet-autostart.conf` |

---

## 10. Bluetooth e Audio

### Sottosistema completamente nuovo (assente su KOA3):

| Componente | Dettagli |
|------------|----------|
| BT stack | BSA server (`app_ereader`), `btmanagerd`, `acsbtfd`, `bcm-cmd`, `bdtool` |
| BT firmware | `soc2_1_ram_bt_2_1_hdr.bin` (MediaTek combo chip) |
| BT kernel | `wmt_cdev_bt.ko` |
| A2DP | `audio.a2dp.default.so` — streaming audio BT |
| Audio daemon | `audiomgrd` — mixer, capture ring |
| ALSA | `libasound.so.2`, `alsactl`, `alsamixer`, `aplay`, `arecord` |
| GStreamer | Audible source, TTS source, mixer sink |
| Haptics | Firmware in `/lib/firmware/haptics/` — feedback tattile |

---

## 11. Inventario Upstart Services (130+ .conf)

### Core System
`bootactions`, `cgroups`, `console`, `cron`, `dbus`, `filesystems*` (7 varianti), `lab126`, `lab126_gui*`, `kindle`, `modules`, `network`, `powerd`, `shutdown`, `sysctl`, `syslog`, `system*`, `zram_setup`

### Reader/Content
`framework`, `webreader`, `scanner`, `archive`, `contentpackd`, `kppmainapp`, `kppstore`, `pillow`, `statusbar`, `whisperstore`, `kindledocumentindexerservice`, `kindlesyncservice`, `progressivedownloads`, `localization_assetsd`

### Browser
`chromium.sqsh` montato a loop (non upstart diretto — lanciato da `browser` script wrapper)

### AI/ML
`edgeai-chroot-asr`, `asr`, `asr_setup`, `asr_bt_reboot`, `asr_bt_userstore`, `xasr`, `minerva_service`, `minervad`, `minervaproxy`

### Audio/TTS
`audiomgrd`, `eink_ttsd`, `ttsorchestrator`, `usb_audio_setup`, `playermgr`, `playermgr_limit`

### Bluetooth
`btmanagerd`, `acsbtfd`, `asr_bt_reboot`

### Networking
`wifid`, `wifim`, `wifis`, `wifilocker`, `usbnetd`, `usbnet-autostart`, `network`, `odhcp6c`, `wmt`

### Security
`tee-supplicant`, `integrity_listener`, `chk_enc_errors`, `devcap`, `credentiald`, `fbe_key` (via sbin)

### Device Management
`deviced`, `dpmd`, `dynconfig`, `input_manager`, `gesturetapd`, `peripherald`, `touch`, `stylus`, `display`, `mdpd`, `perfd`

### OTA
`otaupd`, `otav3`, `ota-update`

### Telemetry
`fastmetrics`, `platformmetricsd`, `clickstream_logging`

### Misc
`vnc` (!) — VNC server presente, `mtp` — Media Transfer Protocol, `todo` — task manager interno

---

## 12. Java Runtime

| Campo | Valore |
|-------|--------|
| Path | `/usr/java/` |
| Versione | **OpenJDK 21.0.13** |
| Moduli | java.base, java.desktop, java.sql, jdk.crypto.ec, jdk.jdwp.agent, +12 altri |
| Binari | `java`, `keytool`, `rmiregistry` |

16 moduli Java inclusi (vs full JDK). Notevole: `jdk.jdwp.agent` (debug agent) e `jdk.crypto.ec` (crittografia ellittica).

---

## 13. App Framework (/app/)

### 13.1 Binari principali (`/app/bin/`)

| Binary | Ruolo |
|--------|-------|
| `KPPMainApp` / `KPPMainAppV2` | App principale Kindle |
| `KPPStore` / `KPPStoreModule` | Amazon Store |
| `whisperstore` | Whispersync storage |
| `KindleSyncService` | Sync contenuti |
| `KindleDocumentIndexerService` | Indicizzazione documenti |
| `KindleContentDownloadManager` | Download contenuti |
| `BootActionsApplication` | Azioni post-boot |
| `weblabdaemon` | A/B testing (WebLab) |
| `viewEventMonitor` | Monitoraggio eventi UI |
| `PlugWebView` | Plugin WebView |

### 13.2 Librerie NDK (`/app/lib/`)

**React Native stack**: `libReactNative.so`, `libhermes.so` (Hermes JS engine), `libKPPReactNative.so`

**MyScript** (handwriting): `libMyScriptPrediction.so`, `libMyScript2D.so`, `libMyScriptAnalyzer.so`, `libMyScriptDocument.so`, `libMyScriptEngine.so`, `libMyScriptGesture.so`, `libMyScriptShape.so`, `libMyScriptText.so`, `libMyScriptInk.so`, `libMyScriptMath.so`, `libiink.so`

**Kindle NDK**: `libKindleNDKLogging`, `libKindleNDKNetworking`, `libKindleNDKDeviceInfo`, `libKindleNDKFormat`, `libKindleNDKDatabase`, `libKindleNDKAuthToken`, `libKindleNDKImageProcessing`, `libKindleNDKMetrics`, `libKindleNDKRequests`, `libKindleNDKFileSystem`, `libKindleNDKUnicode`, `libKindleNDKScopeGuard`, `libKindleNDKUUID`, `libKindleNDKConcurrent`, `libKindleNDKString`

**Altre**: `libAccessibilityUtils`, `libBluetoothSetup`, `libWifiSetup`, `libWebSocketClient`, `libTutorialFramework`, `libhawktracer` (profiling)

---

## 14. Confronto PW2026 vs KOA3

| Aspetto | KOA3 (5.18.2.1.1) | PW2026 (5.20.3) |
|---------|-------------------|-----------------|
| **SoC** | NXP i.MX7 Dual (Cortex-A7) | MediaTek MT8512 (Cortex-A53) |
| **Codename** | Zelda | Amaro5 / Bellatrix |
| **Kernel** | 4.1.15-lab126 | 5.15.41-lab126 |
| **glibc** | Vecchia | 2.35 |
| **Java** | Vecchio JDK | OpenJDK 21.0.13 |
| **OpenSSL** | 1.x | **3.x** |
| **Shell** | BusyBox ash only | **bash** + BusyBox |
| **Rootfs** | ext3, 512 MB | ext2, 1.3 GB |
| **Rootfs verify** | No dm-verity | **dm-verity** (AVB) |
| **Boot chain** | u-boot → boot.img | bl2 → TEE → u-boot → boot.img |
| **TEE** | Nessuno | **OP-TEE** (5 TAs) |
| **Browser** | WebKitGTK only (18 MB) | WebKitGTK + **Chromium/CEF** (137 MB libcef.so) |
| **AI/ML** | Nessuno | EdgeAI ASR, NPU, chroot 64-bit |
| **Audio** | Nessuno | ALSA, GStreamer, Bluetooth A2DP |
| **TTS** | Nessuno (o limitato) | Ivona/Polly, 7 voci, 6 lingue |
| **Bluetooth** | Nessuno | Full stack (BSA, A2DP, BLE) |
| **Haptics** | Nessuno | Attuatore aptico con firmware |
| **Handwriting** | Nessuno | MyScript (10 librerie) |
| **Touch** | Singolo driver | 3 driver (Focaltech, Goodix, ILI211x) |
| **USB Net** | Custom (g_ether + script) | Built-in `usbnetd` + `ENABLE_USBNET` |
| **SSH** | Nessuno | Dropbear (sshd.conf, non installato default) |
| **DRM content** | libYJSDK 3.1 MB | libYJSDK 5.2 MB (+70%) |
| **WiFi driver** | In-tree | MediaTek Gen4M (extra/) |
| **React Native** | No | Sì (Hermes engine) |
| **Upstart services** | ~80 | **~130** |
| **Dimensione fw** | 360 MB | **606 MB** |
| **Device IDs** | 6 | 9 |

---

## 15. Superficie di Attacco per Jailbreak

### 15.1 Ostacoli rispetto al KOA3

1. **dm-verity**: rootfs verificata crittograficamente → modifiche al rootfs rilevate al boot. Ostacolo principale.
2. **OP-TEE**: chiavi in TrustZone hardware, non estraibili da software
3. **AVB (Android Verified Boot)**: chain-of-trust dal bl2 al kernel
4. **Boot counter + recovery**: boot falliti → recovery automatico
5. **Secure Boot chain**: 4 stadi firmati (bl2 → tee → u-boot → kernel)
6. **ext2 senza journal**: meno forgiving per modifiche, più facile da verificare hash

### 15.2 Vettori potenziali

1. **WebKit webreader** (ancora presente, 18 MB libwebkitgtk) — potenziale per exploit tipo SpiderCat se vulnerabilità non patchate. Ma webreader NON gira come root (lezione da KOA3).

2. **Chromium/CEF** — superficie d'attacco enorme (137 MB). `chrome-sandbox` è **SUID root**. Vulnerabilità sandbox escape + privilege escalation è il vettore più promettente ma anche più complesso.

3. **`usbnetd` nativo** — il daemon USB networking è già nel firmware. Se attivabile senza root (file `ENABLE_USBNET` su partizione FAT32 scrivibile da PC), potrebbe fornire accesso di rete senza jailbreak. Da verificare se effettivamente funziona.

4. **`sshd.conf` + Dropbear placeholder** — il job upstart cerca `/usr/local/sbin/dropbear` che NON esiste nel rootfs. Se si riesce a scrivere il binario lì (bypass dm-verity), SSH è già configurato.

5. **Java framework** — `killall -s KILL java` nel framework.conf, JDK 21 con debug agent (`jdk.jdwp.agent`). Se il JDWP agent è attivabile remotamente, potenziale RCE.

6. **`DONT_START_FRAMEWORK`** flag — file su `/mnt/us/` che blocca l'avvio del framework Java. Utile per debug ma non fornisce root.

7. **Partizione dati** (data.stgz, 142 MB) — più grande del KOA3 (9 MB). Potrebbe contenere file sulla partizione utente che vengono eseguiti.

8. **VNC server** (`vnc.conf`) — se attivabile, fornisce accesso visuale remoto.

### 15.3 Valutazione

Il PW2026 è **significativamente più hardened** del KOA3:
- dm-verity impedisce modifiche rootfs persistenti
- OP-TEE protegge chiavi e operazioni critiche
- Boot chain firmato a 4 stadi

Il vettore più realistico è probabilmente attraverso la partizione utente (FAT32, scrivibile) + un exploit nel reader o browser. Il `ENABLE_USBNET` nativo potrebbe essere il primo punto di accesso interessante — se funziona, fornisce rete senza bisogno di root.

---

## 16. File Estratti

Tutti in `firmware/PW2026-5.20.3/extracted/`:

| File | Dimensione | Origine |
|------|-----------|---------|
| `webreader` | 426 KB | `/usr/bin/webreader` |
| `WebReaderViewer` | 72 KB | `/usr/bin/WebReaderViewer` |
| `pdfreader` | 48 KB | `/usr/bin/pdfreader` |
| `app_ereader` | 392 KB | `/usr/bin/app_ereader` |
| `minerva_service` | 14 KB | `/usr/bin/minerva_service` |
| `einkttsdaemon` | 132 KB | `/usr/bin/einkttsdaemon` |
| `tee-supplicant` | 34 KB | `/usr/bin/tee-supplicant` |
| `libc.so.6` | 1.5 MB | `/lib/libc.so.6` |
| `libYJSDK-shared.so` | 5.2 MB | `/usr/lib/libYJSDK-shared.so` |
| `libMobi.so` | 1.1 MB | `/usr/lib/libMobi.so` |
| `libFoxitWrapper.so` | 254 KB | `/usr/lib/libFoxitWrapper.so.1.0` |
| `chromium.sqsh` | 104 MB | `/usr/bin/chromium.sqsh` |

---

*Analisi generata il 2026-12-04. Firmware build: 081-juno_2003_amaro_platao5-497790.*
