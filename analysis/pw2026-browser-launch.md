# PW2026 Browser Launch Analysis — Sessione 17

Estratto da `/usr/bin/browser` nel rootfs.img via debugfs.

## Script `/usr/bin/browser` (completo)

```bash
#!/bin/bash

if [[ "$(whoami)" = "root" ]]; then
    exec su - framework /usr/bin/browser
fi

lipc-set-prop -s "com.lab126.chromebar" "activityIndicator" \
    "{\"activityIndicator\":{\"clientId\":\"com.lab126.browser\",\"action\":\"start\",\"text\":\"\",\"timeout\":30000}}"

export HOME="/mnt/base-us/system/browser/"
export DBUS_SYSTEM_BUS_ADDRESS=unix:path=/var/run/dbus/system_bus_socket
export LD_LIBRARY_PATH="/usr/bin/chromium/:/usr/lib/"
export LD_PRELOAD=/usr/lib/libX11.so

dd if=/usr/bin/chromium/libcef.so of=/dev/null bs=8M 2>/dev/null

exec /usr/bin/chromium/kindle_cef_browser \
    --max-allowed-shortcuts=20 \
    --disable-smooth-scrolling \
    --skia-resource-cache-limit-mb=64 \
    --disable-gpu \
    --in-process-gpu \
    --disable-gpu-compositing \
    --force-device-scale-factor=2 \
    --user-agent="Mozilla/5.0 (Linux; Android 12; en-us) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/144.0.7559.0 Mobile" \
    --override-user-agent \
    --enable-low-end-device-mode \
    --enable-low-res-tiling \
    --disable-site-isolation-trials \
    --js-flags="--jitless" \
    --enable-dom-distiller \
    --enable-distillability-service \
    --force-gpu-mem-available-mb=64
```

## Security-Relevant Flags

| Flag | Significato | Impatto sicurezza |
|------|------------|-------------------|
| `--js-flags="--jitless"` | V8 JIT compiler OFF | V8 JIT CVE mitigati (CORRETTO: doppio dash) |
| (assenza di `--no-sandbox`) | Chrome sandbox ON | Richiede sandbox escape |
| `--disable-site-isolation-trials` | Riduce isolamento processi | Facilita renderer->browser exploit |
| `--in-process-gpu` | GPU nel processo principale | Riduce surface ma single-process GPU |
| `su - framework` | Drop privileges a framework | Browser NON root |

## Confronto con PW5 (Synacktiv Shadow, fw 5.18.x)

| Aspetto | PW5 (5.18.x) | PW2026 (5.20.3) |
|---------|-------------|-----------------|
| `--jitless` | `"jitless"` (SBAGLIATO, JIT ON) | `"--jitless"` (CORRETTO, JIT OFF) |
| `--no-sandbox` | PRESENTE (sandbox OFF) | ASSENTE (sandbox ON) |
| Chroot | Sì, con appreg.db rw | Sì, con appreg.db **RO** |
| User | root (dentro chroot) | framework (drop privileges) |
| LPE via appreg.db | Funziona | NON funziona (mount RO) |

## Chroot Configuration (`/etc/upstart/functions`)

```bash
chroot_mount() {
    mount -o bind /var/local /chroot/var/local || true
    mount -o ro,bind /var/local/appreg.db /chroot/var/local/appreg.db || true
    mount -o bind /mnt/us /chroot/mnt/us || true
    # ...
}
```

`/var/local` è rw nel chroot, ma appreg.db viene sovrapposto come read-only.

## Chromium Version

- Binary: `kindle_cef_browser` (212 KB, da chromium.sqsh)
- User-Agent: Chrome/144.0.7559.0
- Version file: `KindleEinkBrowser/J20.3`, `1.0.423.0`
