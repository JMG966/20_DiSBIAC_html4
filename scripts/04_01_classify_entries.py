"""
04_01_classify_entries.py — Classification initiale des entrées DiSBIAC

Lit docs/20260325_DiSBIAC_04.html et classe chaque div.lexical_entry en :

  1. Racines explicites : le <strong> du header contient √ (U+221A)
     → travail/resolus/04_01a_racine_explicite.csv
     Ces entrées ont leur racine déjà marquée dans l'ODT par l'auteur.

  2. Emprunts : le texte complet de l'entrée contient un marqueur de
     langue étrangère (liste dans les_refs/foreign_languages_markers.txt)
     → travail/04_01b_emprunts.csv
     Ces entrées n'ont pas de racine arabe morphologique.

Ces deux fichiers servent de listes d'exclusion pour 04_02_extract_entries.py.
Ils doivent être régénérés si le HTML source est modifié.

Entrée  : docs/20260325_DiSBIAC_04.html
          les_refs/foreign_languages_markers.txt
Sorties : travail/resolus/04_01a_racine_explicite.csv
          travail/resolus/04_01b_emprunts.csv
          travail/residuels/04_01c_residuel.csv

Colonnes des deux CSV :
  id            — id du div.lexical_entry (ex. f1-q1-s1-x1)
  mot_ar        — premier mot arabe extrait du <strong> du header
  translit      — translittération extraite du <strong>
  lexical_entry — texte complet de l'entrée (fn-tip supprimés)
"""
import csv
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup
from bs4.element import NavigableString

ROOT    = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from _01_norm import normalise_ar, normalise_tr

def _latest_04() -> Path:
    candidates = sorted((ROOT / 'docs').glob('*_04.html'), key=lambda p: p.stat().st_mtime)
    if not candidates:
        raise FileNotFoundError('Aucun fichier *_04.html trouvé dans docs/')
    return candidates[-1]

HTML_IN      = _latest_04()
MARKERS_FILE = ROOT / 'les_refs' / 'foreign_languages_markers.txt'
CSV_SQRT     = ROOT / 'travail' / 'resolus'   / '04_01a_racine_explicite.csv'
CSV_EMPRUNTS = ROOT / 'travail' / 'resolus'   / '04_01b_emprunts.csv'
CSV_RESIDUEL = ROOT / 'travail' / 'residuels' / '04_01c_residuel.csv'

SQRT_CHAR = '√'
AR_RE     = re.compile(r'[\u0600-\u06FF][\u0600-\u06FF\u064B-\u065F]*')
LATIN_RE  = re.compile(
    r'[A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u02BE\u02BF\u02BC]'
    r'[A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u02BE\u02BF\u02BC0-9]*'
)

FIELDNAMES = [
    'id', 'mot_ar', 'mot_ar_norm',
    'quad_struct', 'racine_ar', 'alif_pos',
    'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
    'racine_decidee', 'type_forme', 'notes',
]


# ── Chargement des marqueurs de langues étrangères ────────────────────────────

def load_markers(path: Path) -> list[str]:
    """Extrait les chaînes entre guillemets du fichier de marqueurs."""
    markers = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or line.startswith('FOREIGN'):
            continue
        parts = line.split('"')
        for i in range(1, len(parts), 2):
            m = parts[i].strip()
            if m:
                markers.append(m)
    return markers


# ── Extraction du texte propre ────────────────────────────────────────────────

def strip_tooltips(div) -> str:
    """Texte du div sans les fn-tip."""
    d = BeautifulSoup(str(div), 'html.parser')
    for tip in d.find_all(class_='fn-tip'):
        tip.decompose()
    return re.sub(r'\s+', ' ', d.get_text(' ', strip=True)).strip()


def parse_strong(strong) -> tuple[str, str, str]:
    """
    Extrait depuis le premier <strong> du header :
      mot_ar   — premier mot arabe
      translit — premier mot latin suivant le mot arabe
      tanween  — tanween détecté (an/in/un ou vide)
    Retourne ('', '', '') si pas de mot arabe.
    """
    if not strong:
        return '', '', ''

    # Détecter tanween via <sup>an</sup> ou <sup>in</sup>
    tanween = ''
    sup = strong.find('sup')
    if sup and sup.get_text(strip=True) in ('an', 'in', 'un'):
        text_before = ''
        for node in strong.children:
            if node == sup:
                break
            if isinstance(node, NavigableString):
                text_before += str(node)
        text_before = re.sub(r'\s+', ' ', text_before).strip()
        ar_m_tw = re.search(
            r'([\u0600-\u06FF][\u0600-\u06FF\u064B-\u065F]*)\s+'
            r'([A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u02BE\u02BF][^\s]*)\s*$',
            text_before)
        if ar_m_tw:
            tanween = sup.get_text(strip=True)

    # Texte brut sans fn-tip ni sup
    d = BeautifulSoup(str(strong), 'html.parser')
    for tip in d.find_all(class_='fn-tip'):
        tip.decompose()
    for s in d.find_all('sup'):
        s.decompose()
    raw = re.sub(r'\s+', ' ', d.get_text(' ', strip=True)).strip()

    ar_m = AR_RE.search(raw)
    if not ar_m:
        return '', '', ''
    mot_ar = ar_m.group(0)

    # Translittération : premier mot latin après le mot arabe
    # (en ignorant le √ éventuel)
    rest = raw[ar_m.end():].lstrip(' ,;–—\u00a0√')
    lat_m = LATIN_RE.match(rest.lstrip())
    translit = lat_m.group(0) if lat_m else ''

    return mot_ar, translit, tanween


# ── Point d'entrée ────────────────────────────────────────────────────────────

def run(html_path: str | None = None) -> None:
    html_in = Path(html_path) if html_path else HTML_IN
    # ── Marqueurs de langues étrangères ──────────────────────────────────────
    markers = load_markers(MARKERS_FILE)
    print(f'Marqueurs de langues étrangères : {len(markers)} chargés')

    # ── Parsing HTML ─────────────────────────────────────────────────────────
    print(f'Lecture du HTML : {html_in.name} …')
    soup = BeautifulSoup(html_in.read_text(encoding='utf-8'), 'html.parser')
    paragraphs = soup.find_all('p', class_='lexical_entry_header')
    print(f'  {len(paragraphs)} entrées trouvées dans le HTML')

    sqrt_rows     = []   # entrées avec √ dans le <strong>
    emprunt_rows  = []   # entrées avec marqueur de langue étrangère
    residuel_rows = []   # toutes les autres → entrée de 04_02_extract_entries.py
    n_both        = 0    # entrées dans les deux catégories (info)

    for p in paragraphs:
        div = p.find_parent('div', class_='lexical_entry')
        if not div:
            continue
        entry_id = str(div.get('id', ''))
        strong   = p.find('strong')

        # Texte brut du <strong> pour détecter √
        strong_raw = strong.get_text(' ', strip=True) if strong else ''
        has_sqrt   = SQRT_CHAR in strong_raw

        # Texte complet de l'entrée pour détecter les marqueurs d'emprunt
        lexical_entry = strip_tooltips(div)
        has_marker    = any(m in lexical_entry for m in markers)

        mot_ar, translit, tanween = parse_strong(strong)

        if has_sqrt and has_marker:
            n_both += 1

        mot_ar_norm   = normalise_ar(mot_ar, translit, tanween) if mot_ar else ''
        translit_norm = normalise_tr(translit) if translit else ''
        base_row = {
            'id': entry_id, 'mot_ar': mot_ar, 'mot_ar_norm': mot_ar_norm,
            'quad_struct': '', 'racine_ar': '', 'alif_pos': '',
            'pattern_yaml_norm': '', 'translit': translit,
            'translit_norm': translit_norm, 'lexical_entry': lexical_entry,
            'racine_decidee': '', 'type_forme': '', 'notes': '',
        }
        if has_sqrt:
            sqrt_rows.append(base_row)
        elif has_marker:
            # Un emprunt avec √ est déjà classé en racine explicite ;
            # l'inclure aussi dans les emprunts créerait un doublon.
            emprunt_rows.append(base_row)
        else:
            residuel_rows.append(base_row)

    # ── Écriture des trois fichiers ──────────────────────────────────────────
    for path, rows in [
        (CSV_SQRT,     sqrt_rows),
        (CSV_EMPRUNTS, emprunt_rows),
        (CSV_RESIDUEL, residuel_rows),
    ]:
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=FIELDNAMES, quoting=csv.QUOTE_ALL)
            w.writeheader()
            w.writerows(rows)

    print()
    print('=== RÉSULTATS ===')
    print(f'  04_01a_racine_explicite.csv : {len(sqrt_rows):>6} entrées  (√ dans <strong>)')
    print(f'  04_01b_emprunts.csv         : {len(emprunt_rows):>6} entrées  (marqueur langue étrangère)')
    if n_both:
        print(f'  dont {n_both} avec √ ET marqueur → classés dans 04_01a uniquement')
    print(f'  04_01c_residuel.csv         : {len(residuel_rows):>6} entrées  (à traiter par 04_02)')
    total_excl = len(sqrt_rows) + len(emprunt_rows)
    print(f'  Total exclusions            : {total_excl:>6} entrées')


if __name__ == '__main__':
    run()
