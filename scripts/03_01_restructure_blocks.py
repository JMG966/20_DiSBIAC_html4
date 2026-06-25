#!/usr/bin/env python3
"""
03a_restructure_blocks.py
=========================

Action 1 : <blockquote> → <em>
    Renomme simplement tous les <blockquote> en <em>.
    SANS AUCUNE AUTRE CONSIDERATION.
    Le contenu intérieur (y compris les <p>) est conservé tel quel.

Action 2 : <ul><li>Séquence…</li></ul> → <p><strong>…</strong></p>
    Pour chaque <ul> dont TOUS les <li> commencent par « Séquence »,
    chaque <li> est remplacé par <p><strong>[contenu du li]</strong></p>.
    Le <ul> wrapper est supprimé.
    Les <ul> hors-séquence (introduction) sont conservés intacts.

I/O
---
    IN  : docs/20260318_DiSBIAC_normalized.html
    OUT : docs/20260318_DiSBIAC_03a.html
    CSV : travail/03a_restructure_blocks.csv
"""

import csv
from pathlib import Path
from bs4 import BeautifulSoup, Tag

# ---------------------------------------------------------------------------
# Chemins
# ---------------------------------------------------------------------------
HTML_IN  = Path('docs/20260318_DiSBIAC_normalized.html')
HTML_OUT = Path('docs/20260318_DiSBIAC_03a.html')
CSV_OUT  = Path('travail/03a_restructure_blocks.csv')


# ---------------------------------------------------------------------------
# Action 1 — blockquote → em
# ---------------------------------------------------------------------------
def convert_blockquotes(soup: BeautifulSoup) -> list[dict]:
    """
    Renomme tous les <blockquote> en <em>.
    Retourne une liste de dicts pour le CSV.
    """
    records = []
    for bq in soup.find_all('blockquote'):
        texte = bq.get_text(separator=' ', strip=True)[:100]
        vide = not texte
        bq.name = 'em'
        records.append({
            'type'   : 'blockquote→em',
            'statut' : 'vide' if vide else 'converti',
            'contenu': texte,
        })
    return records


# ---------------------------------------------------------------------------
# Action 2 — ul/li Séquence → p>strong
# ---------------------------------------------------------------------------
def convert_sequences(soup: BeautifulSoup) -> list[dict]:
    """
    Pour chaque <ul> dont TOUS les <li> commencent par « Séquence » :
      - chaque <li> → <p><strong>…</strong></p> inséré avant le <ul>
      - le <ul> est supprimé.
    Les <ul> avec au moins un <li> non-Séquence sont conservés intacts.
    Retourne une liste de dicts pour le CSV.
    """
    records = []

    for ul in soup.find_all('ul'):
        li_items = [c for c in ul.children
                    if isinstance(c, Tag) and c.name == 'li']

        # Vérifier que tous les <li> sont des Séquences
        all_seq = all(
            li.get_text(separator=' ', strip=True).startswith('Séquence')
            for li in li_items
        )

        if not all_seq:
            # Conservation : reporter dans le CSV
            for li in li_items:
                records.append({
                    'type'   : 'ul-non-seq',
                    'statut' : 'conservé',
                    'contenu': li.get_text(separator=' ', strip=True)[:120],
                })
            continue

        # Conversion : chaque <li> → <p><strong>…</strong></p>
        for li in li_items:
            texte = li.get_text(separator=' ', strip=True)
            # Créer <p><strong>…</strong></p>
            new_p      = soup.new_tag('p')
            new_strong = soup.new_tag('strong')
            # Déplacer tous les nœuds enfants du <li> dans le <strong>
            # (préserve d'éventuelles balises intérieures)
            for child in list(li.children):
                child.extract()
                new_strong.append(child)
            new_p.append(new_strong)
            ul.insert_before(new_p)
            records.append({
                'type'   : 'séquence→p>strong',
                'statut' : 'converti',
                'contenu': texte,
            })

        ul.decompose()

    return records


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> tuple[int, int]:
    html = HTML_IN.read_text(encoding='utf-8')
    soup = BeautifulSoup(html, 'html.parser')

    # --- Action 1 ---
    bq_records  = convert_blockquotes(soup)

    # --- Action 2 ---
    seq_records = convert_sequences(soup)

    # --- Écriture HTML ---
    HTML_OUT.write_text(str(soup), encoding='utf-8')

    # --- CSV ---
    CSV_OUT.parent.mkdir(exist_ok=True)
    all_records = bq_records + seq_records
    with CSV_OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['type', 'statut', 'contenu'])
        w.writeheader()
        w.writerows(all_records)

    # --- Stats ---
    n_bq_conv  = sum(1 for r in bq_records if r['statut'] == 'converti')
    n_bq_vide  = sum(1 for r in bq_records if r['statut'] == 'vide')
    n_seq      = sum(1 for r in seq_records if r['statut'] == 'converti')
    n_ul_kept  = sum(1 for r in seq_records if r['statut'] == 'conservé')

    print(f"03a | blockquote→em       : {n_bq_conv} convertis, {n_bq_vide} vides")
    print(f"03a | séquence→p>strong  : {n_seq}")
    print(f"03a | ul conservés (intro): {n_ul_kept} li dans {sum(1 for ul in soup.find_all('ul'))} ul")

    return n_bq_conv + n_bq_vide, n_seq


if __name__ == '__main__':
    main()
