# DeDRM_tools — Analisi Tecnica Completa

**Repo**: `repos/DeDRM_tools/` (Satsuoni fork)
**Versioni**: DeDRM_plugin 10.0.35, Obok_plugin 10.0.9
**Linguaggio**: Python 3 puro — nessuna compilazione necessaria
**Build**: `make_release.py` produce `DeDRM_plugin.zip` e `Obok_plugin.zip` per Calibre
**Test**: pytest con `_PluginFlatFinder` meta-path finder per replicare il loader ZIP di Calibre
**Piattaforme**: Linux, macOS, Windows

---

## Indice

1. [Panoramica Architetturale](#1-panoramica-architetturale)
2. [Schemi DRM Supportati](#2-schemi-drm-supportati)
3. [Flusso Specifico Kindle (MOBI/AZW/AZW3)](#3-flusso-specifico-kindle)
4. [Sorgenti di Chiavi](#4-sorgenti-di-chiavi)
5. [Gestione KFX](#5-gestione-kfx)
6. [Parsing dei Formati File](#6-parsing-dei-formati-file)
7. [Plugin Obok (Kobo)](#7-plugin-obok)
8. [Other_Tools](#8-other_tools)
9. [Infrastruttura di Test](#9-infrastruttura-di-test)
10. [Riepilogo Crittografico](#10-riepilogo-crittografico)

---

## 1. Panoramica Architetturale

### Struttura Top-Level

Tre componenti principali:

- **`DeDRM_plugin/`** — plugin Calibre principale (FileTypePlugin), versione 10.0.35
- **`Obok_plugin/`** — plugin separato per DRM Kobo (InterfaceActionBase), versione 10.0.9
- **`Other_Tools/`** — strumenti standalone: Frida key extractors, script shell per Kindle jailbroken, helper B&N, patch Android

### Il Plugin DeDRM: Classe Principale

Cuore: `DeDRM_plugin/__init__.py`, classe `DeDRM(FileTypePlugin)`:

- **`supported_platforms`**: Linux, macOS, Windows
- **`file_types`**: epub, pdf, pdb, prc, mobi, pobi, azw, azw1, azw3, azw4, azw8, azw9, tpz, kfx, kfx-zip
- **`on_import = True`**, **`on_preprocess = True`**, **`priority = 600`**

Quando Calibre importa un libro, `run(path_to_ebook)` determina il tipo e smista:

```
Estensioni Kindle (prc, mobi, pobi, azw, azw1-9, tpz, kfx, kfx-zip)
  oppure SQLite container (magic bytes)
    → KindleMobiDecrypt()

pdb → eReaderDecrypt()
pdf → PDFDecrypt()
epub → ePubDecrypt()
```

Detection container SQLite: `utilities.py` → `is_relational_container()` controlla primi 16 byte = `b'SQLite format 3\x00'`.

### Moduli per Ruolo

| Modulo | Ruolo |
|--------|-------|
| `__init__.py` | Dispatcher principale, auto-discovery chiavi |
| `config.py` | GUI configurazione Qt, import/export chiavi |
| `prefs.py` | Persistenza preferenze (`dedrm.json`) |
| `mobidedrm.py` | Decriptazione MOBI/AZW (PC1 cipher) |
| `k4mobidedrm.py` | Orchestratore Kindle: format detection + dispatch |
| `kgenpids.py` | Generatore PID da serial/database |
| `kindlepid.py` | PID da serial number (CRC32-based) |
| `kindlekey.py` | Estrazione chiavi Kindle for PC/Mac (.kinf) |
| `androidkindlekey.py` | Estrazione chiavi Kindle for Android |
| `kfxdedrm.py` | Decriptazione KFX (voucher + DRMION) |
| `ion.py` | Parser formato binario Amazon Ion |
| `kfxtables.py` | Tabelle white-box AES per KFX |
| `kfx_stages/` | Pipeline derivazione chiavi KFX moderna |
| `ineptepub.py` | Decriptazione EPUB Adobe ADEPT |
| `ineptpdf.py` | Decriptazione PDF Adobe/Standard |
| `adobekey.py` | Estrazione chiavi ADE (DPAPI su Windows) |
| `erdr2pml.py` | Decriptazione eReader PDB (DES-ECB) |
| `lcpdedrm.py` | Readium LCP (rimosso per DMCA) |
| `topazextract.py` | Formato Amazon Topaz |
| `alfcrypto.py` | Primitive crittografiche (PC1, Topaz cipher, AES-CBC, PBKDF2) |
| `aescbc.py` | Implementazione AES-CBC pure-Python |
| `epubfontdecrypt.py` | Deobfuscazione font EPUB |
| `epubwatermark.py` | Rimozione watermark EPUB |

### Flusso Preferenze

`DeDRM_Prefs` in `prefs.py` wrappa `JSONConfig` di Calibre (o reimplementazione standalone in `standalone/jsonconfig.py`). File JSON: `plugins/dedrm.json`. Chiavi principali:

- `kindlekeys`: dict (nome → JSON k4i) — chiavi Kindle desktop
- `androidkeys`: dict (nome → lista seriali) — chiavi Android
- `serials`: lista — serial number Kindle eInk
- `pids`: lista — PID Mobipocket
- `adeptkeys`: dict (nome → DER hex) — chiavi RSA Adobe
- `bandnkeys`: dict (nome → base64) — PassHash B&N
- `ereaderkeys`: dict (nome → hex) — chiavi eReader
- `lcp_passphrases`: lista — passphrase LCP
- `adobe_pdf_passphrases`: lista — password PDF

---

## 2. Schemi DRM Supportati

### Tabella Riepilogativa

| Schema DRM | Formati File | Cifrari | Sorgente Chiave |
|------------|-------------|---------|-----------------|
| **Kindle Mobipocket** | mobi, azw, prc, azw1 | Pukall Cipher 1 (PC1) | Serial, PID, k4i database |
| **Kindle KF8** | azw3, azw8 | PC1 (stesso di MOBI) | Serial, PID, k4i database |
| **Kindle KFX** | kfx, kfx-zip, SQLite | AES-128-CBC (pagine) + AES-256-CBC (voucher) + HMAC-SHA256 | Serial + account secret, k4i database |
| **Kindle Topaz** | tpz | Topaz stream cipher custom | PID |
| **Adobe ADEPT** | epub, pdf | RSA PKCS#1v1.5 + AES-128-CBC | Chiave RSA privata da ADE |
| **Adobe Hardened** (RMSDK≥10) | epub, pdf | AES-128-CBC (KEK) + RSA | Stessa + SHA-256 KEK derivata |
| **B&N / ignoble** | epub | AES-128-CBC (IV=0) | SHA-1(nome+CC#) |
| **B&N PassHash** | epub | AES-128-CBC | SHA-1(fingerprint + secret) |
| **eReader** | pdb | DES-ECB | CRC32(nome) + CRC32(CC#) |
| **PDF Standard** (V1-V4) | pdf | RC4 o AES-128-CBC | MD5 da password |
| **PDF Standard** (V5/R6) | pdf | AES-256-CBC | SHA-256/384/512 iterativo |
| **Adobe.APS** (Onleihe) | pdf | AES-256-CBC + AES-128-CBC | Chiave principale hardcoded |
| **Readium LCP** | epub | *(rimosso per DMCA)* | Passphrase utente |
| **Kobo** (Obok) | epub | AES-ECB (doppio layer) | SHA-256(hash_key + MAC + userid) |

### Differenze tra Schemi

**Kindle**: Lo schema più complesso. MOBI/AZW usano PC1 (stream cipher proprietario), chiave nel "DRM cookie" del file, protetta dal PID. KFX moderno → AES-128-CBC per contenuti + pipeline derivazione chiavi con white-box AES, obfuscation tables, derivazione HMAC-SHA256 multi-stadio.

**Adobe ADEPT**: Schema PKI. La chiave del libro è cifrata con la chiave pubblica dell'utente ADE; serve la chiave privata RSA per decifrarla. RMSDK 10+ aggiunge KEK derivata da UUID.

**B&N**: Due varianti. "ignoble" classica: SHA-1(nome + ultimi 8 cifre CC) → AES-CBC. "PassHash": segreto `'9ca588496a1bc4394553d9e018d70b9e'` + fingerprint dispositivo.

**eReader**: Lo schema più semplice. DES-ECB con chiave da CRC32 del nome + CRC32 delle ultime 8 cifre CC.

---

## 3. Flusso Specifico Kindle (MOBI/AZW/AZW3)

### 3.1 Entry Point: `k4mobidedrm.GetDecryptedBook()`

Dispatcher in `k4mobidedrm.py`:

1. **Rileva formato** dai primi 16 byte:
   - `\xeaDRMION\xee` → KFX DRMION (errore: serve l'archivio zip)
   - `TPZ` → Topaz → `topazextract.TopazBook`
   - `PK\x03\x04` (ZIP) → KFX zip → `kfxdedrm.KFXZipBook`
   - `SQLite format 3\x00` → KFX container → `kfxdedrm.KFXContainerBook`
   - Altrimenti → MOBI → `mobidedrm.MobiBook`

2. **Raccoglie seriali** da backup Android (`androidkindlekey.get_serials()`)
3. **Genera PID** via `kgenpids.getPidList()`
4. **Chiama** `mb.processBook(totalpids)`

### 3.2 Parsing Header MOBI (`mobidedrm.MobiBook.__init__`)

MOBI/AZW è un database PDB (Palm Database):

1. **Header PDB**: magic a offset 0x3C = `BOOKMOBI` o `TEXtREAd`
2. **Section table**: `num_sections` a offset 76-78 (uint16 BE), poi 8 byte per sezione
3. **Record 0** (MOBI header):
   - `compression` (0x0), `records` (0x8), `mobi_length` (0x14-0x18)
   - `mobi_codepage` (0x1C-0x20), `mobi_version` (0x68-0x6C)
   - `extra_data_flags` (0xF2-0xF4): flag trailing data
   - `crypto_type` (0x0C): 0=nessuno, 1=tipo 1, 2=Mobipocket standard

4. **EXTH header** (flag 0x40 a offset 0x80):
   - Record tipo-lunghezza-valore
   - **Record 209**: metadati per derivazione PID (token data)
   - Il plugin patcha: 401 (clipping limit → 100%), 404 (abilita TTS), 405 (rimuove flag noleggio), 406 (azzera data noleggio), 208 (rimuove watermark)

### 3.3 Generazione PID (`kgenpids.py`)

**Da serial number** (`kindlepid.pidFromSerial`):
1. CRC32 dei byte del serial
2. Array `arr1[0..l-1]`, XOR di ogni byte del serial in `arr1[i%l]`
3. XOR ogni `arr1[i]` con `crc_bytes[i&3]`
4. Map a carattere da `letters = 'ABCDEFGHIJKLMNPQRSTUVWXYZ123456789'`
5. Formula: `index = (b>>7) + ((b>>5 & 3) ^ (b & 0x1f))`
6. Checksum: 2 caratteri aggiuntivi via CRC32 del PID

**Da database K4PC/Mac** (`kgenpids.getK4Pids`):
1. Ricostruisce DSN da `MazamaRandomNumber + encode(SHA1(IDString)) + encode(SHA1(UserName))`
2. PID per-libro: `SHA1(material + rec209 + token)` → encoding base64-like a 8 char
3. PID dispositivo: CRC32-based seed dal DSN, expand + XOR

**Varianti seriali** (`_serial_variants`): per ogni serial prova uppercase, lowercase, hex-decoded.

### 3.4 Decriptazione DRM MOBI (`mobidedrm.MobiBook.parseDRM`)

La sezione DRM contiene N entry da 48 byte. Per ogni PID candidato:

1. **Pad** il PID a 16 byte con null
2. **Cifra** con PC1 usando chiave fissa:
   ```
   keyvec1 = \x72\x38\x33\xB0\xB4\xF2\xE3\xCA\xDF\x09\x01\xD6\xE2\xE0\x3F\x96
   ```
3. **Calcola** `temp_key_sum = sum(temp_key) & 0xFF`
4. Per ogni DRM entry (48 byte = verification(4) + size(4) + type(4) + cksum(1) + padding(3) + cookie(32)):
   - Se `cksum == temp_key_sum`, decifra il cookie con PC1 usando `temp_key`
   - Cookie decifrato: `ver(4) + flags(4) + finalkey(16) + expiry(4) + expiry2(4)`
   - Se `verification == ver` e `(flags & 0x1F) == 1` → **`finalkey` è la chiave del libro**

5. **Fallback**: prova PID `'00000000'` con `keyvec1` direttamente come temp_key

### 3.5 Decriptazione Record

Una volta trovata la `finalkey` (16 byte):

1. Per ogni record dati (1 a N):
   - Calcola `trailing_data_size` via `getSizeOfTrailingDataEntries()`
   - Decifra solo la porzione non-trailing con **PC1(finalkey, data)**
2. Azzera nel file: puntatori DRM, `crypto_type`, dati DRM

### 3.6 Il Cifrario Pukall (PC1)

`alfcrypto.Pukall_Cipher.PC1(key, src, decryption)`:

Stream cipher proprietario. Chiave: 16 byte interpretati come 8 word 16-bit big-endian (`wkey[0..7]`). Per ogni byte:
- 8 round di operazioni su `temp1`, `sum1`, `sum2` con costanti `20021` e `346`
- Produce `byteXorVal`; XOR il byte con `(byteXorVal >> 8)` e `(byteXorVal & 0xFF)`
- Dopo ogni byte: XOR tutte le 8 key-word con `curByte * 257`
- Encrypt usa byte plaintext, decrypt usa ciphertext per feedback

### 3.7 Tipo 1 (Legacy)

Per `crypto_type == 1`: chiave fissa `'QDCVEPMU675RUBSZ'` (16 byte), decriptazione PC1 diretta.

---

## 4. Sorgenti di Chiavi

### 4.1 Serial Number Kindle eInk

Validazione: 16 caratteri, inizia con B, 9, o G. Usato per generare PID via `kindlepid.pidFromSerial()`.

Per voucher KFX ≥ 10001 serve anche l'**account secret** (`acsr`), estratto dal dispositivo jailbroken (file `/var/local/java/prefs/acsr`).

### 4.2 Kindle for PC/Mac — File .kinf

`kindlekey.py` gestisce 5 generazioni:

**`.kindle-info`** (K4PC/Mac < 1.5): formato più vecchio.

**`rainier.2.1.1.kinf`** (K4PC/Mac 1.5-1.8): formato intermedio.

**`.kinf2011`** (version=5, K4PC/Mac 1.9+):
- Header cifrato con PBKDF2 (`password='header_key_data'`, `salt='HEADER.2011'`, dkLen=256, count=128) → AES-256-CBC
- Estrae `build` e `guid` dal pattern `[Version:5][Build:...][Cksum:...][Guid:...]`
- Ogni record: nome hashato con MD5+encode, contenuto splittato e ruotato
- **Windows**: contenuto decifrato con DPAPI (`CryptUnprotectData`) con entropy = `SHA1(keyhash) + build + guid`
- **Mac**: PBKDF2 con `encode(SHA256(UserName + '+@#$%+' + IDString), charMap2)` come password

**`.kinf2018`** (version=6, K4PC/Mac 1.25+):
- `salt = str(0x6d8 * int(build)) + guid`
- `sp = UserName + '+@#$%+' + IDString(volume_serial)`
- `passwd = encode(SHA256(sp), charMap5)`
- `key = PBKDF2(passwd, salt, count=10000, dkLen=0x400)[:32]`
- Contenuto: 12-byte nonce + ciphertext, **AES-256-CTR** (IV = nonce + `\x00\x00\x00\x02`, simulando GCM counter)

**`.kinf2024`** (ObfuscatorV1, K4PC 1.36+ MSIX):
- 5 layer di obfuscazione: F5 (Caesar strip) → base64 → F4 (LZW) → F3 (permutazione controllata da `dwF3Key`) → encoding 7-simboli → F2 (rotazione bit-string) → F1 (trasposizione colonne a 5 righe)
- `dwF3Key` derivato dal serial number del volume (somma byte ASCII)
- **Brute-force recovery**: tenta `dwF3Key` nel range 48-570
- Valori cifrati con **AES-256-GCM**: nonce(12) || ciphertext || tag(16)
- IKM storage: **HKDF-SHA256**(ikm=master32, salt=main_shared.salt, info=`'kindle_ss'`)
- Chiave per-entry: **HKDF-SHA256**(ikm=storageIKM, salt=SHA1(keytext), info=`'kindle_ss_token'`)
- Master key (32 byte): **RSA-2048 OAEP-SHA256** via NCrypt CNG key `"KindleForPC_SS"` (può essere in TPM)

**Output**: JSON dict con nomi chiave → valori hex, salvato come file `.k4i`.

### 4.3 Kindle for Android

`androidkindlekey.py` supporta tre sorgenti:

1. **`AmazonSecureStorage.xml`** (SharedPreferences):
   - `AndroidObfuscation`: AES-128-ECB con chiave hardcoded `0176e04c9408b1702d90be333fd53523`
   - Estrae `DsnId` e `kindle.account.tokens`

2. **`map_data_storage.db`** (SQLite):
   - `AndroidObfuscationV2(salt)`: password `'Thomsun was here!' + salt`, 503 round di MD5, primi 8 byte = chiave DES, successivi 8 = IV → DES-CBC
   - Query `device_data` per seriali e `userdata` per token

3. **`backup.ab`** (ADB backup): decomprime zlib, estrae dal tar, delega ai metodi sopra

### 4.4 Chiavi Adobe ADEPT

`adobekey.py`:

**Windows**:
1. Serial volume C:\ (`GetVolumeSerialNumber`)
2. Vendor string CPU (CPUID instruction 0, eseguita via codice macchina x86 con `VirtualAlloc`)
3. Firma CPU (CPUID instruction 1)
4. Username Windows
5. Entropy = `struct.pack('>I12s3s13s', serial, vendor, signature, user)`
6. Decifra device key con **Windows DPAPI** usando l'entropy
7. Per ogni `privateLicenseKey` in `HKCU\Software\Adobe\Adept\Activation\`: **AES-128-CBC** decrypt (IV=0) con chiave DPAPI, skip primi 26 byte
8. Output: chiave RSA privata in formato DER

**macOS**: Legge `activation.dat` XML da `~/Library/Application Support/Adobe/Digital Editions`, base64 decode, skip 26 byte. Nessuna protezione DPAPI.

### 4.5 Chiavi B&N

Tre metodi:
- **`ignoblekeyGenPassHash`**: `SHA1(nome) || SHA1(cc#)` → AES-CBC → `SHA1(result)` = chiave
- **`ignoblekeyNookStudy`**: regex `ccHash: "(.{28})"` nei log BNClient (chiave loggata in chiaro)
- **`ignoblekeyAndroid/WindowsStore`**: `SHA1(fingerprint_hex + secret)[:16]` come chiave AES-CBC per decriptare le passHash in `activation.xml`

---

## 5. Gestione KFX

### 5.1 Architettura KFX

Formati:
- **`.kfx-zip`**: archivio ZIP con file DRMION (`\xeaDRMION\xee` magic)
- **Container relazionale**: database SQLite con tabella `fragments`
- **DRMION document**: envelope Ion binario con pagine cifrate

Decriptazione in `kfxdedrm.py`:

**`KFXZipBook.processBook(totalpids)`**:
1. Apre ZIP, cerca file con magic `DRMION`
2. Per ogni DRMION: decripta voucher DRM, poi decripta ogni pagina
3. `decrypt_voucher(totalpids)` → `_ensure_content_key()` → `_voucher_documents()` cercando entry con `ProtectedData`

### 5.2 Pipeline di Derivazione Chiavi KFX

Due strategie:

**Strategia 1: `kfx_stages` (moderna)**

Package `kfx_stages/` gestisce tre famiglie di voucher:

| Famiglia | Tag | Descrizione |
|----------|-----|-------------|
| **WHITEBOX** | 0x7E | App-generation engine, 15 stadi |
| **NEWEST** | 0x71, 0x72, 0x74, 0x76, 0x7A, 0x7D, 0x82 | Voucher DRMSDK moderni |
| **DESKTOP** | 0x70, 0x77, 0x79, 0x83-0x8A | Client desktop/Windows |

`classify(envelope)` legge la prima annotazione della root Ion per il tag esterno.

**Strategia 2: Legacy candidate sweep**

Costruisce `DrmIonVoucher`, prova ogni combinazione PID con matrice `PID_SPLIT_LENGTHS`.

### 5.3 Engine Whitebox (tag 0x7E)

Pipeline a 15 stadi in `kfx_stages/whitebox/`:

1. **identity**: Classificazione recipient dai lock parameters (EMPTY, CLIENT_ID, ACCOUNT_SECRET, ACCOUNT_SECRET+CLIENT_ID)
2. **lcg**: Token bytes → LCG byte stream → filtro 3-tap → vettore B
3. **verdict.compute_state**: 256 word 64-bit dal vettore B e voucher ID (57 char)
4. **k_law/schedule_law**: K-mask schedule per-libro dallo state e voucher ID
5. **builder**: Vettore A (60 byte) dallo state mascherato
6. **verdict.mix_vectorC**: A × B → vettore C
7. **derive.fills_scaled**: Tensore fills 162 celle dal vettore C
8. **stepper**: Trasformata griglia 2×9×9 con LCG, aritmetica modulare signed, kernel dispatch
9. **gate_walk**: FIFO ring walk sulla griglia 2×9×9, serializzatore lone-digit tail law → byte M1
10. **gate_walk.serialize_m1**: Serializzazione M1
11. **unwrapper.seed_from_m1**: `HMAC-SHA256(SHA256(M1), "PIDv3")` → seed 32 byte
12. **unwrapper.m32_for_blob**: `AES-256-CBC(K_C0_0x7E, blob64[:16], blob64[16:48])` → m32
13. **unwrapper.pure_unwrap_doc**: `k_eff = seed XOR m32`
14. **AES-256-CBC(k_eff, iv, ct512)** → documento KeySet → content key 16 byte
15. **Oracle check**: prima pagina inizia con `00 5d` (header LZMA)

Costante: `K_C0_0X7E = b"8lkrjD64KwPVjq7OhsEX5msgT2QH1l9r"` (32 byte ASCII).

### 5.4 Engine DRMSDK (famiglie NEWEST e DESKTOP)

In `kfx_stages/drmsdk/`:

- 18 tag esterni tra le due famiglie
- `parse_voucher()`: parsing Ion, estrae sid, voucher_id, cipher_iv (16B), cipher_text (512 o 544B), issuance_blob (64B), lock_parameters, mac
- `derive_content_key()` → `derive_key32()` → `unwrap_voucher()`

**Stage key32** (per-selettore):
- **V0682 (0x7A)**: ROT47 dei lock parameters, aritmetica int64 signed → `HMAC-SHA256(V_51byte, msg_363byte)`
- **V071/V074/V07D** (Android JNI): modulo M5 pure math
- **V1685 (0x72)**: `HMAC-SHA256(key, b"PIDv3")`
- **V7384 (0x70)**: HMAC con `b"PIDv3"`
- **V3972 (0x76)**: Cifrario Playfair-like su voucher ID, derivazione Feistel-like

**Unwrap finale**:
- Per `AES256_SIDS` (0x70-0x76): `k_eff = key32` direttamente
- Per `LADDER_SIDS` (0x7A, 0x7D, 0x82): `m32 = AES-256-CBC(K_C0[sid], blob[:16], blob[16:48])`, poi `k_eff = key32 XOR m32`
- Decriptazione: `AES-256-CBC(k_eff, cipher_iv, cipher_text)` → PKCS#7 unpad → documento KeySet Ion → content key 16 byte a `doc[0x77:0x87]`

### 5.5 DrmIonVoucher Legacy (ion.py)

Per versioni voucher 2-28 e le speciali a 4 cifre (9708, 1031, 2069, 9041, 3646, 6052, 9479, 9888, 4648, 5683):

1. Shared secret prefix: `"PIDv3" + encalgorithm + enctransformation + hashalgorithm` (tipicamente `"PIDv3AESAES/CBC/PKCS5PaddingHmacSHA256"`)
2. Appende nomi e valori lock parameters (CLIENT_ID = serial, ACCOUNT_SECRET = secret)
3. Prova 7+ varianti obfuscazione:
   - `obfuscate()`: permutazione scramble1 + SHA-256(word)[:16] XOR
   - `obfuscate2()`: permutazione scramble + SHA-256(word)[16:32] XOR
   - `obfuscate3()`: permutazione scramble3 diagonale + SHA-256(word)[:16] XOR
   - `obfuscate_legacy_xor()`: plain SHA-256(word)[:16] XOR
   - Identity (nessuna obfuscazione)
   - `_V4DIGIT_FUNCS`: cascata T-box white-box AES
4. Per ogni secret obfuscato: `HMAC-SHA256(secret, "PIDv3")` → candidato chiave 32 byte
5. Prova: `AES-256-CBC(key[:32], cipheriv[:16], ciphertext)` → PKCS#7 unpad → parse Ion aspettando `KeySet@1.0`
6. Estrae blob `SecretKey@1.0` = content key 16 byte

**Versioni 10001+** (derivazione nuova):
- `obfuscate4()`: chiave HMAC da lock parameter values via `_flatten` → `_runs_from_values` → `_emit` → `_factors` (walk number-theoretic)
- `message4()`: messaggio HMAC da vettore 32-bit walked breadth-first su heap binario implicito, con lookup Playfair-like dal voucher ID
- `HMAC-SHA256(obfuscate4_key, message4_msg)` → candidato chiave 32 byte
- Più `DerivationProfile` (pw4, pr135, b00i765zeu, b00cvs2j80, b00spvpx2g) con diversi parametri

### 5.6 White-Box AES nelle Tabelle KFX

`kfxtables.py` contiene lookup table per 10 sub-engine a 4 cifre. Ogni engine ha:

- **T_A** (4096 × uint32): `L_A(AES_SBOX[x ^ k])` — S-box AES + trasformata lineare
- **T_Y** (4096 × uint8): `AES_SBOX[L_Y(x) ^ u0] ^ c`
- **T_B** (4096 × uint32): `L_B(x)` — trasformata lineare pura

Tabelle compresse in base85 da 12KB (`_BASIS_B85`), ricostruite a import time. Totale espanso: 368,640 byte, verificato con SHA-256.

`_run_v4digit()` in `ion.py`: workspace 16 byte shuffled (permutazione ShiftRows-like), lookup S-box contro T_A/T_B con matrice nibble-XOR, poi lookup T_Y, XOR con blocco input. **Implementazione white-box AES con chiave incorporata nelle tabelle**.

### 5.7 Decriptazione Pagine KFX

Una volta ottenuta la content key (16 byte):

In `ion.py` classe `DrmIon`:
- Parsa envelope Ion, trova `EnvelopeMetadata` per `encryption_voucher`
- Per `EncryptedPage`: estrae `cipher_text` e `cipher_iv`, **AES-128-CBC** decrypt con primi 16 byte della secret key, PKCS#7 unpad, poi **decompressione LZMA** (se annotazione `Compressed@1.0`)
- Per `PlainText`: legge blob `data` direttamente

In `kfx_stages/_envelope.py`:
- `decrypt_component(data, key)`: per ogni pagina `AES-128-CBC(key, iv, ct)` → PKCS#7 unpad → LZMA decompress
- `oracle_check(key, iv, ct)`: decripta primi 32 byte, verifica prefix `\x00\x5d` (magic LZMA)

### 5.8 Wrapping Account Secret

L'account secret nel Kindle è wrapped come:
```
base64(base64(IV || AES-CBC(ACSR_WRAP_KEY, plaintext)))
```
Tre chiavi firmware provate:
```python
ACSR_WRAP_KEYS = [
    "e35f5062f97cc8b1244f6f1a2414e31c",
    "ZK9WCSU44U6JTOr0FJQtMBue7XFxmTrY",
    "dh2D9VlAwoSXF6r78VdaJsr79Kls8Hg3"
]
```

---

## 6. Parsing dei Formati File

### 6.1 PDB (Palm Database) — MOBI/AZW

```
Offset 0x00-0x3B: nome database (32 byte) + attributi
Offset 0x3C-0x3F: magic (BOOKMOBI o TEXtREAd)
Offset 0x4C-0x4D: num_sections (uint16 BE)
Offset 0x4E+: section table, 8 byte ciascuna (offset uint32 + flags uint32)
Sezione 0: MOBI header
```

### 6.2 EXTH Header

Se flag 0x40 a offset 0x80 del record 0:
- Record 209: metadati per derivazione PID. Chunk da 5 byte; byte 1-4 = uint32 BE referenziante altro EXTH. Valori concatenati = `token`.
- Record patchati: 401, 404, 405, 406, 208

### 6.3 Amazon Ion Binary Format

Parser completo in `ion.py` classe `BinaryIonParser`:

- **Type ID**: NULL(0), BOOLEAN(1), POSINT(2), NEGINT(3), FLOAT(4), DECIMAL(5), TIMESTAMP(6), SYMBOL(7), STRING(8), CLOB(9), BLOB(0xA), LIST(0xB), SEXP(0xC), STRUCT(0xD), TYPEDECL(0xE)
- Macchina a stati: `BeforeField`, `BeforeTID`, `BeforeValue`, `AfterValue`, `EOF`
- Stack container per struct/list/sexp nidificati via `stepin()`/`stepout()`
- VarUInt/VarInt per lunghezze e field ID

**ProtectedData catalog** (`SYM_NAMES`): 60+ simboli DRM-specifici: `com.amazon.drm.Envelope@1.0`, `EncryptedPage`, `VoucherEnvelope`, `KeySet`, `SecretKey`, versioni VoucherEnvelope 2-28 + speciali (9708, 1031, etc.) + range 10001-11111.

Parser Ion indipendente anche in `kfx_stages/_ion.py` (basato su dataclass `IonValue`).

### 6.4 KFX Container Relazionale

`kfx_stages/container.py`:
- **Fingerprint removal**: rimuove record fingerprint interleaved da 1024 byte (firma `\xfa\x50\x0a\x5f` a offset 1024, poi ogni 1MB)
- Apre SQLite, legge tabella `fragments`, decripta ogni `payload_value` envelope DRMION

### 6.5 Topaz

`topazextract.py`: formato `TPZ0` magic.
- Numeri codificati a 7 bit, stringhe con prefisso lunghezza
- Cifrario Topaz custom da `alfcrypto.Topaz_Cipher`: stato 2 word 32-bit, XOR stream
- DRM: decripta record dkey con PID per ottenere la book key
- Payload record compressi con zlib

### 6.6 PDF

`ineptpdf.py` include un **parser PDF completo** (derivato da pdfminer): `PSBaseParser`, `PSStackParser`, `PDFParser`, `PDFDocument`, `PDFStream`, `PDFXRef`, `PDFXRefStream`, `PDFSerializer`. Gestisce V1-V5, R2-R6.

### 6.7 eReader PDB

`erdr2pml.py`: header PDB con magic `PNRdPPrs` o `PDctPPrs`. Versioni 259, 260, 272. Output in PML (Palm Markup Language).

### 6.8 EPUB (ZIP)

`zipfix.py` (`fixZip`): riscrive ZIP assicurando che `mimetype` sia prima entry con `ZIP_STORED`, preserva flag UTF-8, gestisce mismatch nome locale/centrale. `zeroedzipinfo.py` lavora attorno al bug CPython #87713.

---

## 7. Plugin Obok (Kobo DRM)

### 7.1 Architettura

Plugin Calibre di tipo `InterfaceActionBase` — attivato manualmente tramite pulsante nella toolbar.

Classi principali:
- `ObokDeDRMAction(InterfaceActionBase)` in `__init__.py`
- `InterfacePluginAction(InterfaceAction)` in `action.py` → `launchObok()`
- GUI: `SelectionDialog`, `DecryptAddProgressDialog`, `ResultsSummaryDialog`

### 7.2 Schema DRM Kobo

In `obok/obok.py`:

**Derivazione chiave**:
1. `deviceid = SHA256(hash_key + MAC_address)` — hash_key provate: `['88b3a2e13', 'XzUhGYdFp', 'NoCanLook', 'QJhwzAtXL']` (`KOBO_HASH_KEYS`)
2. `userkey = SHA256(deviceid + userid)` — byte 16-31 (seconda metà) del digest hex
3. MAC address: Windows (`ipconfig/wmic`), macOS (`ifconfig`), Linux (`/sys/class/net/*/address`)
4. User ID dalla tabella `user` del database SQLite `Kobo.sqlite`/`KoboReader.sqlite`

**Decriptazione doppio layer**:
1. Ogni file cifrato ha `content_key` base64 nella tabella `content_keys`
2. `AES-ECB(userkey, base64_decode(content_key))` → chiave pagina
3. `AES-ECB(decrypted_page_key, page_data)` con PKCS#7 unpad → contenuto

**Validazione**: contenuto decriptato con ASCII nei primi 5 char (XHTML) o magic JPEG `\xff\xd8\xff`.

### 7.3 Accesso Database

`KoboLibrary` copia SQLite in file temp, WAL-off (sovrascrive byte 18-19 con `\x01\x01`).

**Linux**: cerca prefissi Wine sotto `~/.wine*/drive_c/users/*/AppData/Local/Kobo/Kobo Desktop Edition`, più ricerca bounded nella home (max 12 livelli, max 100K dir). Cache in `~/.config/calibre/kobo location`.

### 7.4 Legacy Kobo Key

`legacy_obok.py`: cookie `wsuid` e `pwsdid` dal registro Windows o plist macOS. Chiave = seconda metà di `SHA256(pwsdid + wsuid)`.

---

## 8. Other_Tools

### 8.1 KRFKeyExtractor (Frida)

Suite Frida per estrazione chiavi da Kindle for Android in esecuzione:

**`kindleFridaGetCredentials.py`**: Attacca `com.amazon.kindle` via Frida, carica `compiled_agent.js`, riceve `{msg:"ready", dsn:..., secrets:...}`.

**`agent.js`**: Java bridge Frida. `Java.perform()` → `com.amazon.kcp.util.Utils` → `getKindleReaderSDK()` → DSN e account secrets. `openBook()` hooka malloc/free per allocazioni di 16 byte durante `krf.openBook()`.

**`kindleFridaInstr.py`**: Strumentazione low-level. Hooka `malloc`/`free` per catturare allocazioni 16 byte. Include `BinaryIonParser` inline con catalogo simboli Amazon DRM. Callback parsa memoria liberata come Ion cercando `KeySet@1.0` → `SecretKey@1.0`.

**`kindleFridaDecrypt.py`**: Tool completo. Combina estrazione credenziali + decriptazione. Scansiona dati Kindle Android, parsa `.metadata` JSON, legge manifest per file base, attachable, voucher DRM. Per ogni libro: `krf.openBook()`, cattura allocazioni 16 byte, decripta pagine DRMION. Output: `.kfx-zip`.

**Tool C++**: `KRFKeyExtractor.cpp`, `KFXKeyExtractor28.cpp`, `MSIXKFXArchiver.cpp`, `KFXArchiver291.cpp`, `kindledecryptor.cpp`, `dsx_kinf_decrypt.cpp` — implementazioni native.

### 8.2 Kindle_Account_Secret

Script shell (`extract_device_secrets.sh`) per Kindle jailbroken. Copia:
- `/var/local/java/prefs/acsr` (ACCOUNT_SECRET)
- `/var/local/token/token.txt`
- `activeprofile.txt`

nella directory `/mnt/us/de-drm-secrets/`. Voucher ≥ 10001 richiedono account secret oltre al serial (inviato via `legacy.SET.ACSR`).

### 8.3 Altri Strumenti

- **B_and_N_Download_Helper**: Userscript Greasemonkey/Tampermonkey per libreria Nook online
- **Kindle_for_Android_Patches**: Patch binarie per versioni specifiche (3.0.1.70, 3.7.0.108, 4.0.2.1, 4.8.1.10)
- **Rocket_ebooks**: Tool per Rocket eBook
- **Scuolabook_DRM**: Tool per DRM ebook italiani (solo readme)
- **Tetrachroma_FileOpen_ineptpdf**: Standalone per FileOpen DRM su PDF
- **DRM_Key_Scripts/Kindle_for_iOS**: `kindleiospidgen.pyw` per PID iOS

---

## 9. Infrastruttura di Test

### 9.1 Setup

Framework: **pytest** (configurato in `pytest.ini`). `conftest.py` installa `_PluginFlatFinder` meta-path finder che aliasa import flat a `DeDRM_plugin.name`, replicando il loader ZIP Calibre.

### 9.2 Test Suite

| File | Cosa Testa |
|------|-----------|
| `test_imports.py` | Smoke test import ogni modulo. Skippa moduli Calibre/Qt-dipendenti |
| `test_dispatch.py` | `DeDRM.run()` smista correttamente: Kindle → `KindleMobiDecrypt`, pdb → `eReaderDecrypt`, pdf → `PDFDecrypt`, epub → `ePubDecrypt` |
| `test_e2e_decryption.py` | End-to-end con `drm_fixtures.py`. MOBI crypto type 1 + EPUB ADEPT (RSA-1024 + AES-128-CBC) |
| `test_aescbc.py` | NIST SP 800-38A known-answer per AES-CBC pure-Python |
| `test_ion.py` | Parser Ion: decimal, varint, mantissa, sign bit |
| `test_kfxdedrm.py` | Container KFX: magic DRMION, ZIP senza DRMION, bare DRMION → errore utile |
| `test_kindlekey.py` | `primes()`, `split_offset()`, encode/decode round-trip, macOS CryptUnprotectData |
| `test_pids.py` | Generazione PID: encode/decode, checksumPid, pidFromSerial, getKindlePids |
| `test_android.py` | Estrazione Android: pad/unpad, AndroidObfuscation V1/V2, get_serials1 |
| `test_topaz.py` | Numeri 7-bit, metadata parsing, Dictionary escaping |
| `test_erdr2pml.py` | eReader PDB: derivazione chiave CRC32, cleanup PML, XOR, getText (DES-ECB + zlib) |
| `test_obok.py` | Autodetection dir Kobo su Linux (Wine layout, bounded walk, caching) |
| `test_zipfix.py` | EPUB container rewrite: mimetype primo, ZIP_STORED, UTF-8 |
| `test_cbrt.py` | Radice cubica per `kfx_stages.drmsdk.joint_pure_math._cbrt_pure` |
| `test_make_release.py` | Build ZIP release: esclude __pycache__, .pyc, patcha `#@@CALIBRE_COMPAT_CODE@@` |

### 9.3 Fixture di Test (`drm_fixtures.py`)

Costruisce file genuinamente cifrati:
- **MOBI**: crypto type 1, PC1 con chiave fissa `'QDCVEPMU675RUBSZ'`
- **ADEPT EPUB**: RSA-1024, AES-128-CBC, `rights.xml` e `encryption.xml` conformi

---

## 10. Riepilogo Crittografico

| Algoritmo | Modulo(i) | Scopo |
|-----------|-----------|-------|
| **Pukall Cipher 1 (PC1)** | alfcrypto.py, mobidedrm.py | Cifratura/decifratura record MOBI e DRM cookie |
| **AES-128-CBC** | ineptepub.py, kfxdedrm.py, ion.py, _envelope.py | Pagine EPUB ADEPT, pagine KFX |
| **AES-128-ECB** | androidkindlekey.py, obok.py | Obfuscazione Android, DRM Kobo |
| **AES-256-CBC** | ineptpdf.py, ion.py, kfx_stages/ | PDF V5, voucher KFX, unwrap chiavi |
| **AES-256-CTR** | kindlekey.py | kinf2018 (simulazione GCM) |
| **AES-256-GCM** | kindlekey.py | kinf2024 record |
| **DES-ECB** | erdr2pml.py | DRM eReader |
| **DES-CBC** | androidkindlekey.py | AndroidObfuscationV2 |
| **RSA PKCS#1 v1.5** | ineptepub.py, ineptpdf.py | Decifratura chiave libro ADEPT |
| **RSA-2048 OAEP-SHA256** | kindlekey.py (NCrypt) | Unwrap master key kinf2024 |
| **HMAC-SHA256** | ion.py, kfx_stages/ | Derivazione chiavi KFX |
| **PBKDF2-HMAC-SHA1** | alfcrypto.py, kindlekey.py | Derivazione chiavi kinf |
| **HKDF-SHA256** | kindlekey.py | kinf2024 storage IKM e entry keys |
| **SHA-256** | ion.py, kfx_stages/, obok.py | Obfuscazione voucher, chiave Kobo |
| **SHA-1** | kgenpids.py, ignoblekeyGenPassHash.py | Generazione PID, chiave B&N |
| **MD5** | kgenpids.py, kindlekey.py, ineptpdf.py | Hash nomi chiave kinf, chiave PDF V2-V4 |
| **CRC32** | kindlepid.py, kgenpids.py, erdr2pml.py | Generazione PID, chiave eReader |
| **RC4 (ARC4)** | ineptpdf.py | PDF V1-V3 e V4 con CFM=/V2 |
| **DPAPI** | kindlekey.py, adobekey.py | Protezione chiavi Windows |
| **Topaz cipher** | alfcrypto.py | Formato Amazon Topaz |
| **White-box AES** | kfxtables.py, ion.py | Sub-engine KFX a 4 cifre, tabelle T-box |
| **LZMA** | ion.py, _envelope.py | Decompressione pagine KFX |
| **XOR** | epubfontdecrypt.py | Deobfuscazione font EPUB |

---

## File Sorgente Principali

| File | Percorso | Ruolo |
|------|----------|-------|
| `__init__.py` | `DeDRM_plugin/__init__.py` | Dispatcher principale |
| `mobidedrm.py` | `DeDRM_plugin/mobidedrm.py` | Decriptazione MOBI |
| `kfxdedrm.py` | `DeDRM_plugin/kfxdedrm.py` | Decriptazione KFX |
| `ion.py` | `DeDRM_plugin/ion.py` | Parser Ion + voucher legacy |
| `kfx_stages/` | `DeDRM_plugin/kfx_stages/` | Pipeline KFX moderna |
| `kindlekey.py` | `DeDRM_plugin/kindlekey.py` | Estrazione chiavi PC/Mac |
| `kgenpids.py` | `DeDRM_plugin/kgenpids.py` | Generazione PID |
| `alfcrypto.py` | `DeDRM_plugin/alfcrypto.py` | Primitive crittografiche |
| `ineptepub.py` | `DeDRM_plugin/ineptepub.py` | Adobe ADEPT EPUB |
| `obok.py` | `Obok_plugin/obok/obok.py` | DRM Kobo |
