#!/usr/bin/env python3
"""
Plugin Calibre: KFX Cleaner
Pulisce KFX-ZIP scaricati dal Kindle via USB rimuovendo file DRMION
di altri libri prima che DeDRM li processi.

Problema: il Kindle impacchetta nei KFX-ZIP contenuti DRMION di altri libri
presenti sul device. DeDRM prova a decriptarli tutti con la stessa chiave
e fallisce su quelli estranei.

Soluzione: questo plugin gira PRIMA di DeDRM (priority 100 vs 1) e rimuove
i file che non appartengono al libro.
"""

import os, re, zipfile, tempfile
from calibre.customize import FileTypePlugin


class KFXCleaner(FileTypePlugin):
    name = 'KFX Cleaner'
    description = (
        'Pulisce KFX-ZIP dal Kindle rimuovendo contenuti di altri libri '
        'che impediscono la decriptazione DeDRM'
    )
    supported_platforms = ['linux', 'osx', 'windows']
    author = 'Viper'
    version = (1, 0, 0)
    file_types = {'kfx-zip'}
    on_import = True
    priority = 0  # Deve girare PRIMA di DeDRM (priority=1); in Calibre numero più basso = gira prima
    minimum_calibre_version = (5, 0, 0)

    def run(self, path_to_ebook):
        try:
            return self._clean(path_to_ebook)
        except Exception as e:
            print(f"KFX Cleaner: errore, passo il file originale: {e}")
            return path_to_ebook

    def _clean(self, path_to_ebook):
        with zipfile.ZipFile(path_to_ebook, 'r') as zf:
            entries = zf.infolist()
            asin = self._find_asin(zf)

            if not asin:
                print("KFX Cleaner: ASIN non trovato, nessuna pulizia")
                return path_to_ebook

            own_files = []
            foreign = []
            for info in entries:
                name = info.filename
                if (name == 'voucher' or
                    name == 'metadata.kfx' or
                    name.startswith('CR!') or
                    asin in name):
                    own_files.append(info)
                else:
                    foreign.append(name)

            if not foreign:
                print("KFX Cleaner: ZIP pulito, nessun file estraneo")
                return path_to_ebook

            print(f"KFX Cleaner: ASIN={asin}, rimuovo {len(foreign)} file estranei")

            # Scrivi il ZIP pulito in un file temporaneo
            fd, clean_path = tempfile.mkstemp(suffix='.kfx-zip')
            os.close(fd)

            with zipfile.ZipFile(path_to_ebook, 'r') as zin:
                with zipfile.ZipFile(clean_path, 'w') as zout:
                    for info in own_files:
                        zout.writestr(info, zin.read(info.filename))

            print(f"KFX Cleaner: pulito, {len(own_files)} file mantenuti")
            return clean_path

    @staticmethod
    def _find_asin(zf):
        """Trova l'ASIN del libro dal primo file KFX non-risorsa."""
        for info in zf.infolist():
            name = info.filename
            if name in ('voucher', 'metadata.kfx') or name.startswith('CR!'):
                continue
            m = re.search(r'_([A-Z0-9]{10})\.kfx$', name)
            if m:
                return m.group(1)
        return None
