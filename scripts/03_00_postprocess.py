#!/usr/bin/env python3
"""
03_00_postprocess.py — Orchestrateur des transformations post-structurelles.

Enchaîne les modules 03a → 03b → 03c → 03d → 03e → 03f → 03g sur un seul objet
BeautifulSoup en mémoire, puis écrit le HTML résultant.

Entrée  : docs/20260318_DiSBIAC_normalized.html  (produit par 02_00_normalize_structure.py)
Chaîne  :
  03_01_restructure_blocks            : blockquote→em, ul/li Séquence→p>strong
  03_02_normalize_strong_chars        : NFC, U+201B→ʿ, U+2019→ʾ (normalisation des hamza et ayn dans les strong)
  03_03_normalize_residual_hamza      : U+0027/U+2018→ʾ résiduels
  03_04_normalize_alif_initial        : اَ→ا (global), اِ/اُو initial → i/ū
  03_05_normalize_translit_chars      : ğ→ǧ, ḡ→ġ, ḑ→ḍ, ẖ→ḫ, ʽ→ʿ, ᾽→ʾ
  03_06_normalize_apostrophes_outside : U+0027/U+2018/U+02BC/U+02BE/U+02BF→' hors <strong>
  03_07_fix_tanwin_spacing            : tanwīn espacé « a n »→«an» dans <strong>
  03_08_cleanup_inline                : fusion <em> adjacents, suppression balises vides, <p> doublons
Sortie  : docs/20260318_DiSBIAC_03h.html

Les modules 03x_ restent autonomes (exécutables individuellement).
Cet orchestrateur est le seul à connaître l'ordre d'exécution.
L'enchaînement 01_00 → 02_00 → 03_00 est géré par 00_pipeline.py.
"""
from __future__ import annotations

import argparse
import sys
from importlib import import_module
from pathlib import Path

from bs4 import BeautifulSoup

ROOT     = Path(__file__).parent.parent
HTML_IN  = ROOT / 'docs' / '20260318_DiSBIAC_normalized.html'
HTML_OUT = ROOT / 'docs' / '20260318_DiSBIAC_03h.html'

_SCRIPTS = Path(__file__).parent
sys.path.insert(0, str(_SCRIPTS))
mod_a = import_module('03_01_restructure_blocks')
mod_b = import_module('03_02_normalize_strong_chars')
mod_c = import_module('03_03_normalize_residual_hamza')
mod_d = import_module('03_04_normalize_alif_initial')
mod_e = import_module('03_05_normalize_translit_chars')
mod_f = import_module('03_06_normalize_apostrophes_outside')
mod_g = import_module('03_07_fix_tanwin_spacing')
mod_h = import_module('03_08_cleanup_inline')


def run(src: Path, dst: Path, verbose: bool = True) -> None:
    """Applique toute la chaîne 03a→03b→03c→03d→03e→03f→03g→03h et écrit dst."""
    if verbose:
        print(f'Lecture : {src}')
    soup = BeautifulSoup(src.read_text(encoding='utf-8'), 'html.parser')

    # 03a — blockquote→em, ul/li Séquence→p>strong
    bq_records  = mod_a.convert_blockquotes(soup)
    seq_records = mod_a.convert_sequences(soup)
    if verbose:
        n_bq   = sum(1 for r in bq_records  if r['statut'] == 'converti')
        n_vide = sum(1 for r in bq_records  if r['statut'] == 'vide')
        n_seq  = sum(1 for r in seq_records if r['statut'] == 'converti')
        print(f'  03a : {n_bq} blockquote→em, {n_vide} vides, {n_seq} séquences')

    # 03b — NFC + substitutions de caractères dans les <strong>
    b_records = mod_b.normalize_strong_chars(soup)
    if verbose:
        n_nfc  = sum(1 for r in b_records if r['operation'] == 'NFC')
        n_201b = sum(1 for r in b_records if r['operation'] == 'U+201B→ʿ')
        n_2019 = sum(1 for r in b_records if r['operation'] == 'U+2019→ʾ')
        n_nt   = sum(1 for r in b_records if r['operation'].startswith('NON_TRAITE'))
        print(f'  03b : NFC:{n_nfc}  U+201B→ʿ:{n_201b}  U+2019→ʾ:{n_2019}  non-traités:{n_nt}')

    # 03c — hamza résiduels U+0027/U+2018 → ʾ
    c_records, c_stats = mod_c.normalize_residual_hamza(soup)
    if verbose:
        print(f"  03c : systématique:{c_stats['systématique']}  "
              f"séquence:{c_stats['séquence']}  "
              f"lettre-à-lettre:{c_stats['lettre_à_lettre']}  "
              f"non-résolu:{c_stats['non_résolu']}")

    # 03d — اَ→ا (global), اِ/اُو initial → i/ū
    n_r2 = mod_d.apply_r2_globally(soup)
    body = soup.find('body') or soup
    entry_index = mod_d.build_entry_index(soup)
    d_r3 = d_r4 = d_r5 = 0
    for strong in soup.find_all('strong'):
        changes = mod_d.apply_r3r5_in_strong(strong)
        for ch in changes:
            if ch['règle'] == 'R3': d_r3 += 1
            elif ch['règle'] == 'R4': d_r4 += 1
            elif ch['règle'] == 'R5': d_r5 += 1
    if verbose:
        print(f'  03d : R2(اَ→ا):{n_r2}  R3:{d_r3}  R4:{d_r4}  R5:{d_r5}')

    # 03e — ğ→ǧ, ḡ→ġ, ḑ→ḍ, ẖ→ḫ, ʽ→ʿ, ᾽→ʾ dans les <strong>
    e_records = mod_e.normalize_translit_chars(soup)
    if verbose:
        from collections import Counter
        ecounts = Counter(r['operation'] for r in e_records)
        parts = '  '.join(f'{k}:{v}' for k, v in ecounts.items()) or '(aucun)'
        print(f'  03e : {parts}')

    # 03f — apostrophes hors <strong> → U+2019
    f_records = mod_f.normalize_apostrophes_outside(soup)
    if verbose:
        print(f'  03f : {len(f_records)} nœud(s) modifié(s)')

    # 03g — tanwīn espacé dans les <strong>
    g_records = mod_g.fix_tanwin_spacing(soup)
    if verbose:
        print(f'  03g : {len(g_records)} correction(s)')

    # 03h — fusion <em> adjacents, suppression balises vides, <p> doublons
    h_results = mod_h.cleanup_inline(soup)
    if verbose:
        print(f'  03h : merge_em:{len(h_results["merge_em"])}  '
              f'empty:{len(h_results["empty"])}  '
              f'dup_p:{len(h_results["dup_p"])}')

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(str(soup), encoding='utf-8')
    if verbose:
        print(f'Sortie : {dst}')


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='03 — Post-traitements (orchestrateur 03a→03b→03c→03d).')
    parser.add_argument('--input',  default=str(HTML_IN),
                        help=f'HTML source (défaut : {HTML_IN.name})')
    parser.add_argument('--output', default=str(HTML_OUT),
                        help=f'HTML sortie (défaut : {HTML_OUT.name})')  # 03g
    args = parser.parse_args(argv)

    src = Path(args.input)
    if not src.exists():
        print(f'Fichier introuvable : {src}', file=sys.stderr)
        return 1

    run(src, Path(args.output))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
