"""
match_rouge.py — Croise les_refs/scan_complet.csv (rouge, bookmark) avec
                  docs/20260325_DiSBIAC_04.html.

Reconstruction du mot arabe depuis le chemin complet :
  "Entry - ا / ء / ب / ر / ا / ه / ي / م"
  → supprimer "Entry - ", split " / ", drop premier segment (lettre de classement)
  → jointure → "ءبراهيم" (ا conservé)

Clé de comparaison : normalise_ar(mot_reconstruit) == normalise_ar(premier_mot_ar_strong)

Sortie : travail/rouge_matches.csv — même format que 04_01c_residuel.csv
"""
import csv
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))

from _01_norm import normalise_ar

AR_TOKEN   = re.compile(r'[\u0600-\u06FF]+')
SQRT_CHAR  = '√'
SUP_TANWEEN = re.compile(r'^(an|in|un)$')

SCAN_CSV       = ROOT / 'les_refs' / 'scan_complet.csv'
HTML           = ROOT / 'docs' / '20260325_DiSBIAC_04.html'
OUTPUT         = ROOT / 'travail' / 'rouge_matches.csv'
OUTPUT_HORS    = ROOT / 'travail' / 'rouge_hors_perimetre.csv'
DIAG           = ROOT / 'travail' / 'rouge_diag.txt'

FIELDNAMES = ['id', 'mot_ar', 'translit', 'tanween', 'lexical_entry']

def chemin_to_mot(chemin: str) -> str:
    """Reconstruit le mot arabe depuis le chemin complet.

    "Entry - ا / ء / ب / ر / ا / ه / ي / م"
    → supprimer préfixe "Entry - (éventuels harakāt)",
      split " / ", drop premier segment, join.
    """
    ch = re.sub(r'^[\u0600-\u06FF\s]*Entry\s*-\s*', '', chemin)
    parts = [p.strip() for p in ch.split(' / ') if p.strip()]
    return ''.join(parts[1:]) if len(parts) > 1 else ''

def key(s: str) -> str:
    return normalise_ar(s)

# ── Charger les rouge/bookmark de scan_complet.csv ───────────────────────────
# type='bookmark' = nœud feuille avec étoile = entrée complète
rouge_entries: list[dict] = []   # {mot_reconstruit, chemin_original}
with open(SCAN_CSV, encoding='utf-8') as f:
    for row in csv.DictReader(f):
        if row['couleur_type'] == 'rouge' and row['type'] == 'bookmark':
            mot = chemin_to_mot(row['chemin'])
            if mot:
                rouge_entries.append({'mot': mot, 'chemin': row['chemin'], 'key': key(mot)})

print(f"Entrées rouge/bookmark dans scan_complet.csv : {len(rouge_entries)}")
rouge_keys: dict[str, str] = {e['key']: e['mot'] for e in rouge_entries}  # key → mot
print(f"Clés distinctes                              : {len(rouge_keys)}")

# ── Parser le HTML ────────────────────────────────────────────────────────────
with open(HTML, encoding='utf-8') as f:
    soup = BeautifulSoup(f, 'html.parser')

def strip_tooltips(tag):
    for t in tag.find_all(class_='fn-tip'):
        t.decompose()
    return tag.get_text()

matched_rows  = []
matched_keys  = set()

entry_id_counter = 0
for p in soup.find_all('p'):
    strong = p.find('strong')
    if not strong:
        continue
    strong_text = strong.get_text()
    if not AR_TOKEN.search(strong_text):
        continue
    if SQRT_CHAR in strong_text:
        continue

    m = AR_TOKEN.search(strong_text)
    if not m:
        continue
    mot_ar = m.group(0)
    k = key(mot_ar)

    if k not in rouge_keys:
        continue

    entry_id_counter += 1
    lexical_entry = strip_tooltips(p)

    rest = strong_text[m.end():].strip()
    translit_m = re.match(r'([^\s\u0600-\u06FF]+)', rest)
    translit = translit_m.group(1).strip() if translit_m else ''

    sup = strong.find('sup')
    tanween = sup.get_text().strip() if sup and SUP_TANWEEN.match(sup.get_text().strip()) else ''

    matched_rows.append({
        'id': f'rouge-{entry_id_counter:04d}',
        'mot_ar': mot_ar,
        'translit': translit,
        'tanween': tanween,
        'lexical_entry': lexical_entry.strip(),
    })
    matched_keys.add(k)

unmatched = {k: v for k, v in rouge_keys.items() if k not in matched_keys}

print(f"Entrées trouvées dans le HTML : {len(matched_rows)}")
print(f"Clés non matchées             : {len(unmatched)}")

# ── Rapport ───────────────────────────────────────────────────────────────────
with open(DIAG, 'w', encoding='utf-8') as d:
    d.write(f"=== MATCHÉS ({len(matched_rows)}) ===\n")
    for row in matched_rows:
        d.write(f"  {row['mot_ar']:20s}  translit={row['translit']}\n")
    d.write(f"\n=== NON MATCHÉS ({len(unmatched)}) ===\n")
    for k, mot in sorted(unmatched.items()):
        d.write(f"  clé={k:25s}  mot_reconstruit={mot}\n")

print(f"✓ Rapport : {DIAG.name}")

# ── Export rouge_matches.csv ──────────────────────────────────────────────────
with open(OUTPUT, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
    writer.writeheader()
    writer.writerows(matched_rows)

print(f"✓ {OUTPUT.name} — {len(matched_rows)} lignes")

# ── Export rouge_hors_perimetre.csv ──────────────────────────────────────────
# Construit à partir des rouge_entries non matchées (avec chemin original)
HORS_FIELDS = ['mot_reconstruit', 'cle_normalisee', 'chemin']
hors_rows = []
for e in rouge_entries:
    if e['key'] in unmatched:
        hors_rows.append({
            'mot_reconstruit': e['mot'],
            'cle_normalisee': e['key'],
            'chemin': e['chemin'],
        })
# dédoublonner par clé (garder premier occurrence)
seen: set[str] = set()
hors_dedup = []
for r in hors_rows:
    if r['cle_normalisee'] not in seen:
        seen.add(r['cle_normalisee'])
        hors_dedup.append(r)
hors_dedup.sort(key=lambda r: r['mot_reconstruit'])

with open(OUTPUT_HORS, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=HORS_FIELDS)
    writer.writeheader()
    writer.writerows(hors_dedup)

print(f"✓ {OUTPUT_HORS.name} — {len(hors_dedup)} lignes")
