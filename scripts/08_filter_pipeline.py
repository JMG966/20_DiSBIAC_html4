#!/usr/bin/env python3
"""
08_filter_pipeline.py — Point d'entrée CLI et orchestration.
Usage : python scripts/08_filter_pipeline.py [options]
        python scripts/08_filter_by_radical.py [options]  (redirecteur)
"""

from __future__ import annotations

import argparse
import importlib
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

_SCRIPTS_DIR = Path(__file__).parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

_idx     = importlib.import_module("08_01_index")
_builder = importlib.import_module("08_03_builder")

# Aliases — index
LETTER_NAMES     = _idx.LETTER_NAMES
AR_CHAR_RE       = _idx.AR_CHAR_RE
load_soup        = _idx.load_soup
build_label_index= _idx.build_label_index
to_radicals      = _idx.to_radicals
first_arabic_run = _idx.first_arabic_run
normalize_hamza  = _idx.normalize_hamza
extract_entries  = _idx.extract_entries

# Aliases — builder
build_index_html = _builder.build_index_html
generate_html    = _builder.generate_html
inject_widget    = _builder.inject_widget
remove_widget    = _builder.remove_widget

_DOCS_DIR = Path(__file__).parent.parent / "docs"

def _find_latest_corpus() -> Path:
    """Retourne le *_05.html le plus récent dans docs/."""
    candidates = sorted(_DOCS_DIR.glob("*_05.html"), key=lambda p: p.stat().st_mtime)
    if not candidates:
        raise FileNotFoundError("Aucun fichier *_05.html trouvé dans docs/")
    return candidates[-1]

DEFAULT_INPUT      = _find_latest_corpus()
DEFAULT_OUTPUT_DIR = _DOCS_DIR

def list_all_letters(soup: BeautifulSoup) -> None:
    """
    Liste toutes les lettres arabes distinctes apparaissant en première
    position de chaque lexical_entry (après stripping des diacritiques),
    avec leur fréquence.
    """
    from collections import Counter

    counter: Counter[str] = Counter()
    for div in soup.find_all("div", class_="lexical_entry", id=True):
        header_p = div.find("p", class_="lexical_entry_header")
        if header_p is None:
            continue
        strong = header_p.find("strong")
        raw_text = strong.get_text("") if strong else header_p.get_text("")
        word = first_arabic_run(raw_text)
        radicals = to_radicals(word, norm_hamza=True)
        for ch in set(radicals):  # une fois par lettre dans l'entrée
            counter[ch] += 1

    print(f"\n{'Lettre':<8} {'Translit':<8} {'Occurrences':>12}")
    print("-" * 32)
    for ch, count in sorted(counter.items(), key=lambda x: -x[1]):
        translit = LETTER_NAMES.get(ch, "?")
        print(f"  {ch:<6} {translit:<8} {count:>12}")


# ── CLI ───────────────────────────────────────────────────────────────────────


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Filtre les lexical_entry du corpus DiSBIAC par lettre radicale.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples :
  python 08_filter_by_radical.py ج
  python 08_filter_by_radical.py ق --no-norm-hamza
  python 08_filter_by_radical.py --list-letters
  python 08_filter_by_radical.py --build-index
  python 08_filter_by_radical.py --inject-widget
  python 08_filter_by_radical.py --remove-widget
        """,
    )
    parser.add_argument(
        "letter",
        nargs="?",
        help="Lettre arabe à rechercher (ex: ج, ب, ع…).",
    )
    parser.add_argument(
        "--input", "-i",
        type=Path,
        default=DEFAULT_INPUT,
        metavar="FILE",
        help=f"Fichier HTML Source (défaut : {DEFAULT_INPUT.name}).",
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        metavar="DIR",
        help=f"Répertoire de sortie (défaut : {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--no-norm-hamza",
        dest="norm_hamza",
        action="store_false",
        default=True,
        help="Désactive la normalisation des formes de hamza (أ إ آ ؤ ئ → ء).",
    )
    parser.add_argument(
        "--list-letters",
        action="store_true",
        help="Liste toutes les lettres radicales présentes dans le corpus et quitte.",
    )
    parser.add_argument(
        "--build-index",
        action="store_true",
        help="Génère docs/08_filter_by_radical.html (toutes les entrées + clavier JS).",
    )
    parser.add_argument(
        "--inject-widget",
        action="store_true",
        help="Injecte le widget de filtrage flottant dans le fichier --input.",
    )
    parser.add_argument(
        "--remove-widget",
        action="store_true",
        help="Retire le widget de filtrage du fichier --input.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.input.exists():
        print(f"[ERREUR] Fichier introuvable : {args.input}", file=sys.stderr)
        sys.exit(1)

    # ── Modes sans parsing complet ────────────────────────────────────────────
    if args.inject_widget:
        inject_widget(args.input)
        return

    if args.remove_widget:
        remove_widget(args.input)
        return

    # ── Modes avec parsing du corpus ─────────────────────────────────────────
    soup = load_soup(args.input)

    if args.list_letters:
        list_all_letters(soup)
        return

    if args.build_index:
        print("[INFO] Construction de l'index des labels parents…", file=sys.stderr)
        label_index = build_label_index(soup)
        print(f"[INFO] {len(label_index)} éléments indexés.", file=sys.stderr)
        build_index_html(soup, label_index, args.input, args.output_dir)
        return

    # ── Mode lettre unique ────────────────────────────────────────────────────
    if not args.letter:
        print(
            "[ERREUR] Fournissez une lettre arabe, --list-letters, --build-index, "
            "--inject-widget ou --remove-widget.",
            file=sys.stderr,
        )
        sys.exit(1)

    if not AR_CHAR_RE.match(args.letter):
        print(
            f"[ERREUR] '{args.letter}' n'est pas un caractère arabe valide.",
            file=sys.stderr,
        )
        sys.exit(1)

    letter = normalize_hamza(args.letter) if args.norm_hamza else args.letter

    print("[INFO] Construction de l'index des labels parents…", file=sys.stderr)
    label_index = build_label_index(soup)
    print(f"[INFO] {len(label_index)} éléments indexés.", file=sys.stderr)

    print(f"[INFO] Extraction des entrées pour « {args.letter} » …", file=sys.stderr)
    results = extract_entries(soup, letter, label_index, norm_hamza=args.norm_hamza)

    if not results:
        print(f"[INFO] Aucune entrée trouvée pour la lettre « {args.letter} ».", file=sys.stderr)
        return

    html_content = generate_html(results, args.letter, args.norm_hamza, args.input)

    translit = LETTER_NAMES.get(letter, letter)
    safe_translit = re.sub(r"[^\w]", "_", translit)
    out_path = args.output_dir / f"08_filter_by_radical_{safe_translit}.html"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_content, encoding="utf-8")
    print(f"[OK] Rapport généré : {out_path}", file=sys.stderr)
    print(str(out_path))


if __name__ == "__main__":
    main()
