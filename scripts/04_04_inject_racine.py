"""
04_04_inject_racine.py — Injection de √racine dans 20260325_DiSBIAC_04.html

Prérequis : 04_02_extract_entries.py doit avoir été exécuté.

Pour chaque entrée de travail/resolus/04_02_resolus.csv où racine != '' :
  - Localise le div.lexical_entry par son id
  - Dans le premier <strong> du header, trouve la translittération
  - Insère ' √{racine}' immédiatement après la translittération

Pour chaque entrée où type_forme == 'emprunt' (racine vide ou non) :
  - Ajoute l'attribut data-type="emprunt" sur le div.lexical_entry (marqueur
    invisible utilisable pour filtrage/requête ultérieure)
  - Le texte visible n'est pas modifié pour les emprunts sans racine

Entrée  : docs/20260325_DiSBIAC_04.html
          travail/resolus/04_02_resolus.csv  (généré par 04_02_extract_entries.py)
Sortie  : docs/20260325_DiSBIAC_04.html  (sur place)
"""
import csv
import re
import sys
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

ROOT    = Path(__file__).resolve().parent.parent

def _latest_04() -> Path:
    candidates = sorted((ROOT / 'docs').glob('*_04.html'), key=lambda p: p.stat().st_mtime)
    if not candidates:
        raise FileNotFoundError('Aucun fichier *_04.html trouvé dans docs/')
    return candidates[-1]

HTML_IO = _latest_04()
CSV_IN  = ROOT / 'travail' / 'resolus' / '04_02_resolus.csv'

# ── Regex pour trouver translit comme mot entier ──────────────────────────────
# Caractères latins étendus utilisés dans la translittération DIN 31635

_LATIN = r'[A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u02BE\u02BF\u02BC]'


def make_pat(translit: str) -> re.Pattern:
    """Pattern : translit comme mot entier (non suivi d'une lettre latine)."""
    return re.compile(re.escape(translit) + r'(?!' + _LATIN + r')')


# ── Point d'entrée ────────────────────────────────────────────────────────────

def run(html_io: Path | None = None) -> None:
    """Injecte √racine dans chaque entrée lexicale du HTML (sur place)."""
    html_io = html_io or HTML_IO

    # ── Chargement du CSV ────────────────────────────────────────────────────
    entries: dict  = {}   # id → (translit_or_ar, racine, use_ar)
    emprunts: set  = set()  # ids avec type_forme == 'emprunt'
    with open(CSV_IN, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            eid       = row['id']
            racine    = row.get('racine_decidee') or row.get('racine', '')
            type_forme = row.get('type_forme', '').strip()
            if type_forme == 'emprunt':
                emprunts.add(eid)
            if racine:
                if row['translit']:
                    entries[eid] = (row['translit'], racine, False)
                elif row['mot_ar']:
                    entries[eid] = (row['mot_ar'], racine, True)
            elif type_forme == 'emprunt':
                # Emprunt sans racine : ancre pour le data-type uniquement, pas d'insertion visible
                if row['translit']:
                    entries[eid] = (row['translit'], '', False)
                elif row['mot_ar']:
                    entries[eid] = (row['mot_ar'], '', True)

    n_by_tr  = sum(1 for v in entries.values() if not v[2])
    n_by_ar  = sum(1 for v in entries.values() if v[2])
    n_empr   = len(emprunts)
    print(f'{len(entries)} entrées à traiter ({n_by_tr} ancre translit, {n_by_ar} ancre mot_ar, {n_empr} emprunts)')

    # ── Parsing HTML ─────────────────────────────────────────────────────────
    print(f'Lecture de {html_io.name} …')
    html_text = html_io.read_text(encoding='utf-8')
    soup = BeautifulSoup(html_text, 'html.parser')
    print('  Parse terminé.')

    # ── Injection ────────────────────────────────────────────────────────────
    n_ok        = 0
    n_no_node   = 0
    n_no_div    = 0
    n_empr_mark = 0

    divs = soup.find_all('div', class_='lexical_entry')
    print(f'  {len(divs)} div.lexical_entry trouvés')

    for div in divs:
        entry_id = div.get('id', '')

        # ── Marqueur invisible emprunt (data-type) ────────────────────────
        if entry_id in emprunts:
            div['data-type'] = 'emprunt'
            n_empr_mark += 1

        if entry_id not in entries:
            continue

        translit_or_ar, racine, use_ar = entries[entry_id]
        insert_str = (' √' + racine) if racine else None

        # Premier <strong> du header
        header = div.find('p', class_='lexical_entry_header')
        if not header:
            n_no_div += 1
            continue
        strong = header.find('strong')
        if not strong:
            n_no_div += 1
            continue

        if use_ar:
            pat = re.compile(re.escape(translit_or_ar))
        else:
            pat = make_pat(translit_or_ar)
        inserted = False

        # Si emprunt sans racine : data-type déjà posé, pas d'insertion textuelle
        if insert_str is None:
            continue

        # ── Si un √ existe déjà dans ce strong, remplacer la valeur ─────────
        strong_text = strong.get_text()
        if '√' in strong_text:
            # Remplacer √ancienne_racine par √nouvelle dans tous les nœuds texte du strong
            for node in list(strong.descendants):
                if not isinstance(node, NavigableString):
                    continue
                text = str(node)
                if '√' in text:
                    new_text = re.sub(r'√\S+', insert_str.strip(), text)
                    if new_text != text:
                        node.replace_with(NavigableString(new_text))
            n_ok += 1
            continue

        # Parcourir les nœuds texte DIRECTS du strong (pas les fn-ref/fn-tip)
        for node in list(strong.children):
            if not isinstance(node, NavigableString):
                continue
            text = str(node)
            m = pat.search(text)
            if not m:
                continue
            # Position d'insertion : après ".X" (indice numérique) si présent
            insert_pos = m.end()
            after = text[insert_pos:]
            if after and after[0] == '.' and len(after) > 1 and after[1].isdigit():
                insert_pos += 2
                after = text[insert_pos:]
            # Si le reste du nœud est vide/blanc et le nœud suivant est <sup>,
            # insérer √racine APRÈS le <sup>
            next_sib = node.next_sibling
            if after.strip() == '' and isinstance(next_sib, Tag) and next_sib.name == 'sup':
                next_sib.insert_after(NavigableString(insert_str))
            else:
                new_text = text[:insert_pos] + insert_str + text[insert_pos:]
                node.replace_with(NavigableString(new_text))
            inserted = True
            n_ok += 1
            break

        if not inserted:
            n_no_node += 1

    print(f'  Injectés   : {n_ok}')
    print(f'  Emprunts marqués (data-type) : {n_empr_mark}')
    print(f'  Non trouvés (translit absent du nœud texte) : {n_no_node}')
    print(f'  Sans div/header/strong : {n_no_div}')

    # ── Sauvegarde avant écriture ─────────────────────────────────────────────
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup = html_io.with_name(html_io.stem + f'_bak_{timestamp}' + html_io.suffix)
    backup.write_text(html_text, encoding='utf-8')
    print(f'Sauvegarde : {backup.name}')

    # ── Écriture ─────────────────────────────────────────────────────────────
    print(f'Écriture de {html_io.name} …')
    html_io.write_text(str(soup), encoding='utf-8')
    print('Terminé.')


if __name__ == '__main__':
    run()
