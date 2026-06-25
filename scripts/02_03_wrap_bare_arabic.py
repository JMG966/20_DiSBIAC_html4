"""
02c_wrap_bare_arabic.py — Envelopper les mots arabes nus dans <strong>.

Passe globale : tout nœud texte contenant des caractères arabes et n'étant
PAS déjà descendant d'un <strong> est découpé, chaque séquence arabe étant
enveloppée dans un <strong>.

Prérequis : 02a_flatten_nested_strong doit avoir été appliqué avant,
afin que l'arabe contenu dans des <strong> imbriqués soit correctement
visible (sans le 02a, cet arabe serait ignoré car déjà dans un <strong>
externe).

Exemple :
  Avant : <p>texte وأج suite</p>
  Après : <p>texte <strong>وأج</strong> suite</p>

Utilisable :
  - comme module importé : wrap_bare_arabic(soup) → int
  - en autonome avec --csv pour produire le diagnostic
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

from _02_utils import AR, AR_SEQ

ROOT     = Path(__file__).parent.parent
HTML_IN  = ROOT / "docs" / "20260318_DiSBIAC_02b.html"
HTML_OUT = ROOT / "docs" / "20260318_DiSBIAC_02c.html"
CSV_OUT  = ROOT / "travail" / "02c_wrap_bare_arabic.csv"


def wrap_bare_arabic(soup: BeautifulSoup, log: list[dict] | None = None) -> int:
    """
    Parcourt tous les nœuds texte du document.
    Ceux qui contiennent de l'arabe et ne sont pas dans un <strong>
    sont découpés : chaque séquence arabe est enveloppée dans <strong>.

    Si `log` est fourni (liste), chaque wrapping y ajoute un dict
    avec les colonnes du CSV diagnostic.

    Retourne le nombre de séquences arabes wrappées.
    """
    count = 0
    for text_node in list(soup.find_all(string=True)):
        text = str(text_node)
        if not AR.search(text):
            continue
        # Déjà dans un <strong> → ignorer
        if any(isinstance(a, Tag) and a.name == 'strong'
               for a in text_node.parents):
            continue

        # Découper : indices pairs = non-arabe, impairs = arabe (capture group)
        parts = AR_SEQ.split(text)
        if len(parts) <= 1:
            continue

        new_nodes: list = []
        for idx, part in enumerate(parts):
            if not part:
                continue
            if idx % 2 == 1:  # séquence arabe capturée
                tag = soup.new_tag('strong')
                tag.string = part
                new_nodes.append(tag)
                count += 1
                # Log pour le CSV diagnostic
                if log is not None:
                    # Contexte : 30 car. avant / après dans le texte original
                    ar_start = text.find(part)
                    ctx_before = text[max(0, ar_start - 30):ar_start]
                    ctx_after  = text[ar_start + len(part):ar_start + len(part) + 30]
                    # Identifier le <p> parent
                    p_parent = text_node.find_parent('p')
                    p_id = ''
                    if p_parent:
                        p_id = p_parent.get('id', '')
                        if not p_id:
                            # Utiliser le début du texte du <p> comme identifiant
                            p_id = p_parent.get_text('')[:60].strip()
                    log.append({
                        'n': count,
                        'p_id': p_id,
                        'arabe': part,
                        'ctx_avant': ctx_before,
                        'ctx_apres': ctx_after,
                    })
            else:
                new_nodes.append(NavigableString(part))

        # Remplacement du nœud texte original par la séquence de nouveaux nœuds
        for node in new_nodes[:-1]:
            text_node.insert_before(node)
        text_node.replace_with(new_nodes[-1])

    return count


# ── CLI autonome (diagnostic) ────────────────────────────────────────────────

def main(argv=None):
    parser = argparse.ArgumentParser(
        description='02b — Enveloppe les mots arabes nus dans <strong>.')
    parser.add_argument('--input', default=str(HTML_IN),
                        help=f'HTML source (défaut : {HTML_IN.name})')
    parser.add_argument('--output', default=str(HTML_OUT),
                        help=f'HTML sortie (défaut : {HTML_OUT.name})')
    parser.add_argument('--csv', action='store_true',
                        help='Produit le CSV diagnostic dans travail/')
    args = parser.parse_args(argv)

    src = Path(args.input)
    if not src.exists():
        print(f'❌  Fichier introuvable : {src}', file=sys.stderr)
        return 1

    print(f'Lecture : {src}')
    soup = BeautifulSoup(src.read_text(encoding='utf-8'), 'html.parser')


    log: list[dict] = []
    n = wrap_bare_arabic(soup, log=log if args.csv else None)
    print(f'Séquences arabes wrappées : {n}')

    if args.csv:
        CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(CSV_OUT, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=['n', 'p_id', 'arabe', 'ctx_avant', 'ctx_apres'])
            w.writeheader()
            w.writerows(log)
        print(f'CSV diagnostic : {CSV_OUT}  ({len(log)} lignes)')

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(str(soup), encoding='utf-8')
    print(f'Sortie : {out}')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
