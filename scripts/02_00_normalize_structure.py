"""
02_00_normalize_structure.py — Orchestrateur des transformations structurelles.

Enchaîne les modules 02a → 02b → 02c → 02d → 02e sur un seul objet BeautifulSoup
en mémoire, puis écrit le HTML résultant.

Entrée  : pandoc_flattened.html  (produit par 01_00_flatten_html.py)
Chaîne  :
  02_01_flatten_nested_strong    : dissout les <strong> imbriqués
  02_02_absorb_leading           : absorbe le texte arabe/√ initial dans le premier <strong>
  02_03_wrap_bare_arabic         : enveloppe l'arabe nu restant dans <strong>
  02_04_merge_strongs            : fusionne les <strong> adjacents du même groupe
  02_05_absorb_sup               : absorbe les <sup><strong>…</strong></sup>
Sortie  : normalized.html

Note sur l'ordre : 02b doit précéder 02c car il traite le texte brut
initial avant que 02c ne l'enveloppe partiellement.

Les modules 02x_ restent autonomes (exécutables individuellement avec
--input / --output / --csv). Cet orchestrateur est le seul à connaître
l'ordre d'exécution et à les enchaîner.
L'enchaînement 01_ → 02_ → 03_ … est géré par 00_pipeline.py.
"""
from __future__ import annotations

import argparse
import sys
from importlib import import_module
from pathlib import Path

from bs4 import BeautifulSoup

ROOT    = Path(__file__).parent.parent
HTML_IN = ROOT / "docs" / "20260318_DiSBIAC_pandoc_flattened.html"
HTML_OUT = ROOT / "docs" / "20260318_DiSBIAC_normalized.html"

# Modules 02x_ (noms commençant par un chiffre → importlib requis)
_SCRIPTS = Path(__file__).parent
sys.path.insert(0, str(_SCRIPTS))
mod_a = import_module('02_01_flatten_nested_strong')
mod_b = import_module('02_02_absorb_leading')
mod_c = import_module('02_03_wrap_bare_arabic')
mod_d = import_module('02_04_merge_strongs')
mod_e = import_module('02_05_absorb_sup')


def run(src: Path, dst: Path, verbose: bool = True) -> None:
    """Applique toute la chaîne 02a→02b→02c→02d→02e et écrit dst."""
    if verbose:
        print(f'Lecture : {src}')
    soup = BeautifulSoup(src.read_text(encoding='utf-8'), 'html.parser')

    # 02a — dissoudre les <strong> imbriqués
    n = mod_a.flatten_nested_strong(soup)
    if verbose:
        print(f'  02a : {n} <strong> externes traités')

    # 02b — absorber le texte arabe/√ initial dans le premier <strong>
    n = mod_b.absorb_leading(soup)
    if verbose:
        print(f'  02b : {n} textes de tête absorbés')

    # 02c — envelopper l'arabe nu restant
    n = mod_c.wrap_bare_arabic(soup)
    if verbose:
        print(f'  02c : {n} séquences arabes wrappées')

    # 02d — fusionner les <strong> adjacents
    total = 0
    for p in soup.find_all('p'):
        total += mod_d.merge_adjacent_strongs(p, soup)
    if verbose:
        print(f'  02d : {total} fusions')

    # 02e — absorber <sup><strong>…</strong></sup>
    n = mod_e.absorb_sup(soup)
    if verbose:
        print(f'  02e : {n} <sup> absorbés')

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(str(soup), encoding='utf-8')
    if verbose:
        print(f'Sortie : {dst}')


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='02 — Normalisation structurelle (orchestrateur 02a→02b→02c→02d→02e).')
    parser.add_argument('--input', default=str(HTML_IN),
                        help=f'HTML source (défaut : {HTML_IN.name})')
    parser.add_argument('--output', default=str(HTML_OUT),
                        help=f'HTML sortie (défaut : {HTML_OUT.name})')
    args = parser.parse_args(argv)

    src = Path(args.input)
    if not src.exists():
        print(f'Fichier introuvable : {src}', file=sys.stderr)
        return 1

    run(src, Path(args.output))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
