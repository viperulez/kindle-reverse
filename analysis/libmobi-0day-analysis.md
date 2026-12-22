# libMobi.so.1.0 — 0-day Vulnerability Analysis

**Target**: libMobi.so.1.0 (1,147,064 bytes)
**Device**: PW2026 (Kindle Paperwhite 2026, fw 5.20.3, MT8512 ARM32)
**Path**: `/usr/lib/libMobi.so.1.0`
**Consumer**: `webreader` (non-PIE, NO RELRO, runs as **ROOT**)
**Extracted to**: `firmware/PW2026-5.20.3/extracted/libMobi.so.1.0`

## 1. Binary Properties

| Property | Value | Security Impact |
|----------|-------|-----------------|
| Architecture | ARM32 (EABI5) | 32-bit arithmetic → integer overflow easier |
| Stripped | Yes | No symbol info for debugging |
| RELRO | **NONE** | GOT writable at known offsets |
| BIND_NOW | **NONE** | Lazy binding → PLT overwrite viable |
| Stack (GNU_STACK) | RW (no exec) | NX on stack |
| Stack canaries | Partial (212/2775 functions) | Many critical functions UNPROTECTED |
| Exported functions | 2,668 | Large attack surface |
| Imported functions | 107 | Standard libc + C++ |

**Key dangerous imports**: `strcpy`, `strncpy`, `memcpy`, `memmove`, `strdup`, `new[]`, `free`

## 2. Class Hierarchy (Reconstructed)

```
StrDescriptor          — Custom string class (refcounted, COW)
  layout: [0]=start_offset  [4]=length  [8]=impl_ptr
  impl:   [0]=refcount  [4]=flag  [8]=data_ptr  [12]=capacity

CombStorageSV          — Dynamic array (block-based)
  CombStorage<T>       — Typed specialization (XmlNode, StrDescriptor, etc.)

XmlParser              — Custom XML parser (NOT libexpat/libxml2)
  260 PLT calls in parse(), 4338 bytes, character-by-character

HTMLEBookLexer         — HTML entity handling (&#NNN;, &amp;, etc.)
HuffDicDecoder         — Huffman dictionary decompression (MOBI-specific)
EBookPDB               — PDB record management + decompression
MobiFile               — KF8/MOBI8 file format parsing
```

## 3. Vulnerability Findings

### V-M001: StrDescriptor::concat Integer Overflow (★★★)

**Location**: 0x4eb0e (concat(StrDescriptor const&)), 0x4eb98 (concat(unsigned char const*, unsigned long))

**Mechanism**:
```
concat(StrDescriptor const& other):
  0x4eb08: ldr r3, [r0, #4]       // r3 = this->length
  0x4eb0a: ldr r1, [r2, #4]       // r1 = other.length  
  0x4eb0e: add r1, r3             // r1 = this->length + other.length  ← OVERFLOW
  0x4eb10: blx insure_allocatable(r1)   // allocates for wrapped value
  ...
  0x4eb1a: blx memcpy(dst + old_len, src, other.length)  // copies REAL size
```

**Overflow condition**: `this->length + other.length > 0xFFFFFFFF`
If `this->length = 0xFFFFFFF0` and `other.length = 0x20`:
- Sum wraps to `0x10` → `insure_allocatable(0x10)` allocates 16-byte buffer
- `memcpy` copies `0x20` bytes → 16 bytes heap overflow

**Stack canary**: NONE
**Reachability**: StrDescriptor::concat is called by 13+ call sites across the library. The XML parser uses String (which wraps StrDescriptor) for text accumulation. Entity expansion in HTMLEBookLexer calls concat_numeric_entity → concat(unsigned char const*, unsigned long).

**Practical exploitation challenge**: Requires the StrDescriptor to already hold ~4GB of data for the wrap. On a 32-bit ARM device with ~2GB address space, this is not directly reachable via a single string. However, see V-M002 for the allocator-level bypass.

### V-M002: StrDescriptor::insure_allocatable Integer Overflow (★★★)

**Location**: 0x4ea40

**Mechanism**:
```
insure_allocatable(unsigned long size):
  0x4ea38: ldr r1, [r4, #0]       // r1 = this->start_offset (field0)
  0x4ea3a: ...
  0x4ea3c: ldr r3, [r5, #12]      // r3 = impl->capacity
  0x4ea3e: add r3, r1             // <scratch, checking existing buf>
  0x4ea40: add r3, r1             // r3 = field0 + size  ← OVERFLOW CHECK
  0x4ea42: cmp r3, r2             // compare against capacity
  0x4ea44: bcs skip_realloc       // if capacity >= wrapped sum → NO realloc
```

**Key insight**: The check `field0 + size` can wrap to a small value that fits within the existing buffer capacity. Then subsequent writes (memcpy in concat/insert) use the ORIGINAL un-wrapped sizes.

**This is the CORE bug**: Even if concat's own `length + append_length` doesn't overflow, insure_allocatable's `field0 + size` might, because `field0` (start_offset) can be non-zero in substring/slice scenarios.

**Stack canary**: NONE

### V-M003: StrDescriptor::insert Double Overflow (★★)

**Location**: 0x4ec32, 0x4ec44

**Mechanism**:
```
insert(unsigned char const* data, unsigned long insert_len, unsigned long position):
  0x4ec2e: ldr r3, [r0, #4]       // r3 = this->length
  0x4ec32: add r1, r3             // r1 = length + insert_len  ← OVERFLOW #1
  0x4ec34: blx insure_allocatable(r1)
  ...
  0x4ec44: add r2, r1             // r2 = insert_len + position  ← OVERFLOW #2
  // memmove + memcpy with potentially wrong sizes
```

Two independent overflow points make this more exploitable — if one doesn't trigger, the other might.

**Stack canary**: NONE

### V-M004: CombStorageSV::extends_to Multiplication Overflow (★★)

**Location**: 0x4deb6

**Mechanism**:
```
extends_to(unsigned long target_size):
  0x4de90: ldr r3, [r0, #...]     // r3 = growth_factor
  0x4de94: add r1, r3             // r1 = target_size + growth_factor
  ...
  0x4deb4: ldr r3, [r0, #...]     // r3 = element_size
  0x4deb6: muls r0, r3            // r0 = block_capacity * element_size  ← MUL OVERFLOW
  0x4deb8: blx _Znaj              // new[](wrapped_small_value)
```

If `block_capacity * element_size` wraps to small value, tiny allocation for "large" block → heap overflow on subsequent element writes.

**Stack canary**: NONE
**Consumer**: CombStorage<XmlNode>, CombStorage<StrDescriptor> — arrays grown during XML parsing

### V-M005: HuffDic Overflow Detection — Incomplete (★)

**Location**: 0x53cba (syslog call in HuffDicDecoder::decode)

**Mechanism**: The decoder has an explicit overflow check:
```
"[HUFFDIC] BUFFER OVERFLOW DETECTED: hd_decoded=%lu len=%lu hd_bufsize=%lu, truncating"
```

The check at 0x53ca6-0x53cb4 compares decoded size against buffer remaining:
```
  0x53ca6: ldrd r1, r2, [r8, #4]  // r1 = hd_bufsize, r2 = hd_decoded
  0x53caa: cmp r2, r1             // if decoded >= bufsize
  0x53cac: bcs overflow_path      // → syslog + truncate
  0x53cae: subs r0, r1, r2        // remaining = bufsize - decoded  
  0x53cb0: cmp r0, r3             // if remaining < needed
  0x53cb2: bcs overflow_path      // → syslog + truncate
```

The check appears correct — it truncates rather than overflowing. However, the **truncation itself** (at 0x53cc8) adjusts pointers and continues decoding, which could lead to inconsistent state if the byte at 0x53d0a (`strb r0, [r1, r2]`) uses indices that weren't properly reset.

**Rating**: Low — developers aware of risk, check appears functional. Would need deeper analysis of the truncation recovery path.

### V-M006: handleFontResource Unvalidated Decompressed Size (★)

**Location**: 0x6de58-0x6de6c (in MobiFile::handleFontResource)

**Mechanism**: Reads decompressed size from `TFontRecordHeader[4]` via `f_swaplong`, passes directly to `zlibuncompress2` which calls `new[](size)` then `uncompress()`.

**Analysis**: The allocation size comes from the file format header. However, `uncompress()` internally tracks destLen and returns Z_BUF_ERROR if the output is larger than allocated. If the size field is **too small**, uncompress fails and the buffer is freed. If **too large**, it allocates more than needed but doesn't overflow. The real risk would be if the allocated buffer pointer is reused after a failure without checking the return code, but the code at 0x6de70 does check (`cbz r0, cleanup`).

**Rating**: Low — appears to handle errors correctly. Memory exhaustion via huge allocation is the only viable impact.

## 4. Attack Surface Analysis

### Input Vectors

| Vector | Format | Parser Function | Runs As |
|--------|--------|-----------------|---------|
| Sideloaded MOBI/AZW3 | PDB + MOBI8 | EBookPDB::get_buffer → HuffDic/DocStd | ROOT (webreader) |
| Embedded fonts | TrueType in MOBI8 | handleFontResource → zlibuncompress2 | ROOT (webreader) |
| Book HTML content | Custom XML/HTML | XmlParser::parse → StrDescriptor ops | ROOT (webreader) |
| HTML entities | &#NNN; / &name; | HTMLEBookLexer::concat_numeric_entity | ROOT (webreader) |
| PDB records | Palm Database | PalmRecord → decompress | ROOT (webreader) |

### Exploitation Path (Theoretical)

1. **Trigger**: Craft a MOBI/AZW3 ebook with specific content that causes StrDescriptor concatenation to overflow
2. **Corrupt**: Heap metadata or adjacent objects via overflow
3. **Control**: Overwrite GOT entry in webreader (non-PIE, NO RELRO → known addresses)
4. **Execute**: Redirect to `system("/bin/sh")` at libc 0x43b70

### Key Challenge: Reaching Overflow Conditions

The main challenge for V-M001/V-M002 is that reaching `length + append_length > 0xFFFFFFFF` requires either:
- (a) A string already near 4GB — impractical on 32-bit ARM
- (b) A corrupted StrDescriptor with `length` field set to a large value — requires a prior memory corruption
- (c) A chain: V-M004 (CombStorage mul overflow) corrupts heap → modifies StrDescriptor.length → V-M001 triggers

For V-M002, the `start_offset` (field0) can be non-zero in substring operations. If XML parsing creates substrings that preserve large start_offset values, the `field0 + size` overflow becomes reachable with smaller values.

For V-M004, the multiplication overflow `block_capacity * element_size` is more practical:
- If `element_size = sizeof(XmlNode)` and deeply nested XML causes `block_capacity` to be large enough that `block_capacity * element_size` wraps, the allocation is tiny for a large block
- Requires specific element_size values to get a useful wrap point

## 5. Comparison with Known Vulnerabilities

libMobi.so is Amazon's **proprietary** library — no public CVEs exist. This is NOT the open-source libmobi project. No upstream source code is available.

The integer overflow patterns found (V-M001 through V-M004) are classic CWE-190 (Integer Overflow) leading to CWE-122 (Heap Buffer Overflow). The absence of:
- RELRO protection
- Stack canaries on allocator functions  
- 64-bit safe arithmetic in critical paths

...suggests this library was not developed with modern security practices.

## 6. Recommendations for Next Steps

### Highest Priority (Device Testing Required)

1. **CombStorageSV::extends_to (V-M004)**: Craft a MOBI with deeply nested XML to trigger multiplication overflow in CombStorage growth. This is the most practical path because:
   - Doesn't require 4GB strings
   - Multiplication overflow wraps more easily than addition
   - XmlParser calls CombStorage<XmlNode>::operator[] 13 times in parse(), each potentially growing the array

2. **StrDescriptor::insert (V-M003)**: If we can control both `insert_len` and `position` through the MOBI format, the double overflow gives two chances for a small allocation + large write.

### Medium Priority (Needs More Analysis)

3. **XmlParser entity expansion**: Chain many entity references (e.g., `&amp;` × N) to build large strings, testing if length tracking overflows at scale.

4. **HuffDic truncation recovery**: Deeper analysis of the post-truncation state to see if inconsistency is exploitable.

### Lower Priority

5. **Font decompression**: While the size is file-controlled, uncompress() internal safety limits the impact.
6. **DocStd decompression** (at 0x87529): Similar structure to HuffDic, needs own analysis.

## 7. Tool Environment

Analysis performed with:
- `arm-linux-gnueabihf-objdump` (cross-disassembly)
- `readelf` (ELF structure)
- `r2` (rizin, cross-references)
- `strings` (data extraction)
- `c++filt` (C++ demangling)

All work is static analysis on extracted binary — no device connection was used.
