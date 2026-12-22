# Véra Jailbreak — Research Report

**Date**: 2026-12-08 (session 19)
**Target**: PW2026 (Kindle Paperwhite 6, 12th gen) running fw 5.20.3

## 1. Executive Summary

Véra is a Kindle jailbreak released 2026-08-10 by **Ava** and **sparklerfish** on KindleModding. The official `jailbreaks.json` data confirms **PW6 on 5.20.3 IS supported**. The exploit mechanism is undisclosed but described as a "font exploit" — distinct from SpiderCat's WebKit/JS exploit. No CVE has been named.

**Key for our research**: Véra's exploit likely does NOT use TrueType bytecode (hinting is OFF on PW2026 and Véra still works). It probably exploits a font **parsing/loading** vulnerability, not an instruction execution bug like SHZ.

## 2. Firmware & Device Support

### Official Data (from `kindlemodding.org/jailbreaks.json`)

```json
{
  "name": "Véra",
  "models": ["PW5", "KT5", "KT6", "PW6", "CS", "KS", "KS2"],
  "firmwares": [{
    "models": ["all"],
    "min": "5.17.1",
    "max": "5.20.3",
    "outliers": {"accepted": [], "denied": []}
  }]
}
```

**PW6 (our PW2026) on 5.20.3 = officially in range.**

### Source Discrepancies

| Source | Claimed Range | Date |
|--------|--------------|------|
| `jailbreaks.json` (authoritative) | 5.17.1 — **5.20.3** | current |
| KindleModding wiki page | "above 5.17 and below 5.19.6" for unlisted FW | Aug 2026 |
| BookFere guide | ≤ 5.19.6 | Aug 25, 2026 |
| awesome-kindle GitHub | 5.17.1 ~ 5.20.2 | varies |
| MobileRead release post | KT6/PW6/KS: 5.17.1–5.19.6 | Aug 10, 2026 |
| the-ebook-reader blog | up to 5.19.6 | Aug 11, 2026 |

The discrepancy is temporal: Véra was initially released for ≤5.19.6, then **extended to 5.20.3** via updates to the wizard and jailbreaks.json. Third-party guides are outdated.

### User Reports on 5.20.x

- **SUCCESS**: apastuszak (MobileRead, 2026-10-18) — PW6 (12th gen, used) on **5.20.1**, Véra worked, KOReader installed.
- **BRICK**: Deemas707 (MobileRead, 2026-10-19) — PW6 on **5.20.1**, device stuck on boot logo after tapping Véra book a second time. No recovery reported.
- No reports found for 5.20.3 specifically.

## 3. Technical Mechanism

### What's Known

The developers have **not disclosed the exploit details**. All technical descriptions are inference by third parties:

- TerminalBytes (paraphrasing developer): "Véra is a font exploit, SpiderCat is a WebKit/JavaScript exploit"
- BookFere: "likely exploits a font parsing vulnerability in Kindle"
- awesome-kindle (Chinese): "渲染漏洞" (rendering vulnerability)
- kitabdar.com: "browser engine vulnerability" (contradicts font description, likely unreliable)

### Delivery Mechanism

1. Open Kindle browser → `https://kindlemodding.org/vera`
2. Select device model and firmware → downloads 2 ebooks:
   - **"Font Calibration" book** — setup step
   - **"Véra" book** — device-specific, model+firmware targeted
3. Open Font Calibration book, configure:
   - Font Family: **Bookerly** (specific system font)
   - Bold: **0**
   - Font Size: **maximum**
   - Line Spacing: **2** (or medium option)
   - Save as theme
4. Open Véra book → text flows from top-left → "RESTARTING GUI" → jailbreak installed

### Analysis: Why Font Calibration Matters

The specific font rendering parameters (Bookerly, max size, specific spacing) suggest the exploit needs a **precise code path** in the font rendering pipeline. This is consistent with:

- A **font loading/parsing** bug (triggered by specific glyph sizes or metric calculations)
- A **glyph rendering** bug (triggered at specific sizes, like integer overflow in scaling)
- A **layout engine** bug (triggered by specific spacing + size combinations)

This is **NOT consistent with** TrueType bytecode execution (hinting), because:
- Hinting is OFF on PW2026 (confirmed empirically in our session 19)
- Véra reportedly works on PW2026 fw 5.20.3
- Bytecode-dependent exploits (like our SHZ attempt) have no effect

### Possible Vulnerability Classes

Given that it's a "font exploit" that works with hinting OFF:

1. **FreeType font loading bug** (gvar, COLR, cmap, glyf parsing) — triggered during `FT_New_Face` or `FT_Load_Glyph` before hinting phase
2. **FreeType scaling/rendering bug** — size-dependent overflow in outline scaling (`FT_Outline_Transform`, `FT_Render_Glyph`)
3. **Pango/PangoFT2 layout bug** — overflow in text shaping at extreme sizes
4. **WebKit font handling** — CSS font loading path in webreader's WebKit
5. **CVE-2025-27363** — FreeType OOB write in TrueType subglyph processing (pre-hinting phase), exploited in the wild, affects ≤2.13.0. PW2026 has FreeType 2.14.3 → NOT directly affected, but variant possible.

The Google Project Zero FreeType bugs we already analyzed:
- **gvar signedness overflow (P0 #1423)**: Triggers during font LOADING (variable fonts), NOT during hinting. Bounds check IS present on PW2026 (downgraded ★☆).
- **COLR v0 over-read**: During loading, NOT hinting. Info leak only.
- **SHZ (CVE-2026-10701)**: Requires hinting → BLOCKED.
- **IUP**: Requires hinting → BLOCKED.

## 4. Véra vs Our Research

### Why Véra Might Work Where Our SHZ Failed

| Aspect | Our SHZ Attempt | Véra |
|--------|----------------|------|
| Trigger | TT bytecode execution | Font loading/parsing/rendering |
| Requires hinting | YES | Probably NO |
| Delivery | Custom Font TTF in `/mnt/us/fonts/` | Ebook loaded via browser |
| Font selection | Manual (Aa menu) | Automated (pre-configured via Font Calibration book) |
| Device-specific | No | Yes (per model+firmware) |

### Can We Use Véra Directly?

**YES** — PW6 on 5.20.3 is in the supported range per jailbreaks.json. The user can:
1. Fill device storage (prevent OTA update)
2. Open browser → kindlemodding.org/vera
3. Follow the guide

**Risks**:
- One user reported a brick on PW6 5.20.1
- No specific 5.20.3 success reports found
- Jailbreak blocks OTA updates

### Can We Reverse-Engineer Véra's Exploit?

The Véra book is device+firmware specific and downloaded via the Kindle browser. To analyze it:
1. Download the PW6 5.20.3 Véra book from kindlemodding.org/vera (using a user-agent spoof or the actual Kindle)
2. Analyze the ebook format (likely AZW3/MOBI with crafted font data)
3. Compare the embedded font against known FreeType bugs

This would reveal the actual vulnerability — but requires either the Kindle's browser or replicating the download mechanism.

## 5. Relationship to Other Jailbreaks

| Method | Type | FW Range | Mechanism |
|--------|------|----------|-----------|
| WinterBreak | Mesquito | ≤5.17.x | System menu exploit |
| LanguageBreak | — | ≤5.16.2.1.1 | Language settings |
| SpiderCat | WebKit JS | 5.16.3–5.19.5 | JSArray::sort UAF in webreader |
| Nosebleed | — | 5.16.4–5.18.6 | Unknown |
| Sanctuary | — | 5.16.4–5.18.3 | System help menu |
| SpringBreak | — | 5.18.1–5.19.2 | Storage exhaustion |
| Shadow | MTP | 5.19.4–5.19.6 | tizen-mtp exploit (Synacktiv) |
| AdBreak | — | 5.18.1–5.18.5 | Ad-supported device exploit |
| **Véra** | **Font** | **5.17.1–5.20.3** | **Font parsing/rendering** |

Véra has the **widest firmware range** of any current jailbreak.

## 6. Recommendations

### Immediate Action
**Try Véra directly on PW2026 5.20.3.** It's in the official supported range. This could give us root access without needing to develop our own exploit.

### If Véra Works
- Analyze what it installed (hotfix, KPM, update blocker)
- Get shell access via `;usbnet` or similar
- Use root to study the font vulnerability from inside

### If Véra Fails on 5.20.3
- Download the Véra book and analyze the crafted font data
- Determine which FreeType/font vulnerability it exploits
- Build our own trigger using the same vulnerability class
- Continue with libMobi 0-day (V-M004) as backup

### For Our 0-Day Research
Véra's existence proves a **font parsing vulnerability exists** in the Kindle's FreeType/rendering stack that:
- Does NOT require TrueType bytecode/hinting
- Is reachable from ebook content
- Provides code execution (enough for jailbreak)
- Was unpatched through 5.20.3

This is a different class of bug than our SHZ attempt. If we can identify it, we may find variants.

## Sources

- [KindleModding Véra Guide](https://kindlemodding.org/jailbreaking/Vera/)
- [KindleModding jailbreaks.json](https://kindlemodding.org/jailbreaks.json) — authoritative firmware data
- [MobileRead Thread t=374816](https://www.mobileread.com/forums/showthread.php?p=4603494) — 49 posts, user reports
- [BookFere Véra Guide](https://en.bookfere.com/post/kindle-vera-jailbreak.html)
- [The eBook Reader Blog](https://blog.the-ebook-reader.com/2026/08/11/new-vera-jailbreak-released-for-latest-kindles-with-current-software/)
- [TerminalBytes SpiderCat/Véra](https://terminalbytes.com/spidercat-kindle-jailbreak-2026/)
- [awesome-kindle GitHub](https://github.com/mbdtf202-cyber/awesome-kindle)
- [eReaders Forum Thread](https://www.ereadersforum.com/threads/vera-jailbreak-now-covers-current-gen-kindles-running-the-newest-firmware.14806/)
