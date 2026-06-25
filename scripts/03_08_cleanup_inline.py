#!/usr/bin/env python3
"""
03h_cleanup_inline.py
======================

Nettoyage structural final du HTML.

Opérations (dans cet ordre) :
    1. Fusion des <em> adjacents (séparés par rien ou espaces seuls)
       → insère un espace si nécessaire à la jonction
    2. Suppression des balises inline vides (<strong>, <em>)
       → remplacé par un espace si les voisins sont tous deux des mots
    3. Suppression des <p> consécutifs en double (texte normalisé identique)

I/O
---
    IN  : docs/20260318_DiSBIAC_03g.html
    OUT : docs/20260318_DiSBIAC_03h.html
    CSV : travail/03h_cleanup_inline.csv
"""

import csv
from pathlib import Path
from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

HTML_IN  = Path('docs/20260318_DiSBIAC_03g.html')
HTML_OUT = Path('docs/20260318_DiSBIAC_03h.html')
CSV_OUT  = Path('travail/03h_cleanup_inline.csv')


# ── Helpers ───────────────────────────────────────────────────────────────────

def _skip_ws(node):
    """Saute les nœuds texte contenant uniquement des espaces."""
    while node is not None and isinstance(node, NavigableString) and not str(node).strip():
        node = node.next_sibling
    return node


def _edge_char(node, first: bool) -> str:
    """Retourne le premier (first=True) ou dernier caractère non-vide d'un voisin."""
    if node is None:
        return ''
    s = str(node) if isinstance(node, NavigableString) else node.get_text()
    s = s.strip()
    return (s[0] if first else s[-1]) if s else ''


# ── Opération 1 : fusion des <em> adjacents ───────────────────────────────────

def merge_adjacent_em(soup: BeautifulSoup) -> list[dict]:
    """Fusionne les <em> consécutifs (séparés uniquement par des espaces)."""
    records = []
    for tag in list(soup.find_all('em')):
        if tag.parent is None:
            continue
        nxt = _skip_ws(tag.next_sibling)
        if not isinstance(nxt, Tag) or nxt.name != 'em':
            continue
        if tag.attrs != nxt.attrs:
            continue

        before = str(tag)[:80]
        # Insérer un espace à la jonction si nécessaire
        left  = tag.get_text('', strip=True)
        right = nxt.get_text('', strip=True)
        if left and right and not left[-1].isspace() and not right[0].isspace():
            tag.append(' ')

        for child in list(nxt.contents):
            tag.append(child.extract() if hasattr(child, 'extract') else child)
        nxt.decompose()

        records.append({
            'opération': 'merge_em',
            'avant'    : before,
            'après'    : str(tag)[:80],
        })
    return records


# ── Opération 2 : suppression des balises inline vides ───────────────────────

def remove_empty_inline(soup: BeautifulSoup) -> list[dict]:
    """Supprime les <strong> et <em> vides."""
    records = []
    for name in ('strong', 'em'):
        for t in list(soup.find_all(name)):
            if t.parent is None:
                continue
            if t.get_text(strip=True):
                continue
            # Balise vide ou ne contenant que des espaces
            before = str(t)
            left  = _edge_char(t.previous_sibling, first=False)
            right = _edge_char(t.next_sibling,     first=True)
            if t.get_text():
                # Contenait des espaces : les préserver
                t.replace_with(NavigableString(' '))
                après = ' '
            elif left and right and left[-1:].isalnum() and right[:1].isalnum():
                t.replace_with(NavigableString(' '))
                après = ' '
            else:
                t.decompose()
                après = '(supprimé)'
            records.append({
                'opération': f'remove_empty_{name}',
                'avant'    : before[:80],
                'après'    : après,
            })
    return records


# ── Opération 3 : suppression des <p> consécutifs en double ──────────────────

def remove_duplicate_paragraphs(soup: BeautifulSoup) -> list[dict]:
    """Supprime les <p> consécutifs dont le texte normalisé est identique."""
    records = []
    prev_txt = None
    for p in list(soup.find_all('p')):
        if p.parent is None:
            continue
        txt = ' '.join(p.get_text(separator=' ', strip=True).split())
        if not txt:
            # <p> vide : supprimer sauf s'il contient une image
            if p.find('img') or p.find('svg'):
                prev_txt = None
                continue
            p.decompose()
            records.append({'opération': 'remove_empty_p', 'avant': str(p)[:80], 'après': '(supprimé)'})
            prev_txt = None
            continue
        if txt == prev_txt:
            records.append({'opération': 'remove_dup_p', 'avant': txt[:80], 'après': '(supprimé)'})
            p.decompose()
        else:
            prev_txt = txt
    return records


# ── Fonction principale ───────────────────────────────────────────────────────

def cleanup_inline(soup: BeautifulSoup) -> dict[str, list[dict]]:
    """Applique les 3 opérations. Retourne un dict opération → records."""
    merge_records = []
    empty_records = []

    # Alterner fusion et suppression des vides jusqu'à stabilisation,
    # car chaque opération peut créer de nouveaux cas pour l'autre.
    while True:
        # Fusionner les <em> adjacents
        while True:
            r = merge_adjacent_em(soup)
            merge_records.extend(r)
            if not r:
                break

        # Supprimer les balises inline vides
        r = remove_empty_inline(soup)
        empty_records.extend(r)

        # Si la suppression n'a rien produit, on est stable
        if not r:
            break

    # Supprimer les <p> doublons (une seule passe suffit)
    dup_records = remove_duplicate_paragraphs(soup)

    return {
        'merge_em'  : merge_records,
        'empty'     : empty_records,
        'dup_p'     : dup_records,
    }


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    import sys, os
    root = Path(__file__).resolve().parent.parent
    os.chdir(root)

    if not HTML_IN.exists():
        print(f'Fichier introuvable : {HTML_IN}', file=sys.stderr)
        return 1

    soup = BeautifulSoup(HTML_IN.read_text(encoding='utf-8'), 'html.parser')
    results = cleanup_inline(soup)

    HTML_OUT.write_text(str(soup), encoding='utf-8')

    all_records = []
    for recs in results.values():
        all_records.extend(recs)

    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    with CSV_OUT.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=['opération', 'avant', 'après'],
            quoting=csv.QUOTE_ALL,
        )
        writer.writeheader()
        writer.writerows(all_records)

    print('03h | cleanup_inline :')
    print(f'      merge_em (fusions)        : {len(results["merge_em"])}')
    print(f'      remove_empty (inline)     : {len(results["empty"])}')
    print(f'      remove_dup_p              : {len(results["dup_p"])}')
    print(f'  → {HTML_OUT}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
