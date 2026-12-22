# Kindle Reverse Engineering

Reverse engineering and vulnerability research on Kindle firmware. The Véra jailbreak exploit has been fully decoded, with independent generation tools for custom payloads.

**Devices**: KOA3 (Oasis 3, fw 5.18.2.1.1, i.MX7) and PW2026 (Paperwhite 2026, fw 5.20.3, MT8512).

## Véra Exploit — Mechanism

The Véra exploit (by Ava/sparklerfish, August 2026) targets Amazon's custom FreeType build in the Kindle's webreader process:

1. **Stage 0 — GOT overwrite**: An AZW3 ebook with an embedded TrueType font contains 231 bytes of prep bytecode. This runs in FreeType's function-pointer bytecode interpreter — legacy code from pre-2015 that Amazon kept **without bounds checks** on WS/RS/WCVTP/RCVT opcodes. The bytecode writes `system()` to the `strcmp` GOT entry in libfreetype.
2. **Trigger**: When FreeType calls `strcmp(font_name, "PMN Caecilia LT")`, the hijacked GOT redirects to `system("/bin/sh -c 'sh /mnt/us/s.sh;#...'")`, running as uid=9000.
3. **Stage 2 — Privesc**: Command injection via the `vibrancyMode` dynconf listener in awesome WM (Lua `io.popen()` without sanitization) escalates to root.

**Core vulnerability**: Amazon forked FreeType keeping the function-pointer bytecode interpreter (`Instruct_Dispatch[256]`) that upstream removed in 2015 (FreeType 2.6.0), and **stripped the `BOUNDSL` bounds checks** that even the original upstream 2.5.5 had. The WS handler at `freetype+0x9DBB4` executes `storage_data[index] = value` without validating the index — arbitrary write-what-where.

**ASLR bypass**: webreader is non-PIE (ELF Type: EXEC) → GOT at fixed addresses. The bytecode reads `malloc()` from webreader's GOT, subtracts a known delta to compute `system()`. It then chains through `cairo GOT → FT_Load_Glyph → ft_base → GOT[strcmp]`. All address computation uses 7 firmware-specific constants hardcoded in the bytecode.

## Tools

| Tool | Function |
|------|----------|
| `exploits/vera/gen_exploit_font.py "cmd"` | Generate a TTF font that executes a custom shell command |
| `exploits/vera/gen_exploit_azw3.py "cmd"` | Generate a complete AZW3 ebook with the exploit font embedded |
| `exploits/vera/gen_fc04_bundle.py "cmd"` | Generate a custom RSA-signed FC04 firmware bundle for `otaup -r` |

All three are tested end-to-end on PW2026 fw 5.20.3.

## Firmware Verification Chain

PW2026 firmware update verification uses 3 independent RSA key sets:

| Key Set | Location | Update Path | Bypassable from root? |
|---------|----------|-------------|----------------------|
| otaup keys | `/etc/uks/` (filesystem) | FC04 (script-based) | Yes — tmpfs mount |
| u-boot FIT keys | DTB (flash) | Kernel/DTB signature | No |
| recovery-util keys | Hardcoded in binary | FB03 (fullbin) | No |

The FC04 script-based update path is the viable one: its RSA keys live on the filesystem and can be replaced via tmpfs mount from a root shell. Bundle format: SP01 wrapper containing FC04 header + munger-obfuscated payload (XOR 0x7a + nibble swap).

## Structure

```
exploits/vera/
├── gen_exploit_font.py        # TTF generator with custom command
├── gen_exploit_azw3.py        # AZW3 generator with embedded exploit font
├── gen_fc04_bundle.py         # FC04 firmware bundle generator
├── vera-font.ttf              # Donor font (Monocraft + prep bytecode)
├── pw6-5.20.3-jb.azw3        # AZW3 template for generator
├── fontcal.azw3               # Font Calibration book (deployed on device)
├── jailbreak.azw3             # Exploit book "JAILBREAK" (deployed on device)
├── privesc.sh                 # Original Véra privesc script
├── jb.sh                      # Original jailbreak bootstrap
├── fc04_keys/pubkey.pem       # RSA public key for FC04 signing
└── hooks/                     # ARM32 tracing tools for GOT debugging
    ├── got_hwwatch.c          # HW watchpoint tracer (ptrace)
    ├── got_monitor.c          # /proc/PID/mem GOT poller
    ├── ft_got_poll.c          # GOT polling via LD_PRELOAD
    ├── ft_got_trap.c          # mprotect + SIGSEGV trap
    └── DEPLOY.md              # Deployment guide

analysis/
├── firmware-pw2026-internals.md   # Boot chain, CEF browser, TEE, KOA3 comparison
├── firmware-koa3-internals.md     # KOA3 rootfs, binaries, Ghidra analysis
├── pw2026-root-attack-surface.md  # 77-vector attack surface checklist
├── vera-jailbreak-research.md     # Véra reverse engineering notes
├── spidercat-internals.md         # SpiderCat exploit chain (WebKit UAF)
├── webreader-ghidra-analysis.txt  # Full Ghidra decompilation of webreader
├── dedrm-tools-internals.md       # 12 DRM schemes, KFX pipeline
├── kfx-dedrm-internals.md         # DeDRM plugin architecture
├── libmobi-0day-analysis.md       # Integer overflows in libMobi allocator
└── pw2026-browser-launch.md       # CEF browser launch analysis

exploits/firmware-upgrade-mechanism.md  # Detailed update mechanism analysis

scripts/
├── kindle-usbnet-connect.sh       # USB networking setup
├── process-kfx.py                 # KFX processing for DeDRM
└── calibre-kfx-cleaner/           # KFX file cleanup

kpm-packages/kterm-extract/        # Extracted kterm scripts (reference)
```

## Files NOT in Repo

| Directory | Size | Reason |
|-----------|------|--------|
| `firmware/` | 3.6 GB | Amazon firmware images (copyrighted) |
| `repos/` | 107 MB | Cloned upstream repos (re-clonable) |
| `secrets/` | 56 KB | Credentials, serial numbers, device DRM keys |

## Prerequisites

- **Firmware**: PW2026 5.20.3 rootfs extracted (for static analysis)
- **Cross-compiler**: `arm-linux-gnueabihf-gcc` (for ARM32 hook tools)
- **Python 3.10+**: for exploit generators
- **Jailbroken Kindle**: for on-device testing (Véra jailbreak via kindlemodding.org)
