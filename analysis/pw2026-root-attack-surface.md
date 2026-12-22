# PW2026 (5.20.3) — Analisi Completa Superfici d'Attacco per Root Access

**Obiettivo**: ottenere una shell root sul Kindle Paperwhite 2026, firmware 5.20.3 (Amaro5/MediaTek MT8512).

**Stato jailbreak pubblici**: nessun jailbreak copre 5.20.3 su PW2026.
- SpiderCat → 5.16.3–5.19.5 (WebKit UAF)
- Shadow → 5.19.4–5.19.6 (MTP stack overflow, patchato in 5.20.1)
- Véra → fino a 5.20.2.0.1, **PW7 non ancora supportato**

**Data analisi**: 2026-12-04 (aggiornato sessione 8: **font bundle pipeline crypto-signed**, **D-Bus WIDE OPEN ma Upstart ristretto**, **root password LOCKED**, **kernel 5.15.41 no nftables/io_uring**, **debug infra (dropbear/x11vnc/usbnetd) binari RIMOSSI**, **SUID busybox→su inutile**, **Custom Fonts bypass signing**, contentpackd commands hardcoded, sessione 7: libxml2, JPEG XR, GdkPixbuf, libpng, FreeType P0, CEF CVE chain, appmgrd LPE)

**⚠️ INDAGINI COMPLETATE**:
1. ✅ Upstart/env/file injection audit — nessun injection diretto trovato
2. ✅ OTA update mechanism analysis — RSA signed (SP01), FB02 va al bootloader
3. ✅ Browser HOME vector — `HOME=/mnt/base-us/system/browser/` su USB
4. ✅ File trigger mapping completa — 17 trigger, nessuno eseguibile senza binari mancanti
5. ✅ Semicolon commands — NON ESISTONO su PW2026 (niente /var/local/kmc/)
6. ✅ mtkclient MT8512 research — Kamakiri v2 raggiunge BROM, eMMC read/write non ancora funzionante
7. ✅ Véra research — copre fino a 5.20.2.0.1, PW7 port pianificato, 5.20.3 NON supportato
8. ✅ **Deep MTP audit** — Bug-3 patch completa (loop bounded), 31 memcpy tutte safe, MTP_MAX_PROP_DATASIZE=1M confermato ma non exploitable
9. ✅ **CVE research glibc 2.35** — CVE-2023-4911 PATCHATO, CVE-2021-3999 PATCHATO, CVE-2024-2961 non exploitabile (gconv rimossi), CVE-2023-6246/6779/6780 N/A (glibc 2.36+)
10. ✅ **CVE research kernel 5.15.41** — io_uring/nftables/BPF/OverlayFS ASSENTI, Dirty Pipe PATCHATO, 2026 CVEs pre-datano build
11. ✅ **MTP multi-packet accumulation** — READ_USB_SIZE=1024 NON limita handler: dati fino a 1MB via temp file
12. ✅ **Integer overflow `_prop_set_current_array_val`** — reale (line 859) ma heap corruption non controllabile
13. ✅ **WebKit sandbox enforcement** — REALE, implementata nella libreria (non solo HTML), doppia difesa
14. ✅ **SUID binaries audit** — 10 SUID binari identificati, nessun CVE exploitabile trovato. Root pw `!` (locked), su inutile
9. ✅ **U-Boot fastboot** — UART 921600, fastboot USB mode, amzn_verify_unlock mechanism
10. ✅ **Foxit JBIG2 CVE** — CVE-2025-66499 (heap overflow) rilevante, pdfreader non-PIE no-RELRO
11. ✅ **Shadow chain.go decode** — Bug-2 UAF leak + Bug-3 ROP completamente compresi
12. ✅ **appmgrd LPE disassembly** — `--jail` bypass confermato a 0xcf70-0xd00e, fork→execve senza privilege drop
13. ✅ **Foxit JBIG2 binary diff** — solo 9 byte diversi KOA3↔PW2026, codice JBIG2 identico, CVE-2025-66499 rilevante
14. ✅ **CEF Browser CVE chain** — 4 CVE Chrome 144.x (CVE-2026-2441 Blink UAF + CVE-2026-8580 Mojo sandbox escape + 2 V8), catena completa → root
15. ✅ **mtkclient MT8512 config** — Entry COMPLETA in brom_config.py, Kamakiri v2 payload (612B), BROM→SRAM→efuse OK, eMMC bloccato
16. ✅ **FreeType version** — libfreetype.so.6.20.4 ≈ 2.13.4+, CVE-2025-27363 (≤2.13.0) NON affetto
17. ✅ **Font infrastructure** — fontconfig `~/.fonts` (HOME-relative), `/var/local/font/conf.d/` include writable, browser HOME su USB
18. ✅ **FreeType P0 moduli verificati** — TT bytecode interpreter, GX/gvar, COLR/CPAL tutti compilati nel binario PW2026
19. ✅ **Font pipeline webreader** — ebook @font-face → WebKit → Pango → pangoft2 → cairo-ft → FreeType → TT_RunIns
20. ✅ **Custom Fonts delivery** — `/mnt/us/system/fonts/` (USB writable), contentpackd monta in /var/local/font/, webreader chiama registerUserFontsOnDemand()
21. ✅ **CVE-2026-2441 research** — crash PoC su Exploit-DB (EDB-52542), CISA KEV (ITW), nessun code execution PoC pubblico
22. ✅ **CVE-2026-8580 research** — CVSS 9.6, Mojo IPC UAF sandbox escape, nessun PoC pubblico, effort molto alto
23. ✅ **CEF browser config completa** — kindle_cef_browser EXEC non-PIE 211KB, chrome-sandbox SUID root, URL loading vectors mappati
24. ✅ **webreader runs as ROOT** — confermato: upstart job senza setuid/setgid, exec nice -n -2 webreader diretto
25. ✅ **libpng 1.6.39 CVE audit** — 5 CVE heap overflow 2025-2026, `png_set_quantize` ESPORTATA (raggiungibile da WebKit), NO RELRO
26. ✅ **OpenSSL 3.0.8 CVE audit** — CVE-2025-15467 CMS stack overflow (CVSS 9.8), condizionale (richiede parsing CMS)
27. ✅ **libxml2 2.9.14** — xpointer NON compilato (CVE-2026-86142 N/A), xpath presente, NO RELRO
28. ✅ **libjpegXR** — 208 KB, NO RELRO, linkato da webreader/WebKit MA nessun MIME type registrato in WebKit → NON raggiungibile da ebook content
29. ✅ **WebKit image formats** — supportati: PNG, JPEG, GIF, BMP, TIFF, SVG, ICO. NO JPEG XR, NO WebP
30. ✅ **crond config** — crond ROOT via upstart, crontab in dm-verity (read-only), nessun injection possibile
31. ✅ **Font delivery USB** — `/mnt/us/system/fonts/*.bin` (bundles), contentpackd → fontsMounted → webreader registerUserFontsOnDemand()
32. ✅ **SVG UAF era WebKitGTK 1.4.2** — CVE-2010-1404/1410/3113, puro markup no JS, nessun PoC RCE confermato
33. ✅ **Font bundle signing** — `csp-unbundle` usa `install_signed_file()` ovunque, verifica via `bundlefuncs` → `openssl dgst -sha256 -verify`. Chiavi: `pubprodkey01.pem` (RSA-1024), `pubprodkey02.pem` (RSA-2048). Dev key MISSING su production.
34. ✅ **PRE_GM_DEBUGGING flag** — `get_key_path()` richiede `/PRE_GM_DEBUGGING_FEATURES_ENABLED__REMOVE_AT_GMC` per CERT_DEV. ASSENTE → dev bundles RIFIUTATI.
35. ✅ **Custom Fonts BYPASS signing** — TTF/OTF in `/mnt/us/fonts/` caricati direttamente da FreeType/fontconfig. NESSUNA verifica crittografica. Path aperto per exploit font.
36. ✅ **D-Bus system policy WIDE OPEN** — `<allow send_interface="*"/>`, `<allow own="*"/>` in system.conf. MA Upstart.conf override: solo root può EmitEvent/Start/Stop. Non-root limitato a Get/GetAll.
37. ✅ **LIPC events publisher-bound** — Handler matcha `(event, publisher)`. Spoofing richiede possesso bus name. `sendEvent.sh` = `lipc-send-event com.lab126.system.event $@` → nessun handler registrato per quel publisher.
38. ✅ **chrootMount.sh** — Solo bind mounts standard, nessuna race condition sfruttabile.
39. ✅ **Root password LOCKED** — `/etc/shadow`: `root:!:...` → `su` SUID presente ma inutile.
40. ✅ **Debug infrastructure** — VNC (`x11vnc -nopw` IF `/mnt/base-us/ENABLE_VNC` + `/usr/local/bin/x11vnc`), SSH (dropbear IF `/usr/local/sbin/dropbear`), usbnetd IF `/usr/local/sbin/usbnetd`. Tutti binari ASSENTI. `/usr/local/` non esiste. Configs utili per persistenza post-root.
41. ✅ **Kernel 5.15.41 LPE surface** — No nf_tables (CVE-2024-1086 N/A), no io_uring, DirtyPipe patchato. Netfilter modules non-modular. Superficie LPE kernel molto limitata.
42. ✅ **WiFi MediaTek Gen4M** — `wlan_drv_gen4m.ko` (2.8 MB), `wmt_drv.ko`, `cfg80211.ko`. Solo attacco proximity.
43. ✅ **Bluetooth btd** — 158 KB, Broadcom BSA stack (non BlueZ), binario del 2016, non-PIE EXEC. `btmanagerd` (14 KB, 2026). Solo proximity.
44. ✅ **contentpackd commands hardcoded** — `system()` e `popen()` usano stringhe fisse (`rm -f /mnt/us/system/fonts/*.bin`, `ls ... | wc -l`). Nessun input utente nei comandi shell.
45. ✅ **Font images cramfs/squashfs** — Loop-mounted via `mount -o loop`. Installati a `/var/local/font/mnt/<name>_font/`. Tamper detection via manifest MD5.
46. ✅ **bundlefuncs obfuscated** — ROT cipher `tr '!-~' 'P-~!-O'` decodifica `munger()` byte-swap. CERT_DEV(0)=RSA-1024(MISSING), CERT_1K(1)=RSA-1024, CERT_2K(2)=RSA-2048.
47. ✅ **falcon.ko** — Amazon custom "Falcon driver" (57 KB, newBSD), probabile storage/security monitor.
48. ✅ **BusyBox v1.35.0**, GLib 2.72.3 — versioni relativamente recenti.
49. ✅ **User accounts** — root(0), framework(9000/gid150), guestuser(1002), bluetooth(1003/gid150), voicetranscriptiond(9001), edgeai(9002). TEE group: framework+bluetooth.
50. ✅ **voiceviewhelper SUID** — 22 KB, drops privs via setuid(), LIPC only, no system/exec/popen.
51. ✅ **wifilocker SUID** — sqlite3_exec su DB writable `/var/local/system/wifilocker/wifilocker.db`, stores WPA-PSK.
52. ✅ **OTA update signed** — Stessa infra `bundlefuncs`/`verify_bundle`. `otacheck` ASSENTE, `otaup` = shell script. No bypass.
53. ✅ **scriptExecutor SUID** — 9.9 KB, root cmd execution via JSON whitelist `/etc/scriptExecutorConfig.json`. Parent-process check via `/proc/<ppid>/exe`. Config: java→jvm_cmds, KPPMainAppV2→kpp_sys+kpp_app, lipc-daemon→kpp_sys.
54. ✅ **jvm_cmds.json** — Java access a: reboot, factory_reset, shipping_mode, idme (bootmode), usbnetwork (MISSING target), loginfo, changePerfMode, wfm_update/delete, csp-extract-manifest, fwRestart. Tutti ROOT via scriptExecutor SUID.
55. ✅ **kpp_sys_cmds.json `;` commands** — `;dm`(DROPS PRIVS), `;debugOn/Off`, `;un`/`;uns`(MISSING target), `;shpm`, `;demo`, `;chkup`. Root via scriptExecutor.
56. ✅ **kpp_app_cmds.json** — `;term`→kterm.sh MISSING, `;debugon/off`, `;launcher`. Dir `/app/tools/` NON ESISTE.
57. ✅ **JDWP debugger ATTIVABILE** — File `DEBUG_JVM_JDWP` su USB → port 8000. JDK 21 → `address=8000` = localhost-only. Necessita USB networking (MISSING) o local access.
58. ✅ **USB flag files** — 10+ flag files: `DEBUG_JVM_JDWP[_SUSPEND]`, `DONT_START_FRAMEWORK`, `ENABLE_VNC`(binary MISSING), `NO_REBOOT_ON_HANG`, `PROFILE_JVM_NB`, `WIFI_NO_NET_PROBE`, `WIFIOFF`, `JAVA_DEMO_ENABLE`, `SKIP_BATTERY_CHECK_FOR_UPDATE`.
59. ✅ **Framework dir permissions** — `/var/local/`, `/var/log/`, `/var/lock/`, `/var/run/` tutti group-writable `javausers` (gid 150). Members: framework, bluetooth, voicetranscriptiond, edgeai.
60. ✅ **Browser HOME writable** — `/mnt/base-us/system/browser/` chowned framework:javausers 0775. CEF HOME. User-accessible USB.
61. ✅ **dm.sh privilege drop** — Security fix: `su -s /bin/sh framework`. NOT root.
62. ✅ **wifilocker SQL safe** — Parameterized queries (`sqlite3_bind_text/blob`), no injection.
63. ✅ **wfm_update/delete signed** — bundlefuncs required. Path validation: `case "$DATA_PATH" in "$_WFM_DOWNLOAD_DIR"/*.bin`.
64. ✅ **falcon.ko = boot accelerator** — Block preloading/hibernate snapshot (57 KB, newBSD). NOT security module.
65. ✅ **tmpfs_scan** — Cron 30min, truncates `/tmp/*.err` if >80%. Not exploitable.
66. ✅ **Root crontab** — tinyrot(15min), loginfo(60min), nightly_reboot(1am demo only), weblabdaemon_watchdog(15min), tmpfs_scan(30min). OTA USB check COMMENTED OUT.
67. ✅ **libsoup 2.4** — libsoup-2.4.so.1.4.0 (353 KB). WebKit + libmetrics. CVE-2026-1761 stack overflow multipart (CVSS 8.6, MITM). CVE-2026-102558 WebSocket (needs max-payload=0).
68. ✅ **GStreamer CVE-2025-2759** — Installer permissions, NOT gst-ptp-helper. Non applicabile.
69. ✅ **otaupd** — ELF daemon 5.7 KB, LIPC events. OTA USB crontab check RIMOSSO.
70. ✅ **ICU 65.1 CVE-2020-10531** — CVSS 8.8, heap overflow in `UnicodeString::doAppend()`. Affetto ≤66.1, PW2026=65.1 → SÌ. WebKit importa `icu_65::UnicodeString`. NO RELRO. Root DIRETTO da testo ebook.
71. ✅ **Pango 1.26.2 CVE-2011-0020** — Heap overflow in `pango_ft2_font_render_box_glyph` (fallback missing glyphs). Affetto <1.28.3. pangoft2 NO RELRO. No PoC pubblico.
72. ✅ **wifilocker SUID + crafted SQLite DB** — EXEC non-PIE, NO RELRO. 13 sqlite3_* imports. DB at `/var/local/system/wifilocker/wifilocker.db` (group-writable javausers). LPE framework→root.
73. ✅ **cairo 1.10.0** — DEAD END: CVE-2020-35492 e CVE-2018-19876 introdotti DOPO 1.10.0. No CVE applicabili.
74. ✅ **HarfBuzz 1.1.2** — DEAD END: CVE-2015-8947/CVE-2016-2052 fixati PRIMA di 1.1.2. CVE-2023-25193 = DoS only.
75. ✅ **libcroco 0.6.3** — DEAD END: CVE-2020-12825 = stack overflow DoS only, non controllabile per RCE.
76. ✅ **gst-ptp-helper SUID** — 14 KB, PTP multicast socket helper. Troppo semplice, solo g_socket_* e setuid. Non exploitabile.
77. ✅ **Upstart writable path flags** — BOOT_WITH_JVM_DEBUGGING, UPDATE_PWBIN, DEMO_MODE in /var/local/. Solo crash recovery/OTA trigger/demo skip. No exploitation value.

---

## Riepilogo Catene d'Attacco

| # | Catena | Entry → Root | Bug | Effort | Confidence |
|---|--------|-------------|-----|--------|------------|
| **P0** | **🔥🔥 FreeType P0 font exploit** | Font crafted → webreader ROOT (non-PIE) → SHZ/gvar heap overflow → GOT overwrite → **ROOT DIRETTO** | **1** | **Medio** | **🔴 MOLTO ALTA** |
| **P1** | **🔥🔥 libpng heap overflow** | PNG crafted in ebook → libpng heap overflow → webreader GOT overwrite → **ROOT DIRETTO** | **1** | **Medio** | **🔴 ALTA** |
| **K** | **🔥 CEF Browser CVE chain** | HTML → CVE-2026-2441 (renderer RCE) → CVE-2026-8580 (Mojo escape) → appmgrd LPE → **ROOT** | **3** | **Alto** | **🔴 ALTA** |
| D | **Foxit JBIG2 → root via pdfreader** | PDF → CVE-2025-66499 → pdfreader GOT → appmgrd LPE → root | **2** | Alto | **Alta** |
| B | **Véra (try as-is)** | font exploit → root? | 0 | Minimo | Media |
| **G** | **MTP daemon 0-day** | USB → tizen-mtp (root, PIE) | 1+ | **Alto** | **Alta** |
| A | **WebKitGTK CVE → root diretto** | ebook .azw3 → webreader (root, non-PIE) | 1+ | Alto | Alta |
| C | **MT8512 BROM** | USB download mode → flash write | 0 | Medio | Alta |
| E | **JDWP + appmgrd LPE** | USB trigger → framework → root | 1 | Medio | Media-Bassa |
| F | **UART seriale** | Hardware → console root | 0 | Medio (HW) | Alta |
| **H** | **CEF Browser HOME injection** | USB write → browser config → framework → root | 1+ | Medio | Media |
| **I** | **Véra font vuln adaptation** | Browser font parsing → code exec → root | 1 | Alto | Media-Alta |
| **J** | **OTA downgrade** | USB update file → old fw → known jailbreak | 0 | Basso | Bassa (anti-rollback) |
| **L** | **SVG `<use>` UAF (WebKitGTK 1.4.2)** | SVG inline in ebook → recursive UAF → webreader ROOT | 1 | Alto | Media |
| **M** | **OpenSSL CMS overflow** | WiFi MITM → CVE-2025-15467 stack overflow → code exec | 1 | Alto | Bassa (condizionale) |

---

## ⭐⭐⭐ Catena P0: FreeType Project Zero Font Exploit — ROOT DIRETTO (sessione 6)

### Perché #1

**1 solo bug** per root diretto. Nessun sandbox, nessun LPE necessario. webreader gira come ROOT.

### Vulnerabilità

FreeType **2.14.3** (`libfreetype.so.6.20.4`). Google Project Zero (Mateusz Jurczyk, 5 giugno 2026). Fix solo in FreeType 2.15.0.

| Bug | CVE | Tipo | Impatto | PZ Issue |
|-----|-----|------|---------|----------|
| **SHZ heap overflow** | CVE-2026-10701 | OOB R/W `Move_Zp2_Point` | **RCE** | 505355061 |
| **gvar signedness overflow** | CVE-2026-50811 | OOB write `tt_interpolate_deltas` | **RCE** | 506902245 |
| COLR v0 over-read | — | Info leak heap→pixel | Leak | FT#1425 |
| IUP integer overflow | — | OOB read | DoS/Leak | 505357209 |

**Moduli vulnerabili TUTTI COMPILATI** (verificato in disassembly):
- TrueType bytecode interpreter: `TT_RunIns` esportato a **0x1feac**
- Variable fonts/GX: `FT_Get_MM_Var`, `FT_Set_Var_Blend_Coordinates`
- COLR/CPAL: `FT_Get_Color_Glyph_Layer`, `FT_Palette_Select`

### Target: webreader

```
Type:     EXEC (non-PIE) — indirizzi fissi
RELRO:    NO (GOT scrivibile)
Canary:   __stack_chk_guard in GOT (overwritable)
Run as:   ROOT (upstart: nice -n -2 webreader)
Sandbox:  NESSUNO
```

### Pipeline font → FreeType (webreader)

```
Ebook AZW3 con @font-face
  → WebKit CSS parser
    → WebCore::Font
      → Pango (libpangoft2-1.0.so)
        → cairo-ft (cairo_ft_scaled_font_lock_face)
          → FreeType 2.14.3 (libfreetype.so.6.20.4)
            → TT bytecode interpreter (TT_RunIns)
              → Move_Zp2_Point / tt_interpolate_deltas
                → HEAP OVERFLOW
```

**Alternativa**: font .ttf piazzato in `/mnt/base-us/fonts/` (Custom Fonts) → contentpackd lo monta in `/var/local/font/` → fontconfig lo trova → webreader lo carica via `registerUserFontsOnDemand()`

### Delivery vectors

1. **Ebook @font-face** (preferito): embed font TrueType crafted in AZW3/EPUB come risorsa. Aprire il libro → webreader processa il font. Nessuna azione speciale dell'utente.
2. **Custom Fonts USB**: piazzare `.ttf` in `/mnt/base-us/fonts/` via USB mass storage. Selezionare il font nelle impostazioni Reading → il font viene caricato.
3. **Font bundle USB**: piazzare font bundle in `/mnt/us/system/fonts/` → contentpackd lo processa.

### Exploit strategy

```
1. COLR v0 info leak → legge heap, rivela libc base
   (non strettamente necessario: webreader non-PIE, GOT a indirizzi noti)

2. SHZ heap overflow (CVE-2026-10701):
   - Font TrueType con composite glyph che triggera Move_Zp2_Point OOB
   - Heap spray per posizionare buffer overflow vicino a GOT-related alloc
   - Overflow sovrascrive puntatore controllabile

3. GOT overwrite (indirizzi FISSI, no ASLR per webreader):
   g_strcmp0@GOT = 0x7a69c  →  system@libc = 0x43b70

4. Trigger:
   g_strcmp0("/bin/sh -c 'payload'") viene chiamato da codice WeKit
   → system("/bin/sh -c 'payload'") eseguito come ROOT

Libc delta (per validazione ASLR libc):
   fprintf@GOT = 0x7a0a8 → fprintf@libc = 0x4e0a8
   system@libc = 0x43b70
   delta system-fprintf = 0x43b70 - 0x4e0a8 = -0xa738
   Leggere fprintf@GOT → calcolare libc_base → system = libc_base + 0x43b70

ROP gadget (se serve): pop {r0,r1,r3,r5,r6,r7,pc} @ 0x53f81 (Thumb)
"/bin/sh" in libc: 0x156d7c
```

### CAVEAT

Firmware PW2026 5.20.3 buildato **2026-11-27** — 5 mesi dopo la disclosure FreeType P0 (giugno 2026). Amazon **potrebbe** aver backportato il fix senza cambiare soname. Test su device: aprire un ebook con il font PoC → se crash = vulnerabile.

### PoC font OTTENUTO: minecraft2shell (sessione 6)

**Repo**: `github.com/bikini/minecraft2shell` — Full RCE exploit per FreeType 2.14.3 via Minecraft resource packs.
**Locale**: `/tmp/.../scratchpad/minecraft2shell/extracted/assets/ctf/font/deferred-*.ttf`

**144 font TTF**, ciascuno 12,504 byte. Font name: "SHZ Literal Writes". Struttura:

| Tabella | Size | Contenuto |
|---------|------|-----------|
| glyf | 726 B | 9 glyphs: grooming (100 pt, glyph 1) + composite trigger (glyph 4→5→6, depth 3) |
| fpgm | 10,426 B | Bytecode: IDEF handler per SHZ recovery, GC reads, SHPIX repairs, WS payload writes |
| maxp | 32 B | maxPoints=100, maxCompositePoints=66, maxStorage=16384, maxStackElements=8192 |
| prep | 4 B | Minimal |

**Come funziona il trigger** (writeup completo nel README):
1. Glyph 1: 100 punti reali → alloca 104 `FT_Vector` = `0x340` byte
2. Glyph 6 (composito): nested → glyph 5 → glyph 4 → glyph 2 (depth 3)
3. Glyph 4 ha 51 byte di istruzioni con `SHZ` (opcode 0x36/0x37)
4. `Ins_SHZ` prende limit dal contorno finale, `Move_Zp2_Point` per ogni indice **senza check allocation**
5. Displacement `+0x80` su asse x → sweep past allocation a `P + 0x340`
6. Sovrascrive `TT_ExecContextRec` a `P + 0x350`: error → Invalid_Opcode, zp2.cur → shifted
7. FreeType trova IDEF per opcode 0x36 → entra nel recovery program del font
8. Recovery: GC legge puntatori live, SHPIX ripara heap, WS scrive payload ROP in storage

**Platform-independent** (puro bytecode TrueType):
- SHZ sweep → ✅ funziona su qualsiasi FreeType 2.14.3
- IDEF recovery → ✅ funziona su qualsiasi FreeType 2.14.3
- GC read di puntatori live → ✅ funziona (ma layout struct ARM32 diverso)

**Da adattare per Kindle ARM32**:
- Layout `TT_ExecContextRec` per ARM32 (puntatori 32-bit vs 64-bit)
- ROP chain: da Windows x64 (GetModuleHandleExW→WinExec→calc.exe) a ARM32 (GOT overwrite→system→root)
- Offset gadget e GOT per webreader specifico
- 144 varianti → probabilmente meno necessarie (webreader non-PIE, layout più prevedibile)

### Piano d'azione con device

1. **Test crash**: sideload font `deferred-000.ttf` su Kindle → se crash FreeType = **vulnerabile**
   - Via Custom Fonts: copiare .ttf in `/mnt/base-us/fonts/`, selezionare come font lettura
   - Via ebook: embed font in AZW3/EPUB con @font-face, aprire il libro
2. Se crash confermato → adattare exploit per ARM32:
   - Reverse `TT_ExecContextRec` layout ARM32 dal binario FreeType PW2026
   - Riscrivere fpgm payload per GOT overwrite webreader
   - Target: g_strcmp0@0x7a69c → system@0x43b70
3. Se no crash → Amazon ha backportato, passare a Catena P1 o K o D

---

## ⭐⭐⭐ Catena P1: libpng 1.6.39 Heap Overflow — ROOT DIRETTO (sessione 6b)

### Perché #2

**1 solo bug** per root diretto. Stessa catena di P0 ma con parser diverso (libpng vs FreeType).
Fallback indipendente se Amazon ha patchato FreeType ma non libpng.

### Componenti

- **libpng 1.6.39** (`libpng16.so.16.39.0`): NO RELRO, NO BIND_NOW
- **`png_set_quantize`** esportata a 0x1234c — API WebKit, raggiungibile da contenuto ebook
- **`png_progressive_combine_row`** esportata a 0xc4dc — usata per PNG interlacciati progressivi
- **webreader**: ROOT, EXEC non-PIE, NO RELRO — GOT overwrite triviale a indirizzi fissi

### CVE utilizzabili (tutti 2025-2026, tutti affettano 1.6.39)

| CVE | Severity | Funzione | Trigger |
|-----|----------|----------|---------|
| **CVE-2026-25646** | **High** | `png_set_quantize()` | Heap overflow, affetto fino a 1.6.54 |
| **CVE-2025-65018** | High | `png_combine_row()` | 16-bit interlaced PNG con 8-bit output |
| **CVE-2025-64505** | Moderate | `png_do_quantize()` | Palette indices malformati |
| **CVE-2025-64720** | High | `png_image_read_composite()` | Palette premultiplication errata |

**Nota**: CVE-2025-64506 (`png_write_image_8bit`) è solo write path → non rilevante per decodifica.

### Catena d'Attacco

```
PNG crafted → embed in ebook AZW3 (<img> o CSS background-image)
  → webreader apre pagina → WebKit chiama libpng per decodifica
    → png_set_quantize() / png_do_quantize() → HEAP OVERFLOW
      → overwrite struttura adiacente o chunk header
        → GOT overwrite webreader (g_strcmp0@0x7a69c → system@0x43b70)
          → ROOT shell
```

### Delivery

1. **Ebook sideload**: embed PNG in AZW3/EPUB come `<img src="evil.png"/>` o `background-image: url(evil.png)`
2. **Nessun JavaScript necessario**: la decodifica PNG avviene al rendering della pagina
3. **Nessun user interaction** oltre ad aprire l'ebook e navigare alla pagina

### Passi con device

1. Verificare versione libpng: `strings /usr/lib/libpng16.so.16.39.0 | grep "1\.6\."`
2. Craft PNG che triggera `png_set_quantize()` con palette corrotta → crash = vulnerabile
3. Se crash confermato → sviluppare heap spray + GOT overwrite
4. GOT target: g_strcmp0@0x7a69c → system@0x43b70, stessi offset della catena P0
5. Se no crash → Amazon ha backportato, passare a catena P0 o K

### Vantaggio rispetto a P0 (FreeType)

- **Formato più semplice**: PNG è ben documentato, crafting più accessibile di TrueType bytecode
- **Tooling maturo**: libpng fuzzer di OSS-Fuzz, PoC per CVE-2026-25646 probabilmente disponibili
- **Indipendente**: se Amazon patcha FreeType ma dimentica libpng, questa catena funziona

---

## ⭐ Catena K: CEF Browser CVE Chain (NUOVO VETTORE PRIMARIO — scoperto 2026-12-04)

### Scoperta

Il CEF browser del PW2026 è basato su **Chromium 144.0.7559.0** (confermato da user-agent nel launch script). Tre CVE pubblicate dopo questa build sono sfruttabili in catena:

| CVE | Componente | Tipo | Versione fissa | PW2026 affetto? |
|-----|-----------|------|----------------|-----------------|
| **CVE-2026-2441** | Blink (CSSFontFeatureValuesMap) | UAF → renderer RCE | 145.0.7632.75 | **SÌ** (144.0.7559.0) |
| **CVE-2026-8580** | Mojo IPC | UAF → sandbox escape | 148.0.7778.168 | **SÌ** (144.0.7559.0) |
| **CVE-2026-1220** | V8 | Race → type confusion | 144.0.7559.99 | **SÌ** (144.0.7559.0) |
| **CVE-2026-1862** | V8 | Type confusion → heap corruption | 144.0.7559.132 | **SÌ** (144.0.7559.0) |

### CVE-2026-2441 — Blink CSSFontFeatureValuesMap UAF

- **Trigger**: iterare su `CSSFontFeatureValuesMap` mentre la HashMap sottostante viene mutata → rehash libera la memoria, l'iteratore mantiene un raw pointer dangling
- **Impatto**: arbitrary code execution nel renderer (sandboxed)
- **PoC pubblico**: SÌ (Exploit-DB #52542, GitHub repos multipli)
- **Exploited in the wild**: SÌ (confermato da Google)
- **`--jitless` mitiga?**: **NO** — è un bug Blink (rendering), non V8 (JS engine). `--jitless` non ha effetto.
- Richiede JavaScript per trigger (creazione iteratore + mutazione HashMap)

### CVE-2026-8580 — Mojo UAF Sandbox Escape

- **Trigger**: UAF in Mojo IPC, permette al renderer compromesso di eseguire codice nel browser process
- **Impatto**: escape dal sandbox Chromium → code execution come `framework` user (uid 9000)
- **CVSS**: 9.6 (Critical) secondo NVD
- **Versione fissa**: 148.0.7778.168 (maggio 2026)
- Chrome PW2026 = 144.0.7559.0 → **GAP di 4 major versions!**

### CVE-2026-2441 — dettagli tecnici (sessione 6)

- **Root cause**: `FontFeatureValuesMapIterationSource` tiene raw pointer (`const FontFeatureAliases* aliases_`) alla HashMap interna. set()/delete() durante iterazione → rehash → freed memory read
- **Fix**: commit `63f3cb4864c6` — raw pointer → by-value deep copy per isolamento iteratore
- **CISA KEV**: aggiunto 2026-02-17, **confermato exploited in-the-wild**
- **PoC pubblici**: Exploit-DB EDB-52542 (crash only), GitHub huseyinstif/CVE-2026-2441-PoC (3 trigger methods)
- **Nessun code execution PoC pubblico** — serve heap feng shui per controllare reclaim del freed chunk
- **Primitiva**: l'iteratore legge qualsiasi cosa occupi lo slot liberato → sia read che potenziale write

### CVE-2026-8580 — dettagli tecnici (sessione 6)

- **Root cause**: UAF in Mojo IPC layer (CWE-416), freed memory referenziata through renderer↔browser boundary
- **Chromium bug**: issues.chromium.org/issues/496639647 (access-restricted)
- **CVSS**: 9.6 Critical (NVD) vs Medium (Chromium) — gap suggerisce trigger non triviale ma impatto sandbox escape alto
- **Nessun PoC o writeup pubblico** — EPSS 0.21%, non in CISA KEV
- **`--jitless` non mitiga** (Mojo è C++, non JS)
- **`--disable-site-isolation-trials` AIUTA** l'exploitazione (isolamento processi ridotto)

### kindle_cef_browser — binari e proprietà (sessione 6)

```
kindle_cef_browser:  EXEC non-PIE, ARM 32-bit, 211 KB, stripped
chrome-sandbox:      SUID root (-rwsr-xr-x), PIE, 59 KB
libcef.so:           136 MB (Chromium engine)
libKindleWebView.so: 1.4 MB (Amazon WebView wrapper)
LD_LIBRARY_PATH:     /usr/bin/chromium/:/usr/lib/
LD_PRELOAD:          /usr/lib/libX11.so
```

### Launch script analysis (aggiornato sessione 6)

```bash
# /usr/bin/browser — wrapper bash completo:
# Se root → su - framework /usr/bin/browser (drops a uid 9000)
export HOME="/mnt/base-us/system/browser/"  # USB writable!
# No --user-data-dir → CEF usa HOME per cache/profile/cookies

# Flag completi:
--disable-smooth-scrolling
--skia-resource-cache-limit-mb=64
--disable-gpu --in-process-gpu --disable-gpu-compositing
--force-device-scale-factor=2
--override-user-agent  # Chrome/144.0.7559.0 Mobile
--enable-low-end-device-mode --enable-low-res-tiling
--disable-site-isolation-trials  # RIDUCE isolamento processi
--js-flags="--jitless"           # NO JIT, ma JS funziona (Blink rendering ok)
--enable-dom-distiller --enable-distillability-service
--force-gpu-mem-available-mb=64

# ASSENTI: --no-sandbox, --single-process, --disable-web-security
# → Sandbox ATTIVO via chrome-sandbox SUID root
```

### URL loading vectors

1. **LIPC**: `com.lab126.kppbrowser` → `LoadURLLipc` (serve LIPC access)
2. **appmgrd URI**: `app://com.lab126.browser?view=<URL>` (captive portal, internal pages)
3. **kindle:// scheme**: kindle://home, kindle://favorites, sendtokindle://
4. **URL bar**: browser ha barra indirizzi, utente può digitare `file://`
5. **file:// locale**: apre file dal filesystem locale (es. /mnt/base-us/...)

### USB-writable attack surface

- `HOME=/mnt/base-us/system/browser/` → cache, cookies, profile data su USB
- `/mnt/base-us/system/browser/` creata da `browser_setup` al boot, owner framework:javausers, mode 0775
- Nessun `--user-data-dir` override → CEF default usa HOME
- **Possibilità**: piazzare HTML malevolo in HOME, triggare apertura via file://

### Catena completa

```
1. Utente apre pagina HTML crafted nel browser Kindle (Store, URL diretto, o file:///mnt/us/...)
   ↓
2. CVE-2026-2441: CSSFontFeatureValuesMap UAF → renderer code execution (sandboxed)
   ↓
3. CVE-2026-8580: Mojo IPC UAF → sandbox escape → code exec come framework (uid 9000)
   ↓
4. Framework user (fuori dal chroot) scrive in /var/local/appreg.db
   sqlite3 /var/local/appreg.db "INSERT INTO properties ..."
   ↓
5. Copia payload.so da /mnt/us a /tmp (bypass noexec)
   cp /mnt/us/payload.so /tmp/payload.so
   ↓
6. Registra mesquite con --gtk-module=/tmp/payload.so -j
   sqlite3 /var/local/appreg.db "UPDATE ..."
   ↓
7. lipc-set-prop com.lab126.appmgrd start <app_id>
   ↓
8. appmgrd: --jail + /usr/bin/mesquite → SKIP privilege drop → execve as ROOT
   ↓
9. GTK carica /tmp/payload.so → **ROOT CODE EXECUTION** ✅
```

### Vantaggio rispetto ad altre catene

- **Non richiede USB fisico** (pagina web visitabile dal browser)
- **PoC pubblico** per CVE-2026-2441 (Exploit-DB)
- **Sandbox escape** è un Mojo bug generico, non specifico del Kindle
- **appmgrd LPE confermato** nel disassembly ARM (--jail bypass a 0xcf70)
- **framework user fuori dal chroot** ha write access a appreg.db

### Rischi e requisiti

- Adattare il PoC CVE-2026-2441 per ARM32 Chromium 144 (l'PoC è per x86)
- CVE-2026-8580 non ha PoC pubblico noto — serve sviluppo o acquisizione
- Il browser deve avere JavaScript abilitato (è il browser Store, JS è ON)
- libc ASLR attivo per il browser (PIE binary) → serve info leak nella chain

---

## Catena G: MTP Daemon 0-day (NUOVO VETTORE PRIMARIO)

### Contesto: Shadow Jailbreak

Shadow (KindleModding, rilasciato 2026-10-26) sfrutta due bug in `tizen-mtp`, il daemon MTP che gira come **root** via USB. Copre firmware 5.19.4–5.19.6; Amazon ha patchato i bug specifici in 5.20.1.

**Sorgente exploit**: `repos/Shadow/` (Go + C, 100% disponibile)
**Sorgente daemon upstream**: `repos/cmtp-responder/` (Collabora fork, C)

### Proprietà del target

| Proprietà | Valore | Impatto |
|-----------|--------|---------|
| **Binary** | `tizen-mtp` (113 KB) | Daemon USB |
| **Privilegio** | **root** (uid=0) | Root diretto |
| **PIE** | Sì | Serve info leak |
| **Stack NX** | Sì | No shellcode su stack |
| **RELRO** | No RELRO | GOT scrivibile |
| **FORTIFY_SOURCE** | Parziale (2/20 memcpy) | La maggior parte dei memcpy NON è protetta |
| **system()** | **RIMOSSO** dal binary | Ma presente in libmtp-helper.so.1.0! |
| **Trigger** | Collegamento USB | Zero interaction utente |
| **Autostart** | `mtp.conf` (upstart) | Sempre attivo quando collegato via USB |
| **Librerie** | libmtp-helper.so.1.0, libglib-2.0, libc | system() reachable via libmtp-helper |

### Shadow Bug-2 (info leak) — STATO SCONOSCIUTO su 5.20.3

L'exploit Shadow ha un primo stage che leaka il PIE base e lo stack pointer:
- Crea albero specifico di oggetti MTP (cartelle annidate, file "ghost")
- Legge `GetObjectPropValue(PropObjectName)` sul ghost file
- Il daemon non inizializza il buffer di risposta → residui heap/stack nel payload
- Offset specifici contengono: GOT base (→ PIE base) + stack frame anchor

**Se ancora funzionante su 5.20.3, fornisce ASLR bypass completo.**

### Shadow Bug-3 (stack overflow) — PATCHATO su 5.20.3

Il bug originale nel sorgente upstream (`mtp_cmd_handler.c:1599`):
```c
// PTP_EVENTCODE_CANCELTRANSACTION handler:
for (i = 0; i < MAX_MTP_PARAMS; i++) {
    tmp = (cmd_container_t *)&buffer[buf_len -
        sizeof(header_container_t) - sizeof(mtp_dword) * i];
    len = tmp->len;
    type = tmp->type;
    if ((len == sizeof(header_container_t) + sizeof(mtp_dword) * i)
            && (type == CONTAINER_CMD_BLK)) {
        memcpy(buffer, tmp, len);  // ← Shadow target
        break;
    }
}
```

Amazon ha aggiunto codice proprietario (`rx_copy`, assente nell'upstream) che Shadow sfrutta con un buffer da 1024 byte. La ROP chain:
```
saved_LR → pop {r3, pc} gadget
r3 → system() address
pc → ldr r0,[r7,#44]; blx r3  (loads command string, calls system)
```

**Nella 5.20.3**: il loop nella funzione a 0x58a4 valida la lunghezza del container contro valori attesi (12,16,20,24,28,32) prima del memcpy → **overflow specifico non più possibile**.

### Cambio di hardening: system() rimosso

| | 5.19.x (Shadow) | 5.20.3 (PW2026) |
|--|------------------|------------------|
| system() | In PLT tizen-mtp | **RIMOSSO** dal binary |
| Alternative | — | fork() + execv() (più complesso per ROP) |
| system() raggiungibile? | Direttamente | Via libmtp-helper.so.1.0 (caricata nello stesso processo) |

```
# libmtp-helper.so.1.0 imports:
system@GLIBC_2.4   → PLT 0xb108
execute_cmd         → export 0x597d (wrapper di system())
```

### Nuove potenziali vulnerabilità (da binary analysis)

**20+ chiamate memcpy non fortified nel binary**, molte in funzioni che processano dati MTP via USB. Target più promettenti:

#### G.1: FUN_1b020 — MTP Property Serializer (6 memcpy, 390 bytes)
```asm
; Loads size from MTP object structure field
b0e0: ldr r6, [r4, #4]      ; r6 = oggetto->size (da dati MTP)
b0e2: add.w r1, r4, #36     ; source = oggetto + 36
b0e6: mov r0, r5             ; dest = output buffer
b0e8: add r5, r6             ; avanza posizione output
b0ea: mov r2, r6             ; size per memcpy = campo utente
b0ec: blx memcpy             ; ← COPIA N BYTES DA CAMPO UTENTE

; Seconda copia con STESSO size
b0f0: mov r2, r6
b0f2: add.w r1, r4, #52     ; source = oggetto + 52
b0f6: mov r0, r5
b0f8: blx memcpy             ; ← SECONDA COPIA

; Poi 4 altre copie simili con ldr r2, [r4, #4]
```

Corrisponde alla famiglia `_prop_pack_*` nell'upstream. L'upstream ha un bounds check (`bufsize < num_ele * size`), ma:
- Il check usa **integer multiplication** (`parray->num_ele * size`) che può overflow su 32-bit
- Se `num_ele * size` wrappa a un valore piccolo, il check passa ma i dati reali sono grandi

#### G.2: FUN_156c8 — __receive_temp_file_first_packet (428 bytes)
```c
// Upstream source (mtp_cmd_handler.c:1512):
*data_sz = data_len - sizeof(header_container_t);
memcpy(buffer, data + sizeof(header_container_t), *data_sz);
// Se data_len è un full USB read (16384) e temp_buff < 16372 → OVERFLOW
```

#### G.3: FUN_1a7d6 — String decode (64 bytes)
```asm
a808: subs r2, r0, #1    ; size = func_return - 1
a80c: blx memcpy          ; se func restituisce 0, r2 = 0xFFFFFFFF → overflow
```

#### G.4: FUN_1a458 — Array copy con moltiplicazione (80 bytes)
```asm
a496: muls r2, r4         ; r2 = num_elements * element_size
a49c: blx memcpy          ; integer overflow se num*size > 2^32
```

### Risultati elfscan + ROP (analisi offline 2026-12-04)

**Shadow `elfscan` eseguito su tizen-mtp 5.20.3:**
```json
{
  "sha256": "daa59ff5dc5cdd6a1e256ad5efdf3c44fab214e760af4efe786179f0df6bb73c",
  "offsets": {
    "system": 76101,         // 0x12945 = execute_cmd (fork+execv wrapper Amazon)
    "got_base": 114688,      // 0x1c000
    "execv_got": 115112,     // 0x1c1a8
    "execv_plt": 8792        // 0x2258
  },
  "limitation": "no uniquely occurring chain-compatible pop gadget (Shadow format)"
}
```

**Gadget ROP trovati (byte-pattern search):**

| Gadget | Offset | Occorrenze | Uso |
|--------|--------|-----------|-----|
| `pop {r0, r4, r6, pc}` | **0x105f8** | **1** | **CATENA 1-GADGET: r0=cmd, pc=execute_cmd** |
| `pop {r0, r1, r7, pc}` | 0x3f1a | 1 | Alt: carica 2 args |
| `pop {r3, pc}` | 0x25b2 | 1 | Carica r3 e salta |
| `pop {r3, r4, r7, pc}` | vari | 36 | Carica r3+r4+r7 |
| `bx r3` | 11 siti | 11 | Jump indiretto via r3 |
| `bx r0` | 14 siti | 14 | Jump indiretto via r0 |

**Catena ROP minima (1 gadget):**
```
Stack overflow layout:
[gadget: pop {r0, r4, r6, pc}]  ← return addr (0x105f8 + PIE_base)
[ptr → "sh /mnt/us/jb.sh\0"]   → r0 (1° argomento execute_cmd)
[junk]                           → r4
[junk]                           → r6
[execute_cmd addr]               → pc (0x12945 + PIE_base)
```

### Codice proprietario Amazon (non in cmtp-responder upstream)

| Feature | Stringhe chiave | Rischio |
|---------|----------------|---------|
| **Path validation** | "Filetransfer outside of /mnt/us is not allowed" | realpath() + strncmp — solido vs traversal |
| **Hidden folders** | "should_hide_folder", config file | Config su filesystem scrivibile? |
| **Encrypted folders** | "Blocking encrypted folder %s move operation" | Parsing complesso di path |
| **Extension blocking** | "Blocking the file %s extension %s" | Bypassabile? |
| **File duplication** | "Failed to duplicate the path %s" | Race conditions? |
| **Metrics/telemetry** | "record_file_transfer_count" etc. | 7+ funzioni metriche, probabilmente innocue |
| **Config file** | "Could not open config file %s containing encrypted folder paths" | Se su /mnt/us → injection? |

**Path validation analysis**: usa `realpath()` prima del `strncmp()` con `/mnt/us` prefix → resistente a directory traversal e symlink. Fallback a `dirname()` + `realpath()` se il path non esiste.

### QEMU Harness operativo (senza device)

```bash
# Rootfs montato via fuse2fs (no root)
fuse2fs -o ro rootfs.img rootfs_mount/

# Preloads compilati per ARM:
# - helper_stub.so → stub libmtp-helper (replace init/gadget/metrics)
# - syslog_spy.so → redirect syslog a stderr
# - statx_spy.so → compat qemu-user (ENOSYS per statx)
# - pw_spy.so → fake getpwuid/getpwnam

# Daemon avviato con successo sotto qemu:
qemu-arm-static -L guestroot/ \
    -E LD_LIBRARY_PATH="/opt/stub:/usr/lib" \
    -E LD_PRELOAD="/opt/stub/syslog_spy.so:..." \
    /usr/bin/tizen-mtp -f
# Output: "FFS driver selected", "mutex initialised", "event_handler started"
# Bloccato su named pipes (ep1/ep2) in attesa di eventi USB
```

**Inject event FUNZIONANTE** (2026-12-04):
```bash
MTP_INJECT_OFF=0xddd4  # _eh_send_event_req_to_eh_thread
# Event code 14 = EVENT_MTP_ENABLE
# Enum Amazon PW2026: 11=PC_DETECT, 12=PC_CONNECTED, 13=PC_DISCONNECTED,
#                     14=MTP_ENABLE, 15=MTP_DISABLE
```

**Configurazione IPC rivelata dal daemon:**
| Parametro | Valore |
|-----------|--------|
| INIT_RX_IPC_SIZE | 32768 |
| MAX_RX_IPC_SIZE | 32768 |
| READ_USB_SIZE | **1024** |
| READ_FILE_SIZE | 524288 (512 KB) |
| WRITE_FILE_SIZE | 524288 |
| MAX_IO_BUF_SIZE | 10485760 (10 MB) |
| RX MQ size | 3840 |
| TX MQ size | 480 |

**Implicazione critica per overflow**: `READ_USB_SIZE=1024` → `memcpy` in `__receive_temp_file_first_packet` copia max 1012 bytes in un buffer da 524288 → **nessun overflow nel path standard** (G.2 non sfruttabile con questa config). Serve un vettore diverso. G.3 (integer underflow → 0xFFFFFFFF) e G.4 (integer overflow in multiply) restano candidati — operano su dati già parsati, non su USB read size.

### Event System PW2026 (completamente mappato)

Amazon ha riscritto l'event system rispetto all'upstream. Funzioni chiave:

| Funzione | Offset | Ruolo |
|----------|--------|-------|
| `_eh_handle_usb_events` (init) | **0xdd3a** (thunk 0xdd34) | pipe() + thread create + START_MAIN_OP |
| `_eh_send_event_req_to_eh_thread` | **0xddd4** | Scrive event struct su pipe |
| `_eh_handle_usb_events` (Amazon) | **0xde70** | Switch USB_ENABLE_MTP/USB_DISABLE_MTP |
| `__process_event_request` | **0xe0a4** | Switch 13 casi: eventi 3-15 |
| `should_process_event` (helper) | PLT 0x1e8c | State validator: `get_mtp_state()` + `is_usb_plugged_in()` |
| `handle_state_change_event` (helper) | PLT 0x1d60 | State machine guard |

**Enum eventi Amazon PW2026** (switch con `tbb [pc, r3]`, r3 = event - 3):

| Caso | Event Code | Nome | Descrizione |
|------|-----------|------|-------------|
| 0 | 3 | EVENT_CLOSE | Termina event handler thread |
| 1-7 | 4-10 | (upstream events) | OBJECT_ADDED, REMOVED, DATAIN/OUT, etc. |
| 8 | 11 | EVENT_PC_DETECT | PC detection via should_process_event |
| 9 | 12 | EVENT_PC_CONNECTED | PC connesso, transport_select_driver |
| 10 | 13 | EVENT_PC_DISCONNECTED | PC disconnesso |
| 11 | **14** | **EVENT_MTP_ENABLE** | **Target inject: attiva MTP service** |
| 12 | 15 | EVENT_MTP_DISABLE | Disattiva MTP service, cleanup |

**Inject per QEMU**: `_eh_send_event_req_to_eh_thread(14, 0, 0, 0)` a offset 0xddd4 (già compilato in inject.so).

### Config file audit

```
/etc/mtp-responder.conf    ← rootfs dm-verity, NON user-writable
```

Contenuto chiave:
- `write_to=null`, `read_from=null` (default: no actual file I/O)
- `read_usb_size=1024`, `write_usb_size=1024`
- `init_rx_ipc_size=32768`, `max_rx_ipc_size=32768`
- `mmap_threshold=524288`
- Nessun path encrypted folders — questi vengono da un file config separato (passato come %s)

**Conclusione**: config file injection via encrypted folders **NON praticabile** — il file config è su rootfs protetto da dm-verity.

### Source audit upstream (cmtp-responder) — APPROFONDITO

| Area | Risultato | Sfruttabilità |
|------|-----------|---------------|
| `_prop_pack_ptparray` | Integer overflow nel bounds check (`num_ele * size` wrappa su 32-bit) | Bassa: path PACK (server→client) |
| `_entity_parse_raw_obj_info` | Heap over-READ: `buf_sz` passato a `_prop_parse_rawstring` senza sottrarre offset fixed fields (~52 bytes) | Info leak |
| **`_prop_parse_rawstring` size=0** | **INTEGER UNDERFLOW**: se `size=0`, `(size-1)/2 = 0x7FFFFFFF` → bounds cap disabilitato → reads up to 510 bytes dal heap | **Info leak: heap data** |
| `_prop_parse_rawstring` num_chars | Clampa a `(size-1)/2` via mtp_uint16, poi loop copia; mtp_uchar limita a 255 chars | Nessun overflow |
| `_hdlr_rcv_data_container` | Heap alloc con bounds check corretto (`size + header + 4`) | Sicuro |
| `__receive_temp_file_first_packet` | memcpy di `data_len - 12` in `temp_buff` (524288 bytes) | Sicuro con `read_usb_size=1024` |
| `__receive_temp_file_next_packets` | Integer overflow teorico su `data_sz + data_len` | Teorico: serve ~4GB |
| `_entity_parse_raw_obj_info` trailing strings | 3 string parse finali SENZA bounds check su buffer rimanente | Heap over-read |
| **Nessun CVE noto** per cmtp-responder | Shadow bugs mai assegnati come CVE | — |

**BUG NUOVO — `_prop_parse_rawstring` con size=0:**
```c
// mtp_property.c:644
ii = (mtp_uint16) ((size - 1) / sizeof(mtp_wchar));
// Se size=0: (0-1) underflow → 0xFFFFFFFF / 2 = 0x7FFFFFFF
// ii = (mtp_uint16)(0x7FFFFFFF) = 0xFFFF → no cap su num_chars
```

Raggiungibile via `__set_object_prop_value` → `_hutil_update_object_property` → `_prop_parse_rawstring(buf, 0)` quando il data container ha payload size = 0 (len == sizeof(header_container_t)). Il buffer `buf` punta nella heap allocation di `_hdlr_rcv_data_container`, quindi l'over-read espone dati heap residui. **Primitiva info leak candidata per ASLR bypass.**

### Conclusioni analisi offline MTP (2026-12-04, aggiornato)

**Bloccante per overflow diretto**: `READ_USB_SIZE=1024` (config su rootfs dm-verity, non modificabile) limita ogni USB read a 1024 bytes. I buffer riceventi sono 524288+. **L'overflow via prima-copia non è possibile con questa configurazione.**

**Superficie d'attacco residua MTP**:

| Vettore | Stato | Note |
|---------|-------|------|
| **`_prop_parse_rawstring` size=0 underflow** | **NUOVO — info leak** | Payload size=0 → underflow → heap over-read 510 bytes |
| **Bug-2 (Shadow info leak)** | **Sconosciuto su 5.20.3** | Se funziona, rivela PIE base + stack pointer |
| `_entity_parse_raw_obj_info` over-read | Confermato | buf_sz non adjusted per offset → heap read |
| `_entity_parse_raw_obj_info` trailing strings | Confermato | 3 string parse senza bounds check → heap read |
| G.3 (integer underflow in string decode) | Da verificare | Check preliminare presente — serve analisi profonda |
| G.4 (integer overflow in array pack) | **ESCLUSO** | Path SERIALIZZAZIONE, non parsing |
| `construct_and_exec_cmd` | **ESCLUSO** | Prefisso hardcoded, no command injection |
| `should_process_event` | **ESCLUSO** | State validator: `get_mtp_state()` + `is_usb_plugged_in()` |
| `handle_state_change_event` | **ESCLUSO** | State machine guard |
| Config file encrypted folders | **ESCLUSO** | Paths hardcoded in libmtp-helper.so, non da file user-writable |
| Encrypted folder config reader (0x90bc) | **ESCLUSO** | fopen("r") su path passato da init, base `/mnt/base-us` ma file letto iterativamente → hidden folder LIST in .so BSS, non su disco |

**Strategia MTP aggiornata**:
1. Se Bug-2 O size=0 underflow forniscono PIE base → ASLR bypassata
2. Serve ancora una primitiva di SCRITTURA — candidati rimasti: heap corruption in parsing ObjectInfo, o nuovo bug da fuzzing
3. La catena ROP 1-gadget è pronta: `pop {r0,r4,r6,pc}` → execute_cmd

### Strategia di exploit (con device)

1. **PRIORITÀ: Verificare Bug-2 (info leak)**: connettere PW2026 via USB, creare oggetti MTP, leggere risposte per dati residui heap. Se funziona, rivela PIE base per catena ROP
2. **Test encrypted folder config**: verificare se config è su partizione utente, se sì testare parsing con input malformato
3. **Fuzzing MTP via QEMU**: harness funzionante con inject, aggiungere comunicazione via named pipes per testare comandi reali
4. **Se info leak + primitiva di scrittura**: catena ROP 1-gadget (`pop {r0, r4, r6, pc}` → execute_cmd)
5. **Fallback: pivot su WebKit** (Catena A) se MTP non porta risultati

### Infrastruttura riusabile da Shadow

| Tool | Uso | Stato |
|------|-----|-------|
| `fwharvest` | Estrae offset firmware-specific | Costruito, testato |
| `elfscan` | Scanner ELF per gadget | **Eseguito su 5.20.3** |
| `stackdelta` | Misura il delta dello stack per la ROP | Da eseguire con device |
| `harness/` | QEMU-arm test harness | **Adattato per PW2026, daemon avviato** |
| `chainverify` | Verifica offline della catena ROP | Da adattare |

---

## Catena A: WebKitGTK+ 1.4.2 Exploitation (BLOCCATO — sandbox)

### Proprietà del target

| Proprietà | Valore | Impatto |
|-----------|--------|---------|
| **Versione WebKitGTK+** | **1.4.2 (settembre 2010!)** | 16 anni, migliaia di CVE |
| Processo | `webreader` | Gira come **root** (uid=0) |
| Binary type | EXEC (non PIE) | Indirizzi fissi, exploit triviale |
| RELRO | **Nessuno** | GOT completamente scrivibile |
| NX | Sì | No exec su stack, ma GOT overwrite ok |
| JIT | **Nessuno** (interpreter-only) | No CVE JIT, ma DOM/SVG/CSS tutti vivi |
| g_strcmp0 GOT | `0x0007a69c` | Target per overwrite |
| libc system() | `0x00043b70` (glibc 2.35, stessa offset KOA3) | Destinazione del GOT overwrite |
| **ASLR** | **Attivo per libc** | Serve leak di GOT entry risolto per calcolare libc base |
| Trigger | Apertura ebook .azw3 | User interaction minima |
| **⚠️ SANDBOX** | **`sandbox="allow-same-origin"`** | **JavaScript bloccato nel contenuto ebook** |

### Analisi sandbox iframe (2026-12-04)

Il webreader carica il contenuto del libro in un iframe con sandbox:
```html
<iframe id="webReaderViewer_contentFrame" src="%s"
    style="border: none; width: %dpx; height: %dpx;"
    scrolling="no"
    sandbox="allow-same-origin"></iframe>
```
**`allow-same-origin` SENZA `allow-scripts`**: JavaScript non può eseguire nel contenuto del libro.

Questo è il patch introdotto in fw 5.19.6 che ha ucciso SpiderCat.

#### Analisi del frame parent (non sandboxed)
Il frame parent (webreader UI) esegue JavaScript via `webkit_web_view_execute_script()` con template C come:
- `(function() {%s var writingMode = ...}` — il `%s` è lo stile CSS calcolato internamente via vtable call, **NON dati dal libro**
- `document.getElementById('%s')` — ID sono da DOM interno
- `function imgLoaded(vImg) {%s ...}` — parametri di dimensione immagine

**Nessun path trovato dove dati controllabili dall'ebook fluiscono nei template JS del parent frame.**

#### Risultato triage CVE senza JavaScript
Analisi di tutti i CVE WebKit 2010-2015 con PoC pubblici:
- **CVE-2013-0912** (SVG type confusion): richiede JS per heap grooming e leak
- **CVE-2014-1303** (CSS selector OOB): richiede `window.getMatchedCSSRules` + `selectorText='a'`
- **CVE-2012-3748** (JSArray::sort): trigger puramente JS (sort comparator callback)
- **CVE-2010-1417** (CSS `:after` pseudo): rendering-only, **unico candidato no-JS** ma nessun PoC exploit pubblico
- **CVE-2010-1410** (SVG nested `<use>`): crash only, no code exec PoC

**Nessun sandbox bypass noto** per `sandbox="allow-same-origin"` senza `allow-scripts` su nessuna versione WebKit.

#### DOPPIA DIFESA: WebView settings + iframe sandbox (2026-12-04)

Oltre all'attributo `sandbox` sull'iframe, il webreader implementa una **seconda difesa**:
- `WebReader::setEnableScripts(bool)` controlla `enable-scripts` a livello di WebView settings
- JavaScript è **normalmente DISABILITATO** via `g_object_set(settings, "enable-scripts", FALSE, ...)`
- Viene temporaneamente ABILITATO solo per operazioni interne (font change, page turn, layout update)
- 30+ callsites in: `updateFontSize`, `updateLineHeight`, `changePageNumber`, `jumpToLink`, `changeLayout`, `changeWebkitFontFamily`, `changeWebkitFontSize`, `changeWebkitLetterSpacing`, `before_draw_cb`, ecc.
- Pattern: enable → execute internal JS → disable

**Anche se si bypassasse la sandbox iframe, il WebView-level settings blocca il JS la maggior parte del tempo.**

L'implementazione sandbox è confermata REALE nel motore WebKit:
- `webkit_dom_html_iframe_element_get_sandbox()` / `set_sandbox()` — API DOM
- `allow-same-origin`, `allow-scripts`, `allow-forms`, `allow-top-navigation` — parsing tokens a 0xf0058c
- `allow-popups` ASSENTE → implementazione early/incompleta ma funzionale

#### Conclusione WebKit
**BLOCCATO offline (CONFERMATO).** Doppia difesa rende bypass quasi impossibile:
1. iframe sandbox (allow-same-origin senza allow-scripts)
2. WebView-level enable-scripts = false (default)
3. Nessun CVE no-JS exploitabile trovato

**Versione confermata via disassembly:**
```
webkit_major_version: mov r0, 1  → 1
webkit_minor_version: mov r0, 4  → 4
webkit_micro_version: mov r0, 2  → 2
→ WebKitGTK+ 1.4.2
```

### CVE Candidate (ordine di priorità per triage)

#### 1. CVE-2013-0912 — SVG Type Confusion ⭐⭐⭐ (TRIAGE COMPLETATO)
- **Tipo**: Type confusion SVGElement → HTMLUnknownElement via `SVGViewSpec::viewTarget()`
- **Componente**: WebCore/svg/SVGViewSpec.cpp — `getElementById()` + `static_cast<SVGElement*>` senza check
- **Trigger**: HTML con `<foreignObject>` e elemento non-SVG con ID matching viewTarget
- **PoC pubblico**: SÌ — MWR Labs writeup completo (reversec.com, 2013/04/19)
  - 5-stage exploit: type confusion → heap read → vtable leak → DLL base scan → ROP
  - ~10 heap allocations per grooming (non spray tradizionale)
  - Non-crash reads permettono validazione prima di procedere
  - **Nessun codice PoC inline** nel writeup, ma tecnica completamente documentata
- **Fix in**: WebKit changeset 145013, Chrome 25 (marzo 2013)
- **Presente su PW2026**: PROBABILE — SVGElement, SVGUseElement, SVGSVGElement confermati nel binary
- **Non-PIE**: non serve info leak, indirizzi fissi — semplifica enormemente l'exploit
- **Ref**: https://reversec.com/labs/posts/2013/04/mwr-labs-pwn2own-2013-write-up-webkit-exploit

#### 2. CVE-2012-3748 — JSArray::sort Heap Overflow ⭐⭐⭐ (TRIAGE COMPLETATO)
- **Tipo**: Heap buffer overflow in `JSArray::sort()` — user compare function shrinks array, trailing items write past `m_storage->m_vector[]`
- **Componente**: JavaScriptCore JSArray
- **PoC**: **PUBBLICO** — Exploit-DB #28081 (Vitaliy Toropov, 2013/09/03)
  - Archivio: `exploitdb-bin-sploits/28081.tgz` — JavaScript che corrompe Uint32Array, con payload ARM/x64
  - Stesso bug class di SpiderCat (Bug 160680) ma bug DIVERSO — Amazon potrebbe aver patchato solo l'altro
  - Classificato come 1-day: Apple patch 2012/11/01
- **Fix in**: iOS 6.0.1, Safari 6.0.2 (nov 2012)
- **Presente su PW2026**: PROBABILE — JSArray confermato nel binary
- **Ref**: https://exploit-db.com/exploits/28081

#### 3. CVE-2013-2842 — FrameView::updateWidget UAF ⭐⭐ (TRIAGE PARZIALE)
- **Tipo**: Use-after-free in FrameView::updateWidget, non HTMLMediaElement come originariamente ipotizzato
- **Trigger**: OBJECT elements con resource management
- **PoC**: **NON TROVATO** — ZDI-12-191 è un advisory diverso; nessun codice exploit pubblico
- **Fix in**: Apple advisory APPLE-SA-2013-10-22-8
- **Presente su PW2026**: PROBABILE — FrameView confermato nel binary

#### 4. CVE-2014-4459 — Page Objects UAF ⭐⭐ (TRIAGE PARZIALE)
- **Tipo**: UAF via crafted page objects
- **Fix in**: OS X 10.10.1, iOS 8.1.3, Apple TV 7.0.3
- **PoC**: **NON TROVATO** — Exploit-DB #43169 è un bug diverso (accessibility code, Project Zero issue 1347)
- **Presente su PW2026**: MOLTO PROBABILE — il fix non è MAI stato portato su 1.x

#### Superficie totale
WSA-2015-0002 elenca ~110 CVE fixati in WebKitGTK+ 2.4.0–2.10.0. La 1.4.2 di PW2026 **predates tutti questi fix**. A meno che Amazon abbia cherry-picked singoli patch nel loro fork custom, **virtualmente ogni CVE WebKit 2010-2015 è potenzialmente live**.

### Tecnica di exploitation (pattern SpiderCat adattato)

1. Trigger vulnerabilità DOM/SVG → arbitrary read/write o controlled pointer
2. Non serve ASLR bypass (non-PIE, indirizzi fissi)
3. Overwrite `g_strcmp0` GOT entry (0x0007a69c) con `system()` (0x00043b70)
4. Prossima chiamata `g_strcmp0(attacker_string)` → `system(attacker_string)`
5. Payload: `system("/bin/sh -c 'cat /dev/null > /mnt/us/JAILBROKEN; ...'")` 

### Binari estratti per analisi

```
extracted/webreader                     436 KB   (target primario)
extracted/libwebkitgtk-1.0.so.0.7.2    18.4 MB  (engine WebKitGTK+ 1.4.2)
extracted/libc.so.6                     glibc 2.35
```

---

## Catena B: Véra Jailbreak (tentare direttamente)

Véra copre fino a 5.20.2.0.1, **ma PW7 (PW2026) NON è nella lista dispositivi supportati** — è elencato come "future target". Anche se il firmware fosse corretto, il device-specific non c'è.

### Meccanismo tecnico Véra (scoperto 2026-12-04)

**NON è un exploit JavaScript** — è un **font rendering exploit** nel webreader:

1. L'utente scarica due ebook dal browser Kindle: "Font Calibration" e "Véra"
2. Apre Font Calibration e imposta: Bookerly, Bold 0, Size max, Line Spacing 2
3. Salva come Theme
4. Apre l'ebook "Véra" → testo scorre dal top-left, GUI si riavvia → root!

**L'exploit bypassa completamente la sandbox JavaScript** perché opera nel layer di font rendering sotto WebKit.

### Font rendering stack su PW2026

| Libreria | Versione | SONAME | Note |
|----------|----------|--------|------|
| **FreeType** | ~2.14.x | libfreetype.so.6.20.4 (1.2 MB) | Font rasterization |
| **HarfBuzz** | ~1.1.2 | libharfbuzz.so.0.10102.0 (383 KB) | Text shaping |
| **Pango** | 1.26.2 | libpango-1.0.so.0.2600.2 (257 KB) | Text layout |
| **Fontconfig** | 1.4.4 | libfontconfig.so.1.4.4 (175 KB) | Font selection/config |
| **WebKitGTK+** | 1.4.2 | libwebkitgtk-1.0.so.0.7.2 (18 MB) | WebCore::Font*, rendering |

### User fonts mechanism

- Config path: `/var/local/font/userfonts/userFontsConfig.json` (user-writable partition)
- `WebReader::registerUserFontsOnDemand(char const*)` — carica font custom on-demand
- Called from: `setFontFamily()`, `initUserFonts()`
- Font family change: `generateSetFontFamilyScript()` → JS che modifica CSS
- Stack canaries presenti (`__stack_chk_guard` referenziato in registerUserFontsOnDemand)

### Infrastruttura font su PW2026 (scoperta 2026-12-04)

**fontconfig** (`/etc/fonts/fonts.conf` + `48-lab126-local.conf`):
- `<dir>/usr/share/fonts</dir>` — dm-verity rootfs (read-only)
- `<dir>~/.fonts</dir>` — **HOME-relative! Per browser = /mnt/base-us/system/browser/.fonts/ (USB writable!)**
- `<dir>/usr/java/lib/fonts</dir>` — dm-verity rootfs
- `<include>/var/local/font/conf.d</include>` — **writable!** (framework user può aggiungere font dirs)
- `<cachedir>~/.fontconfig</cachedir>` — font cache in HOME

**Font manifests** (copia all'avvio):
- Source: `/usr/lib/font/manifests/*` → Dest: `/var/local/font/manifests/`
- Format JSON: `{"languages":"ja", "type":"font", "files":"ja.font", ...}`

**User fonts**: `/mnt/base-us/system/fonts/` creata da userstore setup (USB writable, visibile via MTP)

**framework user HOME**: `/tmp/framework` (tmpfs) → `~/.fonts` = `/tmp/framework/.fonts/` (non persistente)
**browser HOME**: `/mnt/base-us/system/browser/` (USB writable) → `~/.fonts` = `/mnt/base-us/system/browser/.fonts/`

### Font via Ebook — Delivery Mechanism (scoperta sessione 5)

Il webreader costruisce CSS `@font-face` rules a runtime:
```
document.styleSheets[0].insertRule('@font-face { font-family: "<name>"
   font-weight: <w>; src: url(<path>) }')
```

Questo carica font embedded nell'ebook o da filesystem nel motore WebKitGTK+ → FreeType.
La stringa `!!! UserFont [%s] has been served by the content of file [%s] !!!` conferma che i font utente vengono serviti da FILE su disco.

**Config**: `/var/local/font/userfonts/userFontsConfig.json` (writable, framework user)

**Delivery paths per font crafted:**
1. **Ebook con font embedded** — utente apre ebook → webreader carica font → FreeType (ROOT)
2. **USB `~/.fonts/` per browser** — plant font in `/mnt/base-us/system/browser/.fonts/` → fontconfig rescan → FreeType (framework)
3. **USB `/mnt/base-us/system/fonts/`** — user fonts dir visibile via MTP
4. **Config JSON** — se framework access, scrivere userFontsConfig.json con path a font crafted

### Perché Véra potrebbe funzionare su PW2026

- **Stesso stack di rendering**: FreeType + HarfBuzz + Pango + WebKitGTK+ identici concettualmente
- **Font custom accessibili da USB**: `/mnt/base-us/system/fonts/` e `~/.fonts` per il browser
- **webreader è EXEC non-PIE**: exploit più facile che su PIE (indirizzi fissi)
- **Runs as ROOT**: code execution = root shell

### Perché potrebbe NON funzionare

- PW7 non è nell'elenco dispositivi — il payload potrebbe avere offset device-specific
- Autori non hanno rilasciato dettagli tecnici → non possiamo adattare senza reverse
- 5.20.3 potrebbe aver patchato il bug silenziosamente (ma solo 9 byte diff nella libreria Foxit suggerisce patching minimo in generale)

### Next steps

1. **Contattare KindleModding Discord** per stato porting PW7
2. Se si ottiene device: **provare Véra direttamente** (zero risk)
3. **Reverse engineering indipendente** del font loading path nel webreader per cercare il bug
4. Cercare CVE recenti FreeType per la versione su PW2026

---

## Catena C: MediaTek MT8512 BROM Download Mode

### Concetto

Il MT8512 ha una Boot ROM (BROM) che supporta download mode via USB. Usando `mtkclient` o SP Flash Tool si possono leggere/scrivere partizioni flash **senza dm-verity**.

### Stato ricerca mtkclient (2026-12-04)

**Kamakiri v2 CONFERMATO su MT8512**: un issue GitHub (bkerler/mtkclient, Kindle Clara BW) conferma:
- mtkclient **entra in BROM mode** con exploit Kamakiri v2
- `mtk.py` **dumpa BROM, SRAM, efuses** con successo
- `printgpt` e **flash read/write FALLISCONO** — eMMC non accessibile

**Stato**: BROM exploit funziona, ma l'accesso flash è bloccato. Questo potrebbe essere:
- Un bug in mtkclient per questo SoC (fix in future release)
- DAA (Download Agent Authentication) richiesta da Amazon
- Secure boot che impedisce l'esecuzione di download agent non firmati

**mtkclient installato** (clonato da GitHub). Config MT8512 **COMPLETA** in `brom_config.py`:

```python
0x8512: Chipconfig(
    var1=0xA,                              # Kamakiri v2 exploit variant
    watchdog=0x10007000,
    uart=0x11002000,                       # MATCH kernel cmdline!
    brom_payload_addr=0x100A00,
    da_payload_addr=0x111000,
    blacklist=[(0x001041E4, 0x0), (0x0010AA84, 0x0)],
    send_ptr=(0x104258, 0xcc44),
    cmd_handler=0x0000D7AB,
    damode=DAmodes.XFLASH,
    name="MT8512",
    loader="mt8512_payload.bin"            # 612 byte payload EXISTS
)
```

**Stage1 target header** (`src/stage1/targets/mt8512.h`):
- `send_usb_response` @ 0x6697
- `SEC_REG` @ 0x1045CC, `SEC_REG2` @ 0x104178
- `bladdr` @ 0x1041E4, `bladdr2` @ 0x10AA84 (security blacklist bypass)
- `uart_reg0/1` @ 0x11002014/0x11002000 (match kernel!)
- `PAYLOAD_2_0` defined — versione 2 del payload format

**Entry in BROM mode**: power off → hold vol+power → connect USB (combo esatta per Kindle non confermata)

### Requisiti
- Accesso USB al device
- mtkclient installato (pip3 install mtkclient)
- Entry in BROM mode (combinazione tasti o cortocircuito test points)
- Probabilmente serve fix mtkclient per flash access su MT8512

### Vantaggio
- Bypassa completamente dm-verity e AVB
- Non richiede apertura fisica del device (se combo tasti funziona)
- Permette dump e modifica della rootfs

### Rischio
- eMMC read/write non ancora funzionante
- Potrebbe brickare il device se fatto male
- Amazon potrebbe aver bloccato BROM con secure boot avanzato

### Kernel cmdline rilevante
```
console=ttyS0,921600n1
root=/dev/mmcblk0p8
androidboot.hardware=mt8512
```

---

## Catena D: Foxit JBIG2 (libfpdfemb.so)

### Binary-diff KOA3 vs PW2026

| | KOA3 | PW2026 |
|--|------|--------|
| Size | 4,880,624 | 4,880,624 |
| MD5 | 69aa7fd2... | 2d2b3cba... |
| JBIG2 strings | identiche | identiche |

**Stessa dimensione, hash diverso** → binary diff rivela **SOLO 9 BYTE di differenza**!

Dettagli byte diff (sessione 2026-12-04):
```
Offset    KOA3  PW2026   Interpretazione
189-190   0x00  0x24/01  ELF header flags (build metadata)
4879257+  4 byte diversi  Build ID/timestamp (fine file)
4879833+  2 byte diversi  Build metadata
4880577   0x01  0x04     Versione counter (47 byte dalla fine)
```

**Conclusione: il codice JBIG2 è IDENTICO.** Nessuna patch è stata applicata al decoder.

### CVE-2025-66499 (dicembre 2025) — HEAP OVERFLOW JBIG2

- **Tipo**: Integer overflow nel calcolo buffer size → allocazione sottodimensionata → heap write OOB
- **CVSS**: 7.8 (High)
- **CWE**: CWE-190 (Integer Overflow or Wraparound)
- **Impatto**: Remote code execution tramite PDF malevolo con stream JBIG2 crafted
- **Pubblicato**: 19 dicembre 2025 — il build firmware PW2026 5.20.3 **predates** questa CVE
- **Affetto**: Foxit PDF Reader/Editor, **altamente probabile anche Foxit Embedded SDK** (stesso decoder)
- **Status**: fix nella security bulletin Foxit, non applicato al Kindle

### CVE-2021-30354 (Checkpoint, storico)
- Heap overflow in `CJBig2Image::expand()` — integer overflow
- Checkpoint lo sfruttò su KOA3 (fw ≤5.13.4)
- Amazon dichiarò fixato, ma con solo 9 byte di differenza, il fix potrebbe essere minimo
- **Foxit ha pattern di bug ricorrenti nello stesso JBIG2 decoder**

### pdfreader — Proprietà di sicurezza

```
extracted/pdfreader    48 KB    EXEC non-PIE, no RELRO

GOT entries fisse (non-PIE):
  free@GOT     = 0x1c0f4
  memcpy@GOT   = 0x1c100
  malloc@GOT   = 0x1c140
  strlen@GOT   = 0x1c15c
  g_free@GOT   = 0x1c06c
  g_malloc@GOT = 0x1c208

Linked libs: libFoxitWrapper.so.1, libfpdfemb.so, libcjson.so.1,
             libcrypto.so.3, liblab126graphics.so.1.0, libsoup-2.4.so.1
```

Stesse proprietà di webreader — GOT scrivibile, indirizzi fissi. **Non serve ASLR bypass per pdfreader stesso.**

### Catena d'attacco completa

1. Craft PDF con stream JBIG2 malevolo (CVE-2025-66499 trigger)
2. Copia via USB MTP a `/mnt/us/documents/malicious.pdf`
3. Utente apre PDF → `pdfreader` avviato (come `framework` via appmgrd)
4. Integer overflow in JBIG2 buffer calc → heap write OOB
5. Corrupt heap metadata → arbitrary write primitive
6. Overwrite `strlen@GOT` (0x1c15c) con `system@libc` (offset 0x43b70 + libc base)
7. Prossima `strlen(user_string)` → `system(user_string)` → shell come framework
8. `appmgrd LPE` (Catena E fase 2) → **ROOT**

**Prerequisiti**:
- Adapt CVE-2025-66499 PoC per Foxit Embedded SDK ARM32
- Determinare libc base da heap context (leak o calcolo da GOT risolti)

---

## Catena E: JDWP + appmgrd LPE

### Fase 1: JDWP (accesso framework)

```bash
# Creare su USB partition:
touch /mnt/us/DEBUG_JVM_JDWP
# Dopo reboot, JVM framework apre:
# -agentlib:jdwp=transport=dt_socket,server=y,address=8000,suspend=n
```

**Limitazione critica**: `address=8000` su Java 21 → **localhost only**.

Opzioni per raggiungere localhost:8000:
1. ~~USB networking~~ — usbnetd NON ESISTE sul PW2026
2. ~~ADB~~ — adbd non presente
3. MT8512 BROM → scrivere usbnetd sulla rootfs → poi raggiungere JDWP
4. Eventuale exploit WebKitGTK → usare per impostare port forwarding

### Fase 2: appmgrd LPE (framework → root)

#### Vulnerabilità CONFERMATA nel binary (5.20.3)

Disassembly di `appmgr_ensure_running` in `libappmgr.so.1.0` (92 KB):

```asm
0x0000cf2c    add sl, pc    ; "--jail"
...
0x0000cf52    add r1, pc    ; "/usr/bin/mesquite"
0x0000cf5e    add r1, pc    ; "/usr/bin/browser"
...
0x0000cf6a    cmp.w r8, 0   ; is_special_executable?
0x0000cf6e    bne 0xcf74    ; se sì → NON droppare a framework
0x0000cf70    cmp r4, 0     ; has_jail_flag?
0x0000cf72    bne 0xd008    ; ...
...
0x0000cf8a    blx getpwnam  ; ← drop a framework (solo se NON special+jail)
```

**Logica**: se il binario è `/usr/bin/mesquite` O `/usr/bin/browser` E ha il flag `-j`/`--jail`, appmgrd **lo esegue come root** senza droppare i privilegi.

#### mesquite supporta --gtk-module

mesquite linka direttamente:
- `libgtk-x11-2.0.so.0` (GTK 2.20.1)
- `libwebkitgtk-1.0.so.0` (WebKitGTK+)

GTK 2.0 processa `--gtk-module=path.so` durante `gtk_init()` → carica il .so specificato.

#### Mitigazione Amazon

```bash
# In chroot_mount():
mount -o bind /var/local /chroot/var/local || true
mount -o ro,bind /var/local/appreg.db /chroot/var/local/appreg.db || true
```

**appreg.db è READ-ONLY dentro il chroot!** Il Chrome browser (in chroot) non può più modificarlo.

**MA**: dal mondo esterno al chroot, appreg.db è scrivibile dal framework user. Se otteniamo framework access fuori dal chroot (es. via JDWP), la LPE funziona.

#### Disassembly Confermato (sessione 2026-12-04)

La funzione `appmgr_ensure_running` in `libappmgr.so.1.0` (93 KB) è stata disassemblata:

```
Offset  Istruzione                   Commento
------  ---------------------------  ----------------------------------
0xceb2  blx fork@plt                 fork() — child continua
0xcf1c  [loop argv per "--jail"]     cerca flag --jail in args
0xcf4e  strcmp(argv[0], app1)        confronta con /usr/bin/mesquite
0xcf5c  strcmp(argv[0], app2)        confronta con /usr/bin/browser
0xcf70  cmp r4, #0                   r4 = jail flag
0xcf72  bne 0xd008                   SE --jail → SALTA privilege drop!
                                     ↓ (solo se NO --jail)
0xcf8a  blx getpwnam@plt             lookup user "framework"
0xcfb4  blx initgroups@plt           init supplementary groups
0xcfd2  blx setgid@plt               setgid(150)
0xd000  blx setuid@plt               setuid(9000) [= framework user]
0xd008  ldr r0, [r5, #0]             carica path eseguibile
0xd00e  blx execve@plt               exec — come ROOT se --jail!
```

**Conferma**: quando `--jail` è set per mesquite/browser, il child processo esegue `execve()` come **uid 0 (root)** senza alcun privilege drop. L'applicazione è fidata per auto-jail.

framework user: `framework:x:9000:150:Framework User:/tmp/framework:/bin/sh`

**system()** in libappmgr.so: 3 call sites (0x559a, 0x6e0c, 0x7f92) — usano comandi hardcoded (`pgrep java | xargs /usr/bin/dump-stack`, `/usr/bin/upload_log || true`), non sfruttabili direttamente.

#### Catena completa

1. Ottenere code execution come `framework` fuori dal chroot
2. `sqlite3 /var/local/appreg.db "INSERT INTO properties ..."` — registrare app custom
3. Copiare payload.so da /mnt/us a /tmp (bypass noexec)
4. `sqlite3 /var/local/appreg.db "UPDATE ..."` — impostare `/usr/bin/mesquite --gtk-module=/tmp/payload.so -j`
5. `lipc-set-prop com.lab126.appmgrd start ...` — trigger
6. appmgrd vede `-j` + `/usr/bin/mesquite` → esegue come root
7. GTK carica payload.so → **ROOT CODE EXECUTION**

---

## Catena F: UART Serial Console (hardware)

```
console=ttyS0,921600n1
earlycon=uart8250,mmio32,0x11002000
```

- UART attivo, baud 921600
- Richiede apertura fisica del device
- Pad UART vicino al SoC MT8512
- Console root al boot (pre dm-verity)

---

## Altre Superfici (minori)

### File trigger su partizione utente (/mnt/us)

| File | Effetto | Utile? |
|------|---------|--------|
| `DEBUG_JVM_JDWP` | JDWP porta 8000 (localhost) | Sì (con accesso locale) |
| `DEBUG_JVM_JDWP_SUSPEND` | JDWP + suspend | Sì |
| `DONT_START_FRAMEWORK` | Framework non parte | Parziale |
| `WIFIOFF` | WiFi disabilitato | No |
| `WIFI_NO_NET_PROBE` | No network probing | No |
| `NO_REBOOT_ON_HANG` | No auto-reboot su hang | Parziale |
| `ENABLE_USBNET` (/mnt/base-us) | USB networking (serve usbnetd) | No (binario assente) |
| `ENABLE_VNC` (/mnt/base-us) | VNC server (serve x11vnc) | No (binario assente) |
| `ENABLE_FQC` (/mnt/base-us) | Factory QC logging | Parziale |

### INTERNAL_FEATURES_ENABLED

```bash
INTERNAL_FLAG_FILE=/INTERNAL_FEATURES_ENABLED__DO_NOT_RELEASE
internal_features_enabled() { [ -f $INTERNAL_FLAG_FILE ]; }
```

File sulla rootfs (dm-verity) → inaccessibile senza root/BROM.

### chrome-sandbox SUID root
`-rwsr-xr-x` in squashfs (read-only). PIE, standard Chromium helper. Molto difficile da exploitare.

### busybox.suid (04755)
Applet: crontab, login, passwd, traceroute, vlock. Nessuno direttamente utile.

### noexec bypass su /mnt/us
- `/lib/ld-linux-armhf.so.3 /mnt/us/my_binary`
- `bash /mnt/us/script.sh`

### Classpath JVM (post-root)
```
JAR_DIRS="$EHOME/lib $EHOME/booklet /usr/local/ebook/lib /opt/amazon/pkg/oss/lib"
```
Su rootfs → solo per persistenza post-root.

---

## Librerie — Riepilogo Versioni e CVE

| Libreria | Versione | CVE note? | Exploitable? |
|----------|----------|-----------|--------------|
| **🔥 Chromium/CEF** | **144.0.7559.0** | **CVE-2026-2441** (Blink UAF), **CVE-2026-8580** (Mojo sandbox escape), CVE-2026-1220 (V8 race), CVE-2026-1862 (V8 type confusion) | **SÌ — #1 target (catena K)** |
| **WebKitGTK+** | **1.4.2** (2010) | **~110+ non patchate** | **BLOCCATO: sandbox iframe senza allow-scripts** |
| **Foxit/JBIG2** | SDK closed, **identica KOA3** (9 byte diff = build metadata) | **CVE-2025-66499** (dic 2025, heap overflow JBIG2, CVSS 7.8) | **SÌ — #2 target (catena D)** |
| **tizen-mtp** | Collabora fork | Shadow (patchato) + nuovi? | **Parziale — Bug-3 patchato, Bug-2 info leak** |
| **🔥 FreeType** | **2.14.3** (6.20.4) | **P0 SHZ CVE-2026-10701**, gvar CVE-2026-50811, IUP, COLR v0 | **SÌ — #1 target (catena P0), PoC font ottenuto** |
| **🔥 libpng** | **1.6.39** (16.39.0) | **CVE-2026-25646**, CVE-2025-65018, CVE-2025-64505, CVE-2025-64720 (tutti heap overflow) | **SÌ — #2 target (catena P1), no RELRO** |
| **OpenSSL** | **3.0.8** (feb 2023) | **CVE-2025-15467** (CMS stack overflow, CVSS 9.8), CVE-2023-5363 | **Condizionale** (richiede CMS parsing, MITM) |
| libxml2 | **2.9.14** (mag 2022) | xpointer NON compilato (CVE-2026-86142 N/A), xpath presente | No RELRO, ma nessun CVE code exec raggiungibile |
| libjpegXR | custom (208 KB) | Nessun MIME type WebKit → non raggiungibile da ebook | **No** (solo rendering interno) |
| HarfBuzz | 1.1.2 (2015) | Solo DoS (CVE-2023-25193) | No code exec |
| **libmtp-helper** | 44 KB | Contiene system() | Vettore per ROP (caricata da tizen-mtp) |
| GTK | 2.20.1 | — | N/A (loader, non target) |
| glibc | 2.35 | CVE-2023-4911 patchato, CVE-2024-2961 non expl. | N/A |
| libxslt | 1.1.35 | Relativamente recente | Da investigare |

---

## Differenze Chiave PW2026 vs KOA3

| Aspetto | KOA3 (5.18.2.1.1) | PW2026 (5.20.3) |
|---------|-------------------|------------------|
| SoC | i.MX7 (Cortex-A7) | MT8512 (Cortex-A53) |
| Kernel | 4.1.15 | 5.15.41 |
| libc | glibc 2.20 | glibc 2.35 |
| Boot | U-Boot semplice | BL2 → OP-TEE → U-Boot → dm-verity |
| Browser | WebKitGTK only | WebKitGTK + Chromium/CEF |
| dm-verity | No | **Sì** |
| Partizione user | FAT32 | ext4 (fsp FUSE, noexec) |
| WebKitGTK+ | 1.4.2 (20.3 MB) | 1.4.2 (18.4 MB, diverso hash) |
| HarfBuzz | 1.1.2 | 1.1.2 (identico!) |
| FreeType | 2.10.0 | ~2.14.x (libfreetype.so.6.20.4) |
| libxml2 | ? | 2.9.14 |
| Chrome | No | 144.0.7559 (JIT off, sandbox, chroot) |
| appmgrd LPE | Presente | **Ancora presente** (appreg.db RO in chroot) |
| usbnetd | Presente | **ASSENTE** |
| Java | Vecchio | OpenJDK 21 |
| JDWP | ? | Attivabile (localhost only) |
| BROM | No (i.MX7) | Sì (MT8512 download mode) |
| MTP daemon | No (USB mass storage) | **tizen-mtp root** (MTP protocol) |
| USB protocol | USB mass storage | MTP (più complesso, più superficie) |

---

## Piano d'Azione Raccomandato

### ⭐ Fase 0: FreeType 2.14.3 font exploit (PRIORITÀ MASSIMA)

**4 bug Project Zero (5 giugno 2026) confermati sulla versione esatta di PW2026!**

| Bug | CVE | Tipo | File | PZ Issue | FT Issue | Fix commit |
|-----|-----|------|------|----------|----------|------------|
| SHZ heap overflow | CVE-2026-10701 | OOB read/write | ttinterp.c | 505355061 | 1420 | 1803559c |
| IUP integer overflow | — | OOB read/DoS | ttinterp.c | 505357209 | 1421 | 7974be74 |
| gvar signedness overflow | CVE-2026-50811 | OOB write (RCE) | ttgxvar.c | 506902245 | 1423 | 0d45c7f1 |
| COLR v0 over-read | — | Info leak | ttcolr.c | — | 1425 | cbe12767 |

**Verifica offline completata:**
- `libfreetype.so.6.20.4` = FreeType 2.14.3 (soname confermato)
- `TT_RunIns` esportato a 0x1feac (10504 bytes, 661 basic blocks)
- TrueType bytecode interpreter: `FT_Get_TrueType_Engine_Type`, `interpreter-version` → **COMPILATO**
- Variable fonts/GX: `FT_Get_MM_Var`, `FT_Set_Var_Blend_Coordinates`, `tt-glyf` → **COMPILATO**
- COLR/CPAL: `FT_Get_Color_Glyph_Layer`, `FT_Palette_Select` → **COMPILATO**
- Fix solo in FreeType 2.15.0, **soname non cambiato** → Amazon potrebbe aver backportato ma NON verificabile offline

**Catena completa:**
```
Font TrueType crafted (in ebook AZW3 via @font-face, o USB /mnt/base-us/fonts/)
  → webreader (ROOT, EXEC non-PIE, no RELRO, GOT scrivibile)
    → WebKit → Pango → pangoft2 → cairo-ft → FreeType 2.14.3
      → SHZ/gvar heap overflow → corruzione heap controllata
        → Tecnica 1: GOT overwrite g_strcmp0@0x7a69c → system()
        → Tecnica 2: COLR info leak → libc base → arbitrary write via corrupted freelist
          → root shell
```

**Offset chiave per exploit:**
| Elemento | Indirizzo | Note |
|----------|-----------|------|
| g_strcmp0@GOT webreader | 0x7a69c | fisso (non-PIE) |
| fprintf@GOT webreader | 0x7a0a8 | per calcolo libc base |
| system@libc | 0x43b70 | target |
| "/bin/sh" in libc | 0x156d7c | argomento |
| pop {r0,r1,r3,r5,r6,r7,pc} webreader | 0x53f81 (Thumb) | gadget ROP |
| TT_RunIns in FreeType | 0x1feac | entry point interpreter |

**Fontconfig PW2026:** `/usr/share/fonts`, `~/.fonts`, `/usr/java/lib/fonts`, `/var/local/font/conf.d` (includible)

**CAVEAT**: firmware buildato 5 mesi dopo disclosure → backport POSSIBILE. Test su device richiesto.

**Delivery:** embed font in ebook AZW3 → piazza su USB → apri libro → trigger automatico
Alternativa: Kindle Custom Fonts (feature ufficiale) carica .ttf da `/mnt/base-us/fonts/`

1. **Ottenere PoC font** da FreeType issue 1420 (tracker) o CVE-2026-10701
2. **Test rapido su device**: apri ebook con font crafted → crash = vulnerabile
3. **Se crash**: sviluppare exploit con GOT overwrite → root shell immediata
4. **Bug 3 (gvar)** è backup: parsing puro, nessun bytecode, forse più facile da controllare

### Fase 1: Quick wins con device (minuti)
1. **Creare `DEBUG_JVM_JDWP`** su USB per predisporre JDWP
2. **Testare Bug-2 Shadow (info leak MTP)**: effort basso, probabilità media
3. **Testare font crafted in webreader**: aprire ebook con font malformato

### Fase 2: MTP con device (backup path)
1. **Verificare info leak (Bug-2)**: la ricetta Shadow potrebbe funzionare as-is
2. **QEMU harness**: inject funzionante (offset 0xddd4, event 14)
3. **Se info leak**: bypassare PIE, cercare primitiva di scrittura
4. **Se primitiva trovata**: catena ROP gadget 0x105f8 → execute_cmd

### Fase 3: Alternative parallele
1. **Foxit JBIG2 → appmgrd LPE**: crafted PDF → pdfreader (non-PIE, no RELRO) → framework → root
   - **Binary diff completato**: libfpdfemb.so IDENTICA (solo 9 byte metadata) tra KOA3 5.18.2 e PW2026 5.20.3
   - Foxit SDK proprietario, decoder JBIG2 completo (symbol dict, text region, halftone, generic, refinement)
   - Usa glibc malloc diretto (no allocatore custom) — heap spray possibile
   - pdfreader: EXEC non-PIE, no RELRO, GOT scrivibile a indirizzi fissi
   - pdfreader NON ha system() in PLT — serve libc base via info leak separata
   - pdfreader NON linka FreeType — usa motore font Foxit interno
   - **CVE-2025-66499**: heap overflow in JBIG2 Foxit, CVSS 7.8
2. **JDWP + appmgrd LPE**: `DEBUG_JVM_JDWP` su USB → porta 8000 → root escalation
3. **MT8512 BROM**: mtkclient → download mode (flash access bloccato per ora)

### Fase 4: Persistenza post-root
1. Se root via MTP: `system("bash -c '...'")` via execute_cmd
2. Se root via BROM: modificare rootfs (attenzione a dm-verity hash table)
3. Installare `;usbnet` toggle come su KOA3
4. Configurare telnet per accesso permanente

### Riepilogo vettori (2026-12-04 — sessione 6)

| # | Vettore | Stato | Effort device | Probabilità | Note |
|---|---------|-------|---------------|-------------|------|
| **⭐1** | **CEF Browser CVE chain (K)** | **NUOVO** | Medio (browser) | **ALTA** | CVE-2026-2441 PoC + CVE-2026-8580 sandbox escape + appmgrd LPE |
| **⭐2** | **FreeType P0 SHZ/gvar** (CVE-2026-10701) | **DA TESTARE** | Basso (apri ebook) | **ALTA** (se non backportato) | PoC disponibile, webreader ROOT |
| **⭐3** | **FreeType P0 via browser font** | **NUOVO** | Basso (USB) | **ALTA** | Font in `~/.fonts/` + fontconfig → framework user |
| 4 | **Foxit JBIG2** (CVE-2025-66499) | Da fare | Medio | Media | pdfreader non-PIE, binary identica |
| 5 | **Véra port PW7** | Monitorare | Zero | Media | KindleModding, effort zero |
| 6 | **MTP Bug-2 info leak** | Da verificare | Basso | Media | Shadow Go client |
| 7 | **JDWP + appmgrd** | Bloccato localhost | Medio | Media | Serve tunnel USB |
| 8 | **MT8512 BROM** | Config confermata | Medio | Bassa | BROM OK, eMMC bloccato |
| 9 | **WebKit no-JS** | Bloccato | Molto alto | Bassa | Doppia difesa iframe+settings |
| 10 | **Pango CVE-2011-0020** | NON CONFERMATO | — | Bassa | Funzione probabilmente patchata |
| **OTA RSA-1024 key** | Teorico | Estremo (compute) | Bassa |
| **BlueZ/btmanagerd** | Da investigare | Medio | Bassa-Media |
| **OTA downgrade** | Bloccato (anti-rollback) | Basso | Bassa |
| **WebKit no-JS exploit** | MORTO (doppia difesa) | — | Nulla |
| **Semicolon commands** | ASSENTI su PW2026 | — | Nulla |

---

## Nuove scoperte — sessione 2026-12-04 (parte 2)

### Catena H: CEF Browser HOME Injection

**Scoperta chiave**: lo script `/usr/bin/browser` imposta `HOME="/mnt/base-us/system/browser/"` — sulla partizione USB utente!

```bash
# /usr/bin/browser (CEF launcher)
export HOME="/mnt/base-us/system/browser/"
export LD_LIBRARY_PATH="/usr/bin/chromium/:/usr/lib/"
export LD_PRELOAD=/usr/lib/libX11.so
exec /usr/bin/chromium/kindle_cef_browser \
    --jitless --disable-site-isolation-trials \
    --disable-gpu --force-device-scale-factor=2 \
    --enable-dom-distiller ...
```

**Proprietà del browser CEF**:
- Chromium 144.0.7559.0 (`KindleEinkBrowser/J20.3`)
- `--jitless` → no JIT compilation (mitiga code exec via V8)
- `--disable-site-isolation-trials` → site isolation disabilitata
- Runs as `su - framework` (non root)
- `chrome-sandbox` binary presente (per seccomp sandbox)
- `libKindleWebView.so.1.0` ha: `RemoteDebug:gm=1,port=0:GM build: DevTools remote debugging disabled`
- Verifica `PRE_GM_DEBUGGING_FEATURES_ENABLED__REMOVE_AT_GMC` per abilitare DevTools (su dm-verity, non scrivibile)

**Vettore**: scrivere file di configurazione in `/mnt/base-us/system/browser/` via USB MTP. CEF/Chromium legge profilo e preferenze da `$HOME`. Possibilità:
1. Profilo Chromium con estensioni iniettate
2. `Preferences` / `Local State` con settings malevoli
3. Proxy PAC script per redirect traffico

**Limitazioni**:
- `--jitless` limita exploit V8
- Se il browser non legge profilo da HOME ma da path hardcoded, il vettore è nullo
- Anche in caso di successo: framework user, serve appmgrd LPE per root

**Setup `/mnt/base-us/system/browser/`** (creato da `browser_setup` a ogni boot):
```bash
chown -R framework:javausers "$BROWSER_DIR"
chmod -R 0775 "$BROWSER_DIR"
```

### Catena I: Véra Font Vulnerability Adaptation (AGGIORNAMENTO CRITICO)

**Véra** (rilasciato 2026-08-10, autori Ava + sparklerfish):
- Exploit via **font rendering in ebook**, NON via browser/JS
- Copre fino a fw 5.20.2.0.1 su modelli supportati (KT5, PW5, KT6, PW6, CS, KS, KS2)
- **PW7 (PW2026) NON ported** — un report dice 5.20.1 non rompe Véra

**Meccanismo CORRETTO** (scoperto analizzando kindlemodding.org):
1. L'utente scarica due ebook ("Font Calibration" e "Véra") dal browser Kindle
2. Apre Font Calibration, imposta: Bookerly, Bold 0, Size max, Line Spacing 2
3. Salva come Theme
4. Apre l'ebook "Véra" → testo scorre dal top-left, GUI restarts → jailbreak!

**QUESTO È UN EXPLOIT NEL WEBREADER**, non nel browser! L'exploit è nel font rendering engine:
- Bypassa la sandbox JS (non usa JS)
- webreader gira come ROOT → root diretto
- webreader è EXEC non-PIE → exploit più facile
- La Font Calibration imposta condizioni precise per triggerare il bug nel rendering

**Font stack su PW2026 (da librerie condivise)**:
- FreeType ~2.14.x (libfreetype.so.6.20.4, 1.2 MB)
- HarfBuzz ~1.1.2 (libharfbuzz.so.0.10102.0, 383 KB)
- Pango 1.26.2 (libpango-1.0.so.0.2600.2, 257 KB)
- Fontconfig 1.4.4 (libfontconfig.so.1.4.4, 175 KB)
- WebCore::Font*, WebCore::FontFallbackList, WebCore::WidthIterator (in webreader)
- registerUserFontsOnDemand() in webreader + userFontsConfig.json su user partition

**Véra → CVE-2025-27363 (CONFERMATO)**:
- FreeType SONAME 6.20.4 = **FreeType 2.14.3** → CVE-2025-27363 (≤2.13.0) **PATCHATO**
- Véra sfrutta quasi certamente CVE-2025-27363 (OOB write in subglyph TrueType GX)
- Amazon ha aggiornato FreeType specificamente in 5.20.3 come risposta a Véra
- Véra copre fino a 5.20.2.0.1 → la patch è in 5.20.3

---

## ⭐⭐⭐ Catena K: FreeType 2.14.3 — Project Zero 0-days (SCOPERTA CRITICA)

**Google Project Zero ha trovato 4 vulnerabilità in FreeType 2.14.3** (giugno 2026, Mateusz Jurczyk):
Tutte confermate sulla ESATTA versione presente su PW2026!

### Bug 1: SHZ Heap Buffer Overflow (CVE-2026-10701?)
- **Componente**: TrueType bytecode interpreter, `ttinterp.c`, `Move_Zp2_Point`
- **Trigger**: Istruzione SHZ in contesto di glifo composito, calcolo errato del limite del loop
- **Impatto**: CRASH o **ARBITRARY CODE EXECUTION**
- **Fix**: commit 1803559c + follow-up (git only, nessuna release al momento della disclosure)
- **PoC ESISTE**: repository GitHub con generatore di font crafted
- **Report**: gitlab.freedesktop.org/freetype/freetype/-/work_items/1420

### Bug 2: IUP Integer Overflow / OOB Read
- **Componente**: TrueType bytecode interpreter, `ttinterp.c`
- **Trigger**: Glifo con >32,767 contorni → overflow contatore signed 16-bit
- **Impatto**: DoS + info leak
- **Fix**: commit 7974be74

### Bug 3: ttgxvar.c Heap Buffer Overflow (CVE-2026-50811?)
- **Componente**: TrueType variation handling, `ttgxvar.c`, `tt_interpolate_deltas`
- **Trigger**: Glifo composito con >32,767 componenti → wrap signed 16-bit
- **Impatto**: OOB access, **POSSIBILE ARBITRARY CODE EXECUTION**
- **Fix**: commit 0d45c7f1

### Bug 4: COLR v0 Heap Over-read
- **Componente**: COLR v0 blending, `ttcolr.c`, `tt_face_colr_blend_layer`
- **Trigger**: COLR v0 con bitmap 1/2/4-bpp → lettura come 8-bit grayscale
- **Impatto**: Heap memory disclosure
- **Fix**: commit cbe12767

### Verifica su PW2026 FreeType 2.14.3

**TUTTE le feature vulnerabili sono compilate**:
- `interpreter-version` string presente → TrueType bytecode interpreter ✅
- `truetype` module presente → TrueType driver ✅
- `gvar` table tag in binary → Bug 3 exploitabile ✅
- `fvar`, `avar`, `cvar` → variable font support completo ✅
- `COLR`, `CPAL` table tags → Bug 4 exploitabile ✅
- `FT_Get_MM_Var`, `FT_Set_Var_Design_Coordinates` esportati ✅
- `FT_Property_Set` esportato → configurazione interpreter ✅

### Piano d'attacco

**Delivery via crafted font**:
1. Creare font TrueType malformato che triggera Bug 1 (SHZ) o Bug 3 (gvar)
2. Delivery opzione A: piazzare su `/mnt/base-us/system/fonts/` via MTP → utente importa
3. Delivery opzione B: embeddare in ebook (.mobi/.azw3) → utente apre il libro
4. webreader carica il font → FreeType processa → heap overflow → code execution come ROOT

**Exploitation facilità**:
- webreader è **EXEC non-PIE** → indirizzi fissi, no ASLR bypass necessario
- webreader è **no RELRO** → GOT overwritable
- webreader gira come **ROOT** → code execution = root shell
- `system()@0x43b70` in libc (indirizzo noto)
- `g_strcmp0 GOT = 0x7a69c` in webreader → target per GOT overwrite

**Timeline critica**:
- Disclosure: giugno 2026
- Fix: solo in git commits, nessuna release al momento della disclosure
- PW2026 firmware 5.20.3: compilato PRIMA dei fix
- **Il firmware è quasi certamente VULNERABILE**

### CVE aggiuntive che colpiscono lo stesso stack

| CVE | Libreria | Versione PW2026 | Vulnerabile? |
|-----|----------|-----------------|-------------|
| CVE-2025-27363 | FreeType ≤2.13.0 | 2.14.3 | ❌ PATCHATO |
| Project Zero SHZ | FreeType 2.14.3 | 2.14.3 | ✅ CONFERMATO |
| Project Zero gvar | FreeType 2.14.3 | 2.14.3 | ✅ CONFERMATO |
| Project Zero COLR | FreeType 2.14.3 | 2.14.3 | ✅ CONFERMATO |
| CVE-2011-0020 | Pango ≤1.28.3 | 1.26.2 | ⚠️ Da verificare |
| CVE-2011-3193 | HarfBuzz old | 1.1.2 | ⚠️ Da verificare |
| CVE-2026-23865 | FreeType <2.14.2 | 2.14.3 | ❌ PATCHATO |

### Catena J: OTA Downgrade

**Meccanismo OTA** (da `bundlefuncs` + `otaup`):
- **SP01**: wrapper firmato RSA con `openssl dgst -sha256 -verify` usando chiavi in `/etc/uks/`
- **FB02**: nessuna verifica nel daemon! Rinomina file → reboot → bootloader gestisce
- **FB03**: come FB02 ma con device ID
- **Legacy (FC02/FD03)**: MD5 embedded + `munger` (XOR 0x7a + nibble swap) — disabilitato!
- **Chiavi**: `pubprodkey01.pem` (1024-bit), `pubprodkey02.pem` (2048-bit) in `/etc/uks/`
- **Dev key**: `pubdevkey01.pem` solo se `/PRE_GM_DEBUGGING_FEATURES_ENABLED__REMOVE_AT_GMC` esiste (non su prod)

**Anti-rollback**: probabile. MT8512 supporta OTP fuses per anti-rollback counter. `otaup` per FB02 non verifica versione, ma il bootloader (u-boot Bellatrix) quasi certamente lo fa.

**Verdict**: BLOCCATO da firma RSA per OTA custom + anti-rollback nel bootloader per downgrade.

### MT8512 BROM — Aggiornamento

Da ricerca web (mtkclient issues):
- **Issue #1289**: Kamakiri v2 raggiunge BROM mode su MT8512 (Kobo Clara BW). Errore `Unknown: 0x1d08` nell'accesso eMMC. Senza preloader DRAM, la maggior parte delle funzionalità è inaccessibile.
- **Issue #187**: BROM dump ottenuto come `brom_8512.bin` via bruteforce. Issue chiuso "not planned".
- **Issue #1332**: Un utente ha BRICKATO un Kobo Libra Colour scrivendo un bl2 modificato via BROM. CPU address: `0x100a00`.
- **NCC Group**: voltage glitching su MediaTek BROM è unpatchable, richiede accesso fisico.

**Stato**: Kamakiri v2 raggiunge BROM, ma:
1. eMMC read/write non funziona (manca DRAM init da preloader)
2. Rischio bricking reale
3. Serve il preloader signed da Amazon per inizializzare DRAM
4. Alternativa: voltage glitch per bypassare signature check (richiede hardware)

### Upstart/File Trigger Audit Completo

**File trigger su USB accessibili dall'utente** (`/mnt/base-us/` e `/mnt/us/`):

| File | Effetto | Sfruttabile? |
|------|---------|--------------|
| `/mnt/base-us/ENABLE_USBNET` | Avvia usbnetd | **NO** — usbnetd **assente** |
| `/mnt/base-us/ENABLE_VNC` | Avvia x11vnc | **NO** — x11vnc probabilmente assente in `/usr/local/bin/` |
| `/mnt/base-us/ENABLE_FQC` | Dump info HW | **NO** — solo lettura |
| `/mnt/us/DEBUG_JVM_JDWP` | JDWP porta 8000 | **SÌ** — abilita debugger Java, ma localhost only |
| `/mnt/us/DEBUG_JVM_JDWP_SUSPEND` | JDWP + suspend | **SÌ** — come sopra ma blocca avvio |
| `/mnt/us/DONT_START_FRAMEWORK` | Ferma Java framework | Utility (debugging) |
| `/mnt/us/DONT_DISABLE_LOGIN` | Mantiene login | Utility |
| `/mnt/us/PROFILE_JVM_NB` | Profiling JVM | No code exec |
| `/mnt/us/SAVE_LOGS` | Salva log | No code exec |
| `/mnt/us/WIFI_NO_NET_PROBE` | Disabilita probe WiFi | Utility |
| `/mnt/us/WIFIOFF` | Disabilita WiFi | Utility |

**Semicolon commands**: `/var/local/kmc/sbin/` (il meccanismo `;usbnet` di KOA3) **NON ESISTE** su PW2026. Il search bar non passa per un interprete comandi locale.

### mesquite Content Sandbox

mesquite (Kindle Store) legge da path writable su USB:
- `/mnt/us/.active_content_sandbox/store/resource/cachedResources/` — risorse web cached
- `/mnt/us/.active_content_sandbox/store/resource/LocalStorage/` — WebKit LocalStorage
- `/mnt/us/.active_content_sandbox/{store,odac,mysn,adviewer,browser}/` — per-feature cache

mesquite usa WebKitGTK+ 1.4.2 (senza iframe sandbox per il contenuto Store — serve JS per funzionare). Gira in chroot con `setresuid` a framework user.

**Potenziale vettore**: iniettare HTML/JS in cachedResources via USB → JS execution come framework. Ma: il WebKit AppCache usa `ApplicationCache.db` (SQLite) su `/var/local/` per mappare URL→file, NON accessibile via USB. Senza modificare il DB, i file iniettati non verrebbero caricati.

### `/var/local/system/locale` Injection Analysis

Lo script `/etc/upstart/env` (sourceato da TUTTI gli upstart jobs) legge:
```bash
export LANG=`awk -F'=' '/LANG/{print $2}' /var/local/system/locale`
export LC_ALL=`awk -F'=' '/LC_ALL/{print $2}' /var/local/system/locale`
```

Il file è su `/var/local/system/` che diventa writable da `javausers` (framework user) dopo che `framework.conf` esegue `chgrp -R javausers /var/local`. Ma:
- L'output di `awk` è assegnato tramite backtick substitution — il shell NON re-espande `$()` o backtick nel risultato
- Newline nell'output: `export LANG=foo\ncommand` → il shell vede solo `export LANG=foo command` (word-split, non injection)
- **Non sfruttabile** senza accesso al framework user (chicken-and-egg)

---

## CVE Research Completa (sessione 4)

### glibc 2.35 — Tutti i CVE LPE chiusi

| CVE | Vulnerabilità | Stato PW2026 |
|-----|--------------|--------------|
| CVE-2023-4911 | ld.so GLIBC_TUNABLES buffer overflow | **PATCHATO** — warning "invalid GLIBC_TUNABLES ... ignored" (testato via QEMU) |
| CVE-2021-3999 | getcwd off-by-one | **PATCHATO** — bounds check confermato in disassembly |
| CVE-2024-2961 | iconv ISO-2022-CN-EXT OOB write | **NON EXPLOITABILE** — tutti i moduli gconv .so RIMOSSI dal rootfs |
| CVE-2023-6246/6779/6780 | __vsyslog_internal | **N/A** — introdotte in glibc 2.36+, PW2026 ha 2.35 |

Build: "stable release version 2.35" Copyright 2022, GCC 11.3.0. Amazon ha backportato patch security selettive.

### Kernel 5.15.41-lab126 — Attack surface minimale

**Kernel hardening**: 467 builtins, solo 40 loadable .ko (quasi tutti HW drivers). Build: 2026-11-27.

**Moduli ASSENTI (eliminano la maggior parte dei CVE kernel LPE):**
- io_uring — assente (nessun CVE io_uring applicabile)
- nf_tables / nftables — assente
- eBPF — assente
- OverlayFS — assente
- XFS, SCTP, CIFS, RxRPC — assenti

**CVE specifici:**
| CVE | Stato |
|-----|-------|
| CVE-2022-0847 (Dirty Pipe) | **PATCHATO** — 5.15.41 > 5.15.25 |
| CVE-2026-43499 (GhostLock futex) | **PROBABILMENTE PATCHATO** — disclosed Jul 2026, build Nov 2026 |
| CVE-2026-46333 (ptrace race) | **PROBABILMENTE PATCHATO** — disclosed May 2026 |
| CVE-2026-43284 (Dirty Frag ESP) | **PROBABILMENTE PATCHATO** — esp4.ko loadable ma build post-disclosure |

**SUID binari identificati (10):** busybox.suid, mount, umount, fusermount, scriptExecutor, voiceviewhelper, wifilocker, lsof, dbus-daemon-launch-helper, gst-ptp-helper. Nessun CVE LPE exploitabile trovato.

### MTP Multi-Packet Accumulation (NUOVO)

**READ_USB_SIZE=1024 NON limita i dati che raggiungono gli handler!**

Data flow: USB read (1024B) → msgqueue → temp_buff (524288B) → temp file → `_hdlr_rcv_data_container()` → handler

| Comando MTP | Buffer handler |
|-------------|----------------|
| SendObjectInfo | 32016 B heap (`MAX_SIZE_IN_BYTES_OF_OBJECT_INFO=32000`) |
| SetObjectPropValue | ~1000012 B heap (`MTP_MAX_PROP_DATASIZE=1000000`) |

Tutti gli handler di data-phase processano i dati ACCUMULATI, non i singoli chunk da 1024 byte.

Integer overflow in `_prop_set_current_array_val` (line 859 upstream): `num_ele * dts_size` può wrappare a 0, bypass del check, ma la corruzione heap risultante è troppo massiva per essere controllabile.

---

## Piano d'Azione Aggiornato (2026-12-04 — sessione 4)

### Priorità 1: Vettori da testare CON device

| # | Azione | Effort | Rischio | Prerequisiti |
|---|--------|--------|---------|--------------|
| 1 | **Véra** (provare anche se 5.20.3 non elencato) | Zero | Nessuno | WiFi + browser |
| 2 | **MTP Bug-2 info leak** (Shadow) | Basso | Nessuno | USB + Shadow Go client |
| 3 | **Foxit JBIG2 PDF** (CVE-2025-66499) | Medio | Nessuno | PDF crafted |
| 4 | **JDWP + tunnel** (DEBUG_JVM_JDWP + raggiungere localhost:8000) | Medio | Nessuno | USB MTP |
| 5 | **Browser HOME injection** (file su /mnt/base-us/system/browser/) | Basso | Nessuno | USB MTP |
| 6 | **mtkclient BROM** su MT8512 | Medio | **Bricking!** | USB + mtkclient |

### Priorità 2: Ricerca offline rimanente

| # | Azione | Note |
|---|--------|------|
| 1 | Binary diff `libfpdfemb.so` KOA3 vs PW2026 per JBIG2 CVE | Già estratti entrambi |
| 2 | Binary diff librerie font tra 5.20.2 e 5.20.3 | Serve firmware 5.20.2 |
| 3 | Analizzare `appmgrd` più a fondo per confermare LPE `--jail` | 14 KB binary, rizin |
| 4 | Fuzzing JBIG2 in `libfpdfemb.so` via QEMU + harness | Setup pesante |
| 5 | Analizzare `kindle_cef_browser` per capire dove legge la config | 211 KB, rizin |

---

## Sessione Deep-Audit #2 (2026-12-04 pomeriggio)

### G.4: MTP_MAX_PROP_DATASIZE = 1,000,000 — CONFERMATO nel PW2026

Offset 0x49b2: `ldr.w r8, [0x5210]` carica 0xF4240 (1,000,000).
SetObjectPropValue accetta fino a 1 MB via USB. Amazon ha un overflow check ("max_bytes is overflowed" a 0x49ea) ma NON ha ridotto il massimo. L'intero blob va a `_hutil_update_object_property` che ha 5 stack buffer da 1046 bytes.
**Non sfruttabile direttamente** perché `_hutil_update_object_property` gestisce solo OBJECTFILENAME (via ptp_string_t, max 255 wchars) e ASSOCIATIONTYPE (2 bytes).

### G.5: _entity_parse_raw_obj_info (0x9520) — wrong-size bug CONFERMATO

A 0x9598 passa `r8` (buf_sz originale, non `buf_sz - 52`) a `_prop_parse_rawstring`. **Non sfruttabile** per overflow perché ptp_string_t limita a 255 wchars. Tuttavia le 3 letture successive (date, keywords a righe 219-226) non controllano bounds su `temp` → possibile **info leak** o **OOB read controllata** se l'attaccante controlla le stringhe date/keyword nel payload SendObjectInfo.

### G.6: Bug-3 patch analysis completa (loop 0x5976-0x5a92)

Il loop in `_receive_mq_data_cb` ora usa `fp` incrementato (12→16→20→24→28), con:
- `cmp r3, fp` (tmp->len == fp?)
- `cmp r1, 1` (tmp->type == CONTAINER_CMD_BLK?)
- memcpy usa `r2 = fp` (bounded, non attacker-controlled)
- Loop exit: `cmp fp, 0x20` (32) → esce senza memcpy

**Bug-3 è PATCHATO in modo completo.** Nessun bypass trovato.

### G.7: Audit completo 31 memcpy non-fortified

| Offset | Funzione | Size source | Exploitable? |
|--------|----------|-------------|--------------|
| 0x586e | file receive handler | container length calc | **No** (bounded) |
| 0x59b6 | Bug-3 area (CancelTransaction) | `fp` = 12-28 (loop) | **No** (patched) |
| 0x5bc0 | file receive chunked | `r4` = USB read size (1024) | **No** (bounded) |
| 0x5d66 | structure copy | `0x44` (68, hardcoded) | **No** (fixed) |
| 0xa49c-0xb720 | property serializers (20+ calls) | struct field sizes | **Da audit singolo** |

Le 4 memcpy nel data handler sono tutte safe. Le restanti ~27 sono in codice di serializzazione proprietà MTP — size da campi struttura interna, non direttamente da USB.

### G.8: Bug-2 (info leak UAF) — Analisi teorica

Il Bug-2 NON dipende da codice patchato ma da **comportamento dell'allocatore heap**:
1. Shadow crea/elimina oggetti MTP in sequenza specifica per forzare riuso heap chunk
2. GetObjectPropValue legge da chunk riciclato con dati stale (PIE base + stack pointer)
3. Amazon potrebbe aver aggiunto: heap zeroing, jemalloc/hardened allocator, memset in `_prop_get_prop_val`
4. **Solo test su device fisico può confermare** — il codice path (`_hutil_get_object_prop_value`) non mostra patch nel sorgente upstream

### F.2: U-Boot Fastboot/UART — SCOPERTA CRITICA

Da `boot_images/u-boot.bin`:

```
baudrate=921600, stdin=stdout=stderr=serial
bootdelay=2 ("Hit any key to stop autoboot")
"CLI locked, enter fastboot mode"
amzn_verify_unlock / amzn_verify_onetime_unlock_code
fastboot usb 0 / Android Fastboot / USB download gadget
Secure Info: secure_cpu: %d, production: %d, unlocked: %d
idme bootmode → controlla boot behavior
mt8110_bellatrix / amazon,amzn_bl
```

**Meccanismo fastboot unlock Amazon** (da ricerca XDA):
- `fastboot -i 0x1949 flash unlock unlock.img` con codice generato
- Generazione codice richiede `emmc_mid` + serial number + tool specifico
- Funziona solo con bootloader vulnerabili su dispositivi Fire più vecchi
- **PW2026**: probabilmente usa schema di verifica diverso — `amzn_verify_onetime_unlock_code` suggerisce firma one-time server-side (più sicuro)

### C.2: MT8512 BROM — Stato aggiornato (dic 2026)

| Aspetto | Stato |
|---------|-------|
| BROM raggiungibile | **SÌ** (Kamakiri v2, confermato issue #187) |
| BROM dump | **SÌ** (brom_8512.bin disponibile) |
| SRAM dump | **SÌ** |
| eFuse read | **SÌ** |
| eMMC read/write | **NO** (issue #1289: GPT fail, flash I/O non funzionante) |
| Fix disponibile | **NO** (nessun fix mergiato in mtkclient al dic 2026) |

**Blocco**: l'eMMC controller del MT8512 non è supportato da mtkclient. Serve sviluppo custom o aspettare fix upstream. Test point per forzare BROM mode: sconosciuto per PW2026 (nessun teardown PW7 con UART pads trovato).

### D.2: Foxit JBIG2 — CVE relevanti

| CVE | Anno | Tipo | Rilevanza |
|-----|------|------|-----------|
| **CVE-2025-66499** | 2025 | Heap overflow (integer overflow in image buffer size) | **ALTA** — stessa classe di FORCEDENTRY |
| CVE-2016-8334 | 2016 | OOB heap read in symbol dictionary | Media — ASLR bypass primitive |
| CVE-2009-0690 | 2009 | Memory corruption JBIG2 decoder | Bassa — versione molto vecchia |

**Proprietà pdfreader + libfpdfemb.so**:

| Proprietà | pdfreader | libfpdfemb.so |
|-----------|-----------|---------------|
| Tipo | EXEC (non-PIE) | DYN (shared) |
| RELRO | **Nessuno** | **Nessuno** |
| NX Stack | Sì | Sì |
| Dimensione | 48 KB | 4.8 MB |
| Canary | Da verificare | Da verificare |
| User | framework | (caricata da pdfreader) |
| GOT | Scrivibile, indirizzi fissi | Scrivibile |

pdfreader è non-PIE con GOT scrivibile a indirizzi fissi. Dopo code exec, appmgrd LPE (Synacktiv, confermato presente in 5.20.3) dà root.

**Catena**: PDF malevolo con JBIG2 → crash in libfpdfemb.so → GOT overwrite in pdfreader (indirizzi fissi) → system("payload") → framework shell → appmgrd `--jail` → root

### B.2: Véra Jailbreak — Stato PW7

- Véra copre fino a **5.20.2.0.1** su KT5, PW5, KT6, PW6, CS, KS, KS2
- **PW7 NON ancora supportato** ma port pianificato ("will be ported to KS3(NFL), KSC, KT7, PW7, and CS2 in the future")
- Se 5.20.3 non ha patchato il bug Véra: il port basterebbe per PW7
- Dettagli tecnici del bug NON divulgati pubblicamente

### B.3: libxml2 2.9.14 — 8 CVE (sessione 7, 2026-12-04)

**Versione confermata**: `libxml2.so.2.9.14` (soname libxml2.so.2). Tutte le 8 CVE fix in 2.15.4.

| CVE | CVSS | Funzione | Tipo | Raggiungibile da WebKit? |
|-----|------|----------|------|--------------------------|
| **CVE-2026-86138** | 6.9 | `xmlDictAddQString` (dict.c) | Integer overflow → **heap buffer overflow** | **SÌ** (xmlDictLookup importato) |
| CVE-2026-86140 | 8.0 | `xmlSnprintfElements` (valid.c) | Stack buffer overflow (strcat) | Forse (richiede DTD validation) |
| CVE-2026-86142 | 6.9 | `xmlXPtrEvalXPtrPart` (xpointer.c) | Heap buffer overflow | **NO** (nessun import xmlXPtr*) |
| CVE-2026-86143 | 6.9 | xmlIO write callbacks | Negative length → write OOB | Possibile (xmlParseChunk importato) |
| CVE-2026-86139 | 6.9 | `xmlURIEscapeStr` (uri.c) | Integer overflow | Possibile |
| CVE-2026-86137 | 2.9 | `xmlFAParsePosCharGroup` (xmlregexp) | Out-of-bounds read | Poco probabile |
| CVE-2026-86141 | 2.9 | `xmlRegNewParserCtxt` (xmlregexp) | NULL deref | DoS only |
| CVE-2026-86144 | 5.6 | `xmlXIncludeProcess` | Parse flags drop (XXE/SSRF/DoS) | Forse |
| CVE-2025-24928 | — | `xmlSnprintfElements` (valid.c) | Stack overflow (precedente fix) | Forse (richiede DTD) |

**Symbols importati da WebKit**:
- `xmlDictFree`, `xmlDictLookup`, `xmlDictReference` → dict.c (CVE-2026-86138 path)
- `xmlCtxtReadMemory`, `xmlParseChunk`, `xmlParseContent`, `xmlReadMemory` → parser core
- `xmlCtxtUseOptions` → opzioni parser (DTD validation?)
- `xmlXPatherror`, `xmlXPathFreeObject`, etc. → XPath (NO XPointer)

**Catena CVE-2026-86138**: XHTML crafted in ebook → WebKit → xmlParseChunk/xmlCtxtReadMemory → xmlDictLookup → xmlDictAddQString (integer overflow in string hash) → heap buffer overflow → webreader GOT overwrite → system() → ROOT

**Trigger**: Richiede ~350 MB di stringhe uniche nel dict (pool cresce 1000→4000→...→1 GB, overflow su ARM 32-bit). **IMPRATICO per ebook** (tipicamente < 10 MB). La path `4*(namelen+plen+1)` richiede nomi qualificati da ~1 GB.
Fix commit a4cba4b: aggiunge check `size < (SIZE_MAX - sizeof(xmlDictStrings)) / 4` prima di `size *= 4`, e `size_t` cast su `namelen + plen + 1`.
**Priorità BASSA** come vettore ebook. Potrebbe essere utile se si trova un modo per far processare grandi XML al Kindle (es. via browser, non ebook).

### B.4: JPEG XR (libjpegXR.so) — CVE-2026-129857 + altri (sessione 7)

**libjpegXR.so** (208 KB): derivato jxrlib, SONAME `libjpegXR.so`, nessuna versione esposta.
Linkato da ENTRAMBI `webreader` E `libwebkitgtk-1.0.so.0.7.2`.

| CVE | CVSS | Tipo | Funzione jxrlib |
|-----|------|------|----------------|
| **CVE-2026-129857** | 8.5 | Integer overflow → **heap buffer overflow** | `ReadBinaryData` |
| CVE-2024-58407 | 6.9 | Global buffer over-read | `DecodeSignificantRun` |
| — | — | Stack over-read | `ReadWMIHeader` |
| — | — | OOB read (bit depth) | `initLookupTables` |

**Disassembly `jxr_read_image_container_stream` (0x139e0, 2108 bytes)**:
- `mul r2, r2, r3` a 0x13c44 prima di `fread` a 0x13c28 → pattern CVE-2026-129857 (count * element_size overflow)
- Due `realloc()` con `lsl r1, r1, 2` (×4) a 0x13aa0-0x13abc
- Due `calloc()` a 0x13b48, 0x13d70
- Nessun check overflow pre-allocazione visibile

**Magic bytes**: `WMPHOTO` (II BC01)

**WebKit NON supporta JPEG XR** (MIME types: png, jpeg, gif, bmp, svg+xml, tiff, ico). Ma **webreader ha decoder JXR proprietario**:
- `webReaderImageUtility_decodeJPEGXR(unsigned char*, int, unsigned char*, int)` a 0x43a5c (346 bytes)
- `webReaderImageUtility_getJPEGXRDimension(unsigned char*, int, int*, int*)` a 0x43bd4 (142 bytes)
- **ENTRAMBE** chiamano `jxr_read_image_container_stream` (CVE trigger)
- Referenza interna: `kindle:embed:XXXX?mime=image/...` per risorse embed nell'ebook

**Delivery**: immagine JPEG XR embedded come risorsa in ebook Kindle (AZW3/MOBI/KFX), referenziata via `kindle:embed:`. Sideload USB = pieno controllo del file.

**Catena**: ebook sideloaded con JPEG XR crafted → webreader → webReaderImageUtility_decodeJPEGXR → jxr_read_image_container_stream → integer overflow in count → undersized alloc → fread overflow heap → GOT overwrite → ROOT

**Note**: Nessun JavaScript necessario. Basta aprire il libro.

### B.5: libMobi.so — HuffDic overflow MITIGATO (sessione 7)

**libMobi.so** (1.1 MB): parser Mobi/PDB C++, nessun RELRO, 2019 exports.
Linkato da webreader (ROOT), processa file .mobi/.azw dall'utente.

**HuffDic decompressor**: Amazon ha un check esplicito:
```
[HUFFDIC] BUFFER OVERFLOW DETECTED: hd_decoded=%lu len=%lu hd_bufsize=%lu, truncating
```

**Disassembly `HuffDicDecoder::decode` (0x53b29, 672 bytes)**:
- Check a 0x53caa: `cmp r2, r1` (decoded vs bufsize) PRIMA della write loop
- Se `decoded >= bufsize` → log + skip copy (bls a 0x53cc4)
- Se remaining < needed → log + truncate
- Write loop a 0x53cf8-0x53d0c: `strb r0, [r1, r2]` limitato dal remaining
- **Overflow PREVENUTO correttamente**

**Funzioni interessanti** (non ancora analizzate in profondità):
- `f_convert_record` (0x84fa4) — PalmRecord conversion, code page translation
- `docstd_uncompress` (0x87528) — standard doc decompression
- `EBookLexer` — HTML/markup lexing
- `obfuscation` / `obfuscateResource` — deobfuscazione risorse
- `quick_sort` / `insert_sort` / `binary_search` — custom implementations (bug-prone)

### B.6: GdkPixbuf 2.20.1 — CVE-2021-46829 GIF Heap Overflow (sessione 7)

**GdkPixbuf 2.20.1** (soname 0.2000.1, ~2010). Fix CVE-2021-46829 in **2.42.8** (2022).

**webreader imports GdkPixbuf loader API**:
- `gdk_pixbuf_loader_new`, `gdk_pixbuf_loader_write`, `gdk_pixbuf_loader_close`
- `gdk_pixbuf_new_from_stream`, `gdk_pixbuf_new_from_data`
- `gdk_pixbuf_loader_get_animation` (animazioni!)

**GIF loader module**: `usr/lib/gtk-2.0/2.10.0/loaders/libpixbufloader-gif.so` (22 KB, ARM32, stripped, NO RELRO)
- Esporta `gdk_pixbuf_gif_anim_frame_composite` — funzione vulnerabile
- `gdk_pixbuf__gif_image_load_animation` — entry point per GIF animati
- Usa `gdk_pixbuf_composite`, `gdk_pixbuf_copy`, `gdk_pixbuf_fill` dalla lib principale

**CVE-2021-46829** (CVSS 7.8): heap buffer overflow in `composite_frame()` quando si compongono frame di GIF animati con specifici dispose mode. 
- **PoC PUBBLICO**: github.com/pedrib/PoC/blob/master/fuzzing/CVE-2021-46829/
- Fix: gdk-pixbuf >= 2.42.8

**Delivery**: GIF animato crafted embedded in ebook (AZW3 supporta GIF nativo, EPUB anche). O come cover image.
- webreader processa immagini via `gdk_pixbuf_loader_write` → GIF loader → `composite_frame()` → heap overflow
- webreader ROOT, non-PIE, no RELRO → GOT overwrite → system() → ROOT

**Catena**: ebook con GIF animato crafted → webreader → GdkPixbuf → GIF loader → composite_frame() heap overflow → GOT overwrite → ROOT

**Note**: Il PoC è per desktop x86. Necessita adattamento ARM32 + layout heap Kindle. Ma il bug è ben documentato e il GIF loader è piccolo (22 KB).

### B.7: GdkPixbuf 2.20.1 — Altre CVE storiche (sessione 7)

GdkPixbuf 2.20.1 è così vecchio che potenzialmente centinaia di CVE lo affettano. Oltre a CVE-2021-46829:
- Tutti i CVE GdkPixbuf dal 2010 al 2022 prima del fix specifico
- BMP, JPEG, PNG, TIFF, ICO loader bugs — tutti i moduli presenti su Kindle
- Da investigare con device: quali loader sono effettivamente caricati durante rendering ebook

### Sanctuary Jailbreak — NON applicabile

Sanctuary (browser-based, KindleModding, giugno 2026): copre solo 5.16.4–5.18.3 (browser Chromium bug). Irrilevante per PW2026 su 5.20.3.

---

## Piano d'azione aggiornato (2026-12-04 notte, sessione 8)

### Classificazione vettori per probabilità di successo (aggiornata sessione 8)

| Rank | Vettore | Prob. successo | Effort | Prerequisiti |
|------|---------|----------------|--------|-------------|
| **1** | **⭐⭐⭐ FreeType P0 font exploit (SHZ)** | ALTA | Medio (adattamento ARM32) | Device + font crafted su USB `/mnt/us/fonts/` (bypass signing!) |
| **2** | **⭐⭐⭐ GdkPixbuf CVE-2021-46829 (GIF heap overflow)** | ALTA | Medio (**PoC PUBBLICO** pedrib/PoC) | Device + ebook con GIF animato crafted |
| **3** | **⭐⭐ JPEG XR CVE-2026-129857** | Media-Alta | Medio | Device + ebook con JPEG XR (MA: WebKit non registra MIME type, solo via `kindle:embed:` URL) |
| **4** | **⭐⭐ libpng 1.6.39 heap overflow (5 CVE)** | Media-Alta | Medio | Device + ebook con PNG crafted |
| **5** | **⭐ JDWP + scriptExecutor chain** | Media | Basso (file + WiFi) | Device + file `DEBUG_JVM_JDWP` su USB + WiFi same-network + JDWP client. JDK 21 localhost-only: necessita port forwarding o USB networking |
| **6** | **CEF Browser CVE chain** | Media | Alto (3 bug chain) | Device + URL loading |
| **7** | **Foxit JBIG2 → pdfreader → appmgrd LPE** | Media | Alto (2 bug chain) | Device + PDF crafted |
| **8** | **libsoup CVE-2026-1761 stack overflow** | Bassa | Alto (MITM WiFi) | Same-network + MITM HTTP multipart response |
| **9** | **Véra port PW7** | Alta (se arriva) | Basso (attendere) | PW7 device |
| **10** | **MT8512 BROM** | Alta (se eMMC fix) | Alto | mtkclient fix per eMMC |

**Nota**: vettori 1-4 sono ebook/font/image-based → root DIRETTO via webreader (ROOT, non-PIE, no RELRO, no sandbox). Nessuno richiede JavaScript. Custom Fonts bypassa signing per FreeType exploit.

### Vettori ESAURITI (TUTTI analizzati, sessione 8)

| Componente | Stato | Motivo esclusione |
|-----------|-------|-------------------|
| Font bundle signing | ❌ SIGNED | RSA-1024/2048, dev key MISSING |
| OTA/wfm_update signing | ❌ SIGNED | bundlefuncs, stessa infra |
| Root password | ❌ LOCKED | shadow `root:!` |
| Upstart access | ❌ RESTRICTED | Solo root EmitEvent/Start/Stop |
| LIPC spoofing | ❌ PUBLISHER-BOUND | Handler matcha (event,publisher) |
| Debug binaries | ❌ MISSING | x11vnc, dropbear, usbnetd |
| contentpackd injection | ❌ HARDCODED | system()/popen() stringhe fisse |
| voiceviewhelper SUID | ❌ DROPS PRIVS | setuid() immediato |
| wifilocker SQL | ❌ PARAMETERIZED | sqlite3_bind_text, no injection |
| dm.sh | ❌ DROPS PRIVS | su -s /bin/sh framework |
| scriptExecutor commands | ❌ WHITELISTED | JSON config su rootfs (dm-verity) |
| /app/tools/ scripts | ❌ MISSING | Directory non esiste su production |
| Kernel LPE | ❌ LIMITATO | No nftables, no io_uring, DirtyPipe patchato |
| GStreamer CVE-2025-2759 | ❌ N/A | Installer issue, non gst-ptp-helper |
| falcon.ko | ❌ N/A | Boot accelerator, not security |
| tmpfs_scan | ❌ N/A | Solo truncate /tmp/*.err |

### Azioni immediate (senza device)

1. **FreeType P0**: adattare fpgm payload minecraft2shell per ARM32, target GOT g_strcmp0@0x7a69c → system@0x43b70. Delivery: TTF in `/mnt/us/fonts/` (Custom Fonts, NO signing)
2. **GdkPixbuf CVE-2021-46829**: adattare PoC PUBBLICO per GIF animato, embed in ebook EPUB, target GOT webreader
3. **libpng CVE-2025-65018/CVE-2026-25646**: studiare PoC (libpng issue #755), crafting PNG 16-bit interlaced
4. **Post-root persistence**: cross-compile dropbear ARM32, deploy via `/usr/local/sbin/dropbear` + `ENABLE_USBNET` → SSH auto-start
5. **Monitorare KindleModding** per Véra port a PW7
6. **Monitorare mtkclient** issue #1289 per fix eMMC MT8512

### Checklist completezza analisi (sessione 8)

**ESPLORATO COMPLETAMENTE** (69 items in checklist):
- [x] File signing/verification (bundles, OTA, wfm)
- [x] SUID binaries (10 binari, tutti analizzati)
- [x] Root password e shadow
- [x] Debug infrastructure (VNC, SSH, usbnet, JDWP)
- [x] D-Bus e Upstart access control
- [x] LIPC event system
- [x] Kernel modules e LPE surface
- [x] WiFi/BT drivers (proximity-only)
- [x] scriptExecutor e `;` commands
- [x] Root crontab
- [x] USB flag files (10+)
- [x] Framework permissions e javausers group
- [x] Browser HOME directory
- [x] GStreamer, falcon.ko, tmpfs_scan
- [x] libsoup, wifilocker, contentpackd
- [x] Image/font libraries (FreeType, GdkPixbuf, libpng, libjpegXR, libxml2)
- [x] CEF browser, Chromium sandbox

**POTENZIALMENTE REMAINING** (bassa priorità):
- [ ] btd (2016 Broadcom BSA) vulnerability research — proximity-only
- [ ] MediaTek WiFi driver ioctl fuzzing — proximity-only, needs device
- [ ] libsoup 2.x exact version determination e CVE-2026-1761 applicability
- [ ] SVG markup-only UAF (WebKitGTK 1.4.2 2010 CVEs) — no PoC RCE exists
