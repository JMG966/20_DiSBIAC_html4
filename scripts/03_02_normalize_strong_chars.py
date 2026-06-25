#!/usr/bin/env python3
"""
03b_normalize_strong_chars.py
==============================

Normalise les caractères dans TOUS les nœuds texte descendants de <strong>.

Opérations (dans cet ordre) :
    1. NFC — normalisation Unicode des diacritiques arabes
    2. U+201B ‛ → U+02BF ʿ  (ayin DIN)
    3. U+2019 ' → U+02BE ʾ  (hamza DIN)

Non traités (signalés dans le CSV mais non modifiés) :
    - U+0027 ' ASCII apostrophe
    - U+2018 ' LEFT SINGLE QUOTATION MARK

I/O
---
    IN  : docs/20260318_DiSBIAC_03a.html
    OUT : docs/20260318_DiSBIAC_03b.html
    CSV : travail/03b_normalize_strong_chars.csv
"""

import csv
import unicodedata
import re
from pathlib import Path
from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

HTML_IN  = Path('docs/20260318_DiSBIAC_03a.html')
HTML_OUT = Path('docs/20260318_DiSBIAC_03b.html')
CSV_OUT  = Path('travail/03b_normalize_strong_chars.csv')

SUBSTITUTIONS = [
    ('\u201B', '\u02BF', 'U+201B→ʿ'),   # ‛ → ʿ  ayin DIN
    ('\u2019', '\u02BE', 'U+2019→ʾ'),   # ' → ʾ  hamza DIN
]

NON_TRAITES = [
    ('\u0027', "U+0027 ASCII apostrophe"),
    ('\u2018', "U+2018 LEFT SINGLE QUOTATION MARK"),
]

AR_START = re.compile(r'^[\u0600-\u06FF]')


def is_in_strong(node) -> bool:
    return any(isinstance(p, Tag) and p.name == 'strong' for p in node.parents)


def build_entry_index(soup: BeautifulSoup) -> dict:
    """
    Construit un dict : id(tag_toplevel) → entrée lexicale (texte du dernier <p>
    arabe précédant ce tag dans le body).
    """
    body = soup.find('body') or soup
    top_children = [c for c in body.children if isinstance(c, Tag)]
    index = {}
    last_ar_p = '(non trouvé)'
    for c in top_children:
        index[id(c)] = last_ar_p
        if c.name == 'p':
            txt = c.get_text(separator=' ', strip=True)
            if AR_START.match(txt):
                last_ar_p = txt
    return index


def get_toplevel_ancestor(node, body) -> Tag:
    """Remonte jusqu'à l'enfant direct du body."""
    ancestor = node
    while ancestor.parent and ancestor.parent is not body:
        ancestor = ancestor.parent
    return ancestor


def normalize_strong_chars(soup: BeautifulSoup) -> list[dict]:
    records = []
    body = soup.find('body') or soup
    entry_index = build_entry_index(soup)

    for node in soup.find_all(string=True):
        if not is_in_strong(node):
            continue

        # Entrée lexicale parente
        ancestor = get_toplevel_ancestor(node, body)
        entree = entry_index.get(id(ancestor), '(non trouvé)')

        original = str(node)
        current  = original

        # 1. NFC
        nfc = unicodedata.normalize('NFC', current)
        if nfc != current:
            records.append({
                'entree_lexicale': entree,
                'operation': 'NFC',
                'statut'   : 'modifié',
                'avant'    : current,
                'après'    : nfc,
            })
            current = nfc

        # 2. Substitutions
        for src, dst, label in SUBSTITUTIONS:
            if src in current:
                n = current.count(src)
                new = current.replace(src, dst)
                records.append({
                    'entree_lexicale': entree,
                    'operation': label,
                    'statut'   : f'{n} occurrence(s)',
                    'avant'    : current,
                    'après'    : new,
                })
                current = new

        # Appliquer si modifié
        if current != original:
            node.replace_with(NavigableString(current))

        # 3. Signaler les non-traités
        for ch, label in NON_TRAITES:
            if ch in current:
                n = current.count(ch)
                records.append({
                    'entree_lexicale': entree,
                    'operation': f'NON_TRAITE {label}',
                    'statut'   : f'{n} occurrence(s)',
                    'avant'    : current,
                    'après'    : '',
                })

    return records


def main():
    html = HTML_IN.read_text(encoding='utf-8')
    soup = BeautifulSoup(html, 'html.parser')

    records = normalize_strong_chars(soup)

    HTML_OUT.write_text(str(soup), encoding='utf-8')

    CSV_OUT.parent.mkdir(exist_ok=True)
    with CSV_OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['entree_lexicale', 'operation', 'statut', 'avant', 'après'],
                           quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(records)

    # Stats
    n_nfc   = sum(1 for r in records if r['operation'] == 'NFC')
    n_201b  = sum(1 for r in records if r['operation'] == 'U+201B→ʿ')
    n_2019  = sum(1 for r in records if r['operation'] == 'U+2019→ʾ')
    n_nt    = sum(1 for r in records if r['operation'].startswith('NON_TRAITE'))

    print(f"03b | NFC                 : {n_nfc} nœuds modifiés")
    print(f"03b | U+201B→ʿ           : {n_201b} nœuds")
    print(f"03b | U+2019→ʾ           : {n_2019} nœuds")
    print(f"03b | non traités signalés: {n_nt}")


if __name__ == '__main__':
    main()
