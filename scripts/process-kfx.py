#!/usr/bin/env python3
"""
Processa libri KFX-ZIP scaricati dal Kindle via USB:
  1. Pulisce il ZIP (rimuove DRMION di altri libri)
  2. Rimuove il DRM
  3. Converte in AZW3
  4. (opzionale) Aggiunge alla libreria Calibre

Uso:
  process-kfx.py file1.kfx-zip [file2.kfx-zip ...]
  process-kfx.py file1.kfx-zip --add-to-calibre
  process-kfx.py file1.kfx-zip -o /path/to/output/
"""

import sys, os, json, re, zipfile, shutil, subprocess, tempfile, argparse

DEDRM_PLUGIN_DIR = os.path.join(os.path.dirname(__file__), '..', 'repos', 'DeDRM_tools', 'DeDRM_plugin')
DEDRM_CONFIG = os.path.expanduser('~/.config/calibre/plugins/dedrm.json')
CALIBRE_LIB = os.environ.get('CALIBRE_LIB', os.path.expanduser('~/Calibre Library'))

def load_keys():
    with open(DEDRM_CONFIG) as f:
        return json.load(f).get('serials', [])

def get_book_asin(zf):
    """Identifica l'ASIN del libro dal primo file KFX nel ZIP."""
    for info in zf.infolist():
        name = info.filename
        if name in ('voucher', 'metadata.kfx') or name.startswith('CR!'):
            continue
        m = re.search(r'_([A-Z0-9]{10})\.kfx$', name)
        if m:
            return m.group(1), name
    return None, None

def clean_kfx_zip(input_path, output_path):
    """Rimuove file DRMION di altri libri dal KFX-ZIP."""
    with zipfile.ZipFile(input_path, 'r') as zin:
        asin, main_file = get_book_asin(zin)
        if not asin:
            print(f"  WARN: impossibile identificare ASIN, copio senza pulizia")
            shutil.copy2(input_path, output_path)
            return False

        foreign = []
        with zipfile.ZipFile(output_path, 'w') as zout:
            for info in zin.infolist():
                name = info.filename
                if (name == 'voucher' or
                    name == 'metadata.kfx' or
                    name.startswith('CR!') or
                    asin in name):
                    zout.writestr(info, zin.read(name))
                else:
                    foreign.append(name)

        if foreign:
            print(f"  Puliti {len(foreign)} file estranei (ASIN libro: {asin})")
            return True
        return False

def decrypt_kfx_zip(input_path, output_path, keys):
    """Decripta un KFX-ZIP usando DeDRM."""
    sys.path.insert(0, os.path.abspath(DEDRM_PLUGIN_DIR))
    from kfxdedrm import KFXZipBook

    book = KFXZipBook(input_path, serials=keys)
    book.processBook(keys)
    book.getFile(output_path)

def convert_to_azw3(input_path, output_path):
    """Converte KFX-ZIP in AZW3 usando ebook-convert."""
    result = subprocess.run(
        ['ebook-convert', input_path, output_path],
        capture_output=True, text=True, timeout=300
    )
    if result.returncode != 0:
        err = result.stderr or result.stdout
        raise RuntimeError(f"ebook-convert fallito: {err[-200:]}")

def add_to_calibre(book_id, file_path):
    """Aggiunge un formato a un libro esistente in Calibre."""
    result = subprocess.run(
        ['calibredb', '--with-library=' + CALIBRE_LIB, 'add_format', str(book_id), file_path],
        capture_output=True, text=True, timeout=120
    )
    return result.returncode == 0

def find_calibre_book_id(asin):
    """Cerca un libro in Calibre per ASIN/identifiers."""
    try:
        result = subprocess.run(
            ['calibredb', '--with-library=' + CALIBRE_LIB, 'list',
             '--fields=id', '--for-machine', '--search', f'identifiers:amazon:{asin}'],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            books = json.loads(result.stdout)
            if books:
                return books[0]['id']
    except Exception:
        pass

    # Fallback: cerca per formato KFX-ZIP
    try:
        result = subprocess.run(
            ['calibredb', '--with-library=' + CALIBRE_LIB, 'list',
             '--fields=id,formats', '--for-machine', '--search', 'formats:KFX-ZIP'],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            books = json.loads(result.stdout)
            for b in books:
                for fmt in b.get('formats', []):
                    if asin in fmt:
                        return b['id']
    except Exception:
        pass

    return None

def process_one(input_path, output_dir, keys, add_calibre=False):
    """Processa un singolo file KFX-ZIP."""
    basename = os.path.basename(input_path)
    name_no_ext = os.path.splitext(basename)[0]

    print(f"\n{'='*60}")
    print(f"  {basename}")
    print(f"{'='*60}")

    # 1. Identifica ASIN
    with zipfile.ZipFile(input_path) as zf:
        asin, _ = get_book_asin(zf)
        entries = len(zf.infolist())
    print(f"  ASIN: {asin or '?'}, file nel ZIP: {entries}")

    with tempfile.TemporaryDirectory() as tmpd:
        # 2. Pulisci
        clean_path = os.path.join(tmpd, basename)
        cleaned = clean_kfx_zip(input_path, clean_path)
        if not cleaned:
            print("  ZIP già pulito, nessun file estraneo")

        # 3. Decripta
        print("  Decriptazione...")
        decrypted_path = os.path.join(tmpd, f'decrypted_{basename}')
        try:
            decrypt_kfx_zip(clean_path, decrypted_path, keys)
        except Exception as e:
            print(f"  ERRORE decriptazione: {e}")
            return False
        print(f"  Decriptato: {os.path.getsize(decrypted_path)} bytes")

        # 4. Converti in AZW3
        azw3_name = name_no_ext + '.azw3'
        azw3_tmp = os.path.join(tmpd, azw3_name)
        print("  Conversione AZW3...")
        try:
            convert_to_azw3(decrypted_path, azw3_tmp)
        except Exception as e:
            print(f"  ERRORE conversione: {e}")
            return False
        print(f"  AZW3: {os.path.getsize(azw3_tmp)} bytes")

        # 5. Copia output nella destinazione
        out_kfx = os.path.join(output_dir, basename)
        out_azw3 = os.path.join(output_dir, azw3_name)
        shutil.copy2(decrypted_path, out_kfx)
        shutil.copy2(azw3_tmp, out_azw3)
        print(f"  Output: {output_dir}/")

        # 6. Aggiungi a Calibre (opzionale)
        if add_calibre and asin:
            book_id = find_calibre_book_id(asin)
            if book_id:
                print(f"  Aggiunta a Calibre (book {book_id})...")
                # Rimuovi vecchio KFX-ZIP con DRM
                subprocess.run(
                    ['calibredb', '--with-library=' + CALIBRE_LIB,
                     'remove_format', str(book_id), 'KFX-ZIP'],
                    capture_output=True, timeout=30
                )
                add_to_calibre(book_id, out_kfx)
                add_to_calibre(book_id, out_azw3)
                print(f"  Aggiunto a Calibre: KFX-ZIP + AZW3")
            else:
                print(f"  Libro non trovato in Calibre per ASIN {asin}")
                print(f"  Importa manualmente: calibredb add \"{out_azw3}\"")

    print("  COMPLETATO")
    return True

def main():
    parser = argparse.ArgumentParser(
        description='Processa libri KFX-ZIP dal Kindle: pulisci, decripta, converti AZW3'
    )
    parser.add_argument('files', nargs='+', help='File KFX-ZIP da processare')
    parser.add_argument('-o', '--output', default=None,
                        help='Directory di output (default: stessa dir dei file)')
    parser.add_argument('--add-to-calibre', action='store_true',
                        help='Aggiunge automaticamente alla libreria Calibre')
    args = parser.parse_args()

    keys = load_keys()
    print(f"Chiavi DeDRM caricate: {len(keys)}")

    ok = 0
    fail = 0
    for path in args.files:
        path = os.path.abspath(path)
        if not path.endswith('.kfx-zip'):
            print(f"SKIP: {path} (non è .kfx-zip)")
            continue
        if not os.path.isfile(path):
            print(f"SKIP: {path} (file non trovato)")
            continue

        output_dir = args.output or os.path.dirname(path)
        os.makedirs(output_dir, exist_ok=True)

        if process_one(path, output_dir, keys, args.add_to_calibre):
            ok += 1
        else:
            fail += 1

    print(f"\n--- Risultato: {ok} OK, {fail} falliti ---")
    return 0 if fail == 0 else 1

if __name__ == '__main__':
    sys.exit(main())
