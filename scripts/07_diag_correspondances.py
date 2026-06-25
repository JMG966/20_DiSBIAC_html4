#!/usr/bin/env python3
"""
07_diag_correspondances.py
==========================
Génère travail/diag_correspondances.html depuis :
  - les_refs/renvois.json  (renvois résolus : cible_seq_id renseigné)
  - docs/*_05.html         (corpus : textes des entrées cibles)

Pour chaque renvoi résolu :
  1. Cherche l'entrée cible dans la séquence cible, guidé par les indices
     contenus dans le texte source ("voir sens N.M", "Emprunts", etc.)
     puis par similarité textuelle maximale.
  2. Calcule un score de similarité 0–100 (difflib SequenceMatcher).
  3. Génère un tableau HTML filtrable/triable.

Usage : python3 scripts/07_diag_correspondances.py [docs/fichier_05.html]
        (sans argument : prend le *_05.html le plus récent dans docs/)
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

from bs4 import BeautifulSoup
from nltk.stem import SnowballStemmer

# ─── Chemins ──────────────────────────────────────────────────────────────────
BASE = Path(__file__).parent.parent
JSON = BASE / "les_refs" / "renvois.json"
OUT  = BASE / "docs" / "diag_correspondances.html"


def find_corpus() -> Path:
    """Retourne le fichier *_05.html le plus récent dans docs/."""
    candidates = sorted(
        (BASE / "docs").glob("*_05.html"),
        key=lambda p: p.stat().st_mtime,
    )
    if not candidates:
        sys.exit("Erreur : aucun fichier *_05.html trouvé dans docs/")
    return candidates[-1]


# ─── Nettoyage de texte ───────────────────────────────────────────────────────

# Bloc arabe Unicode (pour strip_arabic)
_ARABIC = re.compile(
    r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+'
)

# Stemmer Snowball français (instance unique)
_STEMMER = SnowballStemmer('french')

# Stopwords : mots grammaticaux + marqueurs structurels DiSBIAC
# Note : « peu » délibérément absent (porteur de sens dans les définitions)
STOPWORDS: frozenset = frozenset({
    # Articles, pronoms, prépositions, conjonctions
    'au', 'aux', 'avec', 'ce', 'ces', 'cet', 'cette', 'dans', 'de', 'des', 'du',
    'en', 'et', 'eux', 'il', 'ils', 'je', 'la', 'le', 'les', 'leur', 'leurs',
    'lui', 'ma', 'mais', 'me', 'mes', 'mon', 'moi', 'ne', 'ni', 'nos', 'notre',
    'nous', 'on', 'ou', 'par', 'pas', 'pour', 'qu', 'que', 'qui', 'sa', 'se',
    'ses', 'si', 'son', 'sur', 'ta', 'te', 'tes', 'ton', 'tu', 'un', 'une',
    'vos', 'votre', 'vous', 'y', 'a', 'car', 'dont', 'sous', 'sans',
    # Verbes auxiliaires et très fréquents
    'etre', 'avoir', 'ete', 'fait', 'faire', 'dit', 'dire', 'voir', 'sens',
    'vers', 'tout', 'plus', 'tres', 'bien', 'fois', 'ici', 'cela', 'tel', 'meme',
    # Conjonctions / adverbes fonctionnels
    'comme', 'aussi', 'etc',
    # Marqueurs structurels DiSBIAC (ajouts session 26/03/24)
    'seq', 'sequ', 'sequence', 'variante', 'var', 'cf', 'ibid', 'idem',
    'supra', 'infra',
})


def clean(s: str) -> str:
    s = s.replace('\u00AD', '').replace('\u00A0', ' ')
    s = re.sub(r'\s+', ' ', s)
    return unicodedata.normalize('NFC', s).strip()


def strip_arabic(s: str) -> str:
    """Supprime les caractères du bloc arabe Unicode."""
    return _ARABIC.sub(' ', s)


def _deaccent(s: str) -> str:
    """Supprime les diacritiques (pour la comparaison aux stopwords)."""
    return ''.join(
        c for c in unicodedata.normalize('NFD', s)
        if unicodedata.category(c) != 'Mn'
    )


def _tokenize(s: str) -> list[str]:
    """Extrait les tokens français uniquement : [a-z\xc0-\xff]+ (hors translitt.)."""
    return re.findall(r'[a-z\xc0-\xff]+', s.lower())


def get_stems(s: str) -> set[str]:
    """
    Retourne l'ensemble des stems Snowball du texte (hors stopwords).
    Entrée : texte dont l'arabe a déjà été supprimé (entry_fr).
    """
    result: set[str] = set()
    for token in _tokenize(s):
        if len(token) < 3:
            continue
        if _deaccent(token) in STOPWORDS:
            continue
        result.add(_STEMMER.stem(token))
    return result


# ─── Lecture du corpus ────────────────────────────────────────────────────────

def parse_corpus(html_path: Path) -> tuple[dict, dict, dict]:
    """
    Parse le corpus HTML et retourne :
      entry_fr_texts : {entry_id: texte_sans_arabe}    (pour la similarité)
      full_texts     : {entry_id: texte_complet_clean} (pour l'affichage)
      entries_by_seq : {seq_id: [entry_id, ...]}  (ordre du document)
    """
    print(f"Lecture du corpus {html_path.name}…")
    soup = BeautifulSoup(html_path.read_text(encoding='utf-8'), 'html.parser')

    entry_fr_texts: dict[str, str]  = {}
    full_texts:     dict[str, str]  = {}
    entries_by_seq: dict[str, list] = {}

    for seq_div in soup.find_all('div', class_='sequence'):
        seq_id = str(seq_div.get('id', ''))
        if not seq_id:
            continue
        entries_by_seq[seq_id] = []
        for entry_div in seq_div.find_all('div', class_='lexical_entry'):
            eid = str(entry_div.get('id', ''))
            if not eid:
                continue
            raw = entry_div.get_text()
            entry_fr_texts[eid] = strip_arabic(raw)
            full_texts[eid]     = clean(raw)
            entries_by_seq[seq_id].append(eid)

    print(f"  {len(full_texts):,} entrées indexées dans {len(entries_by_seq):,} séquences")
    return entry_fr_texts, full_texts, entries_by_seq


# ─── Similarité textuelle (Recall morphologique Snowball) ────────────────────

def text_sim(src_raw: str, cib_fr: str) -> int:
    """
    Recall morphologique 0–100 :
      |stems_source ∩ stems_cible| / |stems_source| × 100

    - src_raw : texte source brut (arabe + français + translittérations)
    - cib_fr  : texte cible dont l'arabe a déjà été supprimé (entry_fr)
    Les translittérations (ā, ī, ḥ…) sont naturellement exclues par _tokenize().
    """
    stems_s = get_stems(strip_arabic(src_raw))
    stems_c = get_stems(cib_fr)
    if not stems_s:
        return 0
    return min(100, round(len(stems_s & stems_c) / len(stems_s) * 100))


# ─── Extraction de l'indice de section depuis le texte source ────────────────

def extract_hint(source_text: str) -> str:
    """
    Extrait un indice de section pour guider la recherche dans la séquence cible.
    Retourne un fragment d'ID ('s4', 's4-ss1', 'e', 'o') ou '' si aucun.

    Exemples :
      'voir sens 4.1'                    → 's4-ss1'
      'voir séq. rm, sens 7'             → 's7'
      '« Emprunts »'                     → 'e'
      'sous «Formations onomatopéiques»' → 'o'
    """
    if re.search(r'[Ee]mprunt', source_text):
        return 'e'
    if re.search(r'[Oo]nomatop', source_text):
        return 'o'
    m = re.search(r'\bsens\s+(\d+)\.(\d+)', source_text)
    if m:
        return f's{m.group(1)}-ss{m.group(2)}'
    m = re.search(r'\bsens\s+(\d+)\b', source_text)
    if m:
        return f's{m.group(1)}'
    return ''


def entry_matches_hint(eid: str, hint: str) -> bool:
    """Vérifie si un entry_id correspond à l'indice de section."""
    ep = eid + '-'          # padding pour les regex en fin de chaîne
    if hint == 'e':
        return bool(re.search(r'-e\d+-', ep))
    if hint == 'o':
        return bool(re.search(r'-o\d+-', ep))
    if '-ss' in hint:       # 's4-ss1' → chercher '-s4-ss1-'
        return f'-{hint}-' in ep
    if hint.startswith('s'):  # 's4' → chercher '-s4-' (inclut -s4-x, -s4-ss…)
        return bool(re.search(rf'-{re.escape(hint)}-', ep))
    return False


# ─── Recherche de l'entrée cible ─────────────────────────────────────────────

def find_cible_entry(renvoi: dict, entries_by_seq: dict,
                     entry_fr_texts: dict, full_texts: dict) -> tuple[str, str, int]:
    """
    Retourne (best_entry_id, full_text_pour_affichage, similarity_score).

    Stratégie :
      1. Extraire l'indice de section depuis source_entry_text.
      2. Filtrer les candidats par cet indice.
      3. Dans les candidats (filtrés ou tous), choisir celui dont le Recall
         morphologique est maximal (entry_fr_texts pour la similarité).
      4. Renvoyer full_texts[best_eid] pour l'affichage.
    """
    cible_seq   = renvoi['cible_seq_id']
    source_text = renvoi['source_entry_text']
    candidates  = entries_by_seq.get(cible_seq, [])

    if not candidates:
        return '', '', 0

    hint = extract_hint(source_text)
    if hint:
        filtered = [eid for eid in candidates if entry_matches_hint(eid, hint)]
        if filtered:
            candidates = filtered

    best_eid = ''
    best_sim = -1
    for eid in candidates:
        s = text_sim(source_text, entry_fr_texts.get(eid, ''))
        if s > best_sim:
            best_sim, best_eid = s, eid

    best_display = full_texts.get(best_eid, '') if best_eid else ''
    return best_eid, best_display, max(0, best_sim)


# ─── Formatage des adresses ───────────────────────────────────────────────────

def id_to_qualifier(entry_id: str) -> str:
    """
    Dérive le qualificatif de section depuis un entry_id.

    f2-q22-s4-ss1-x7  → 'Sens 4.1'
    f12-q22-s4-x11    → 'Sens 4'
    f1-q11-k1-o1-x1   → '« Formations onomatopéiques »'
    f2-q9-k1-e1-x6    → ''   (Emprunts : pas de qualificatif générique)
    """
    ep = entry_id + '-'
    if re.search(r'-o\d+-', ep):
        return '« Formations onomatopéiques »'
    m = re.search(r'-s(\d+)-ss(\d+)-', ep)
    if m:
        return f'Sens {m.group(1)}.{m.group(2)}'
    m = re.search(r'-s(\d+)-', ep)
    if m:
        return f'Sens {m.group(1)}'
    return ''


def fmt_src_addr(renvoi: dict, seq_label_map: dict) -> str:
    lbl = seq_label_map.get(renvoi['source_seq'], renvoi['source_seq'])
    return f'Seq. {lbl}  [{renvoi["source_entry"]}]'


def fmt_cible_addr(cible_entry_id: str, cible_label: str) -> str:
    q = id_to_qualifier(cible_entry_id)
    if q:
        return f'Seq. {cible_label}, {q}  [{cible_entry_id}]'
    return f'Seq. {cible_label}  [{cible_entry_id}]'


# ─── Construction des lignes ─────────────────────────────────────────────────

def build_rows(renvois: list, entry_fr_texts: dict, full_texts: dict,
               entries_by_seq: dict, seq_label_map: dict) -> list[tuple]:
    """
    Retourne une liste de tuples :
      (rubrique, src_addr, src_txt, cible_addr, cible_txt, sim_int)
    """
    resolved = [r for r in renvois if r.get('cible_seq_id')]
    print(f"Calcul de la correspondance pour {len(resolved)} renvois résolus…")
    rows = []

    for r in resolved:
        # Nettoyer la rubrique (supprimer les numéros de note de bas de page collés)
        rubrique = r.get('renvois_header', '')
        rubrique = re.sub(r'\d+On\b', ' ', rubrique)
        rubrique = re.sub(r'\d+$', '', rubrique).strip()

        src_addr = fmt_src_addr(r, seq_label_map)
        src_txt  = r['source_entry_text']

        best_eid, best_display, sim = find_cible_entry(
            r, entries_by_seq, entry_fr_texts, full_texts)

        cible_addr = (fmt_cible_addr(best_eid, r['cible_label'])
                      if best_eid else f'Seq. {r["cible_label"]}')

        rows.append((rubrique, src_addr, src_txt, cible_addr, best_display, sim))

    return rows


# ─── Couleur de similarité ────────────────────────────────────────────────────

def sim_color(sim: int) -> str:
    if sim >= 60:
        return '#1b5e20'
    if sim >= 35:
        return '#e65100'
    return '#b71c1c'


def sim_bar(sim: int) -> str:
    c = sim_color(sim)
    return (
        f'<div style="display:flex;align-items:center;gap:6px">'
        f'<div style="width:60px;background:#eee;border-radius:3px;'
        f'height:8px;overflow:hidden">'
        f'<div style="width:{sim}%;background:{c};height:8px"></div></div>'
        f'<span style="color:{c};font-weight:bold;font-size:.85em">{sim}%</span></div>'
    )


# ─── Génération HTML ──────────────────────────────────────────────────────────

def _esc(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def generate_html(rows: list[tuple]) -> str:
    n_total  = len(rows)
    n_green  = sum(1 for r in rows if r[5] >= 60)
    n_orange = sum(1 for r in rows if 35 <= r[5] < 60)
    n_red    = sum(1 for r in rows if r[5] < 35)

    tbody = '\n'.join(
        f'<tr data-sim="{sim}">'
        f'<td class="hdr">{_esc(rub)}</td>'
        f'<td class="saddr">{_esc(sa)}</td>'
        f'<td class="sfr">{_esc(st)}</td>'
        f'<td class="caddr">{_esc(ca)}</td>'
        f'<td class="cfr">{_esc(ct)}</td>'
        f'<td class="simtd">{sim_bar(sim)}</td>'
        f'</tr>'
        for rub, sa, st, ca, ct, sim in rows
    )

    return f'''\
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>DiSBIAC - Correspondances</title>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:Georgia,serif;font-size:13px;background:#f5f5f0;color:#222}}
#header{{background:#1a1a8c;color:#fff;padding:8px 16px;display:flex;align-items:baseline;gap:20px;flex-wrap:wrap}}
#header h1{{font-size:1em;font-weight:bold}}
.meta{{font-size:.82em;opacity:.85}}
.badge{{padding:2px 8px;border-radius:10px;font-size:.85em;font-weight:bold}}
.bg{{background:#e8f5e9;color:#1b5e20}}.bo{{background:#fff3e0;color:#e65100}}.br{{background:#ffebee;color:#b71c1c}}
#controls{{background:#fff;border-bottom:1px solid #ccc;padding:7px 14px;display:flex;gap:14px;flex-wrap:wrap;align-items:center;font-size:.82em}}
#search{{padding:3px 7px;border:1px solid #aaa;border-radius:3px;font-family:inherit;width:200px}}
#search:focus{{outline:none;border-color:#1a1a8c}}
label{{display:flex;align-items:center;gap:4px;white-space:nowrap;cursor:pointer}}
#sim-max{{width:100px;cursor:pointer}}
#sim-val{{font-weight:bold;color:#1a1a8c;min-width:32px}}
#count{{color:#666;margin-left:auto}}
#wrap{{overflow:auto;height:calc(100vh - 82px)}}
table{{border-collapse:collapse;width:100%;min-width:1100px}}
thead th{{position:sticky;top:0;z-index:2;background:#e0e0ee;border-bottom:2px solid #aaa;
  padding:5px 8px;text-align:left;cursor:pointer;user-select:none;white-space:nowrap;font-size:.8em}}
thead th:hover{{background:#cacae8}}
thead th.asc::after{{content:" ▲";font-size:.7em}}
thead th.desc::after{{content:" ▼";font-size:.7em}}
tbody tr{{border-bottom:1px solid #e0e0d8}}
tbody tr:hover{{background:#fffde7}}
td{{padding:4px 8px;vertical-align:top;font-size:.8em;line-height:1.45}}
.hdr{{color:#777;font-size:.74em;max-width:170px;font-style:italic}}
.saddr{{max-width:200px;color:#1a237e;font-weight:bold;font-size:.77em}}
.sfr{{max-width:220px;color:#333}}
.caddr{{max-width:220px;color:#2e7d32;font-weight:bold;font-size:.77em}}
.cfr{{max-width:220px;color:#555;font-style:italic}}
.simtd{{white-space:nowrap;min-width:110px}}
</style>
</head>
<body>
<div id="header">
  <h1>DiSBIAC &mdash; Correspondances source &harr; cible</h1>
  <div class="meta">
    {n_total} renvois &nbsp;&middot;&nbsp;
    <span class="badge bg">&ge;&thinsp;60&thinsp;%&nbsp;: {n_green}</span> &nbsp;
    <span class="badge bo">35&ndash;59&thinsp;%&nbsp;: {n_orange}</span> &nbsp;
    <span class="badge br">&lt;&thinsp;35&thinsp;%&nbsp;: {n_red}</span>
  </div>
</div>
<div id="controls">
  <input id="search" type="search" placeholder="Chercher..." autocomplete="off">
  <label>Correspondance max.\u00a0:
    <input id="sim-max" type="range" min="0" max="100" value="100" step="5">
    <span id="sim-val">100\u00a0%</span>
  </label>
  <span id="count"></span>
</div>
<div id="wrap">
<table>
<thead><tr>
  <th data-col="0">Rubrique renvoi</th>
  <th data-col="1">Adresse source</th>
  <th data-col="2">D&eacute;finition source</th>
  <th data-col="3">Adresse cible</th>
  <th data-col="4">D&eacute;finition cible</th>
  <th data-col="5">Correspondance</th>
</tr></thead>
<tbody id="tbody">
{tbody}
</tbody>
</table>
</div>
<script>
const tbody=document.getElementById("tbody"),
      allRows=Array.from(tbody.querySelectorAll("tr")),
      countEl=document.getElementById("count"),
      simMax=document.getElementById("sim-max"),
      simVal=document.getElementById("sim-val"),
      search=document.getElementById("search");

function applyFilters(){{
  const q=search.value.toLowerCase().trim(),mx=parseInt(simMax.value);
  let n=0;
  allRows.forEach(tr=>{{
    const sim=parseInt(tr.dataset.sim);
    let show=sim<=mx;
    if(show&&q)show=tr.textContent.toLowerCase().includes(q);
    tr.style.display=show?"":"none";
    if(show)n++;
  }});
  countEl.textContent=n+" lignes";
}}
simMax.addEventListener("input",()=>{{simVal.textContent=simMax.value+" %";applyFilters();}});
search.addEventListener("input",applyFilters);

let sc=5,sd=-1;
document.querySelectorAll("thead th").forEach(th=>{{
  th.addEventListener("click",()=>{{
    const col=parseInt(th.dataset.col);
    sd=(sc===col)?sd*-1:-1; sc=col;
    document.querySelectorAll("thead th").forEach(h=>h.classList.remove("asc","desc"));
    th.classList.add(sd===1?"asc":"desc");
    const rows=Array.from(tbody.querySelectorAll("tr"));
    rows.sort((a,b)=>{{
      const va=col===5?parseInt(a.dataset.sim):a.cells[col].textContent.trim();
      const vb=col===5?parseInt(b.dataset.sim):b.cells[col].textContent.trim();
      return col===5?(va-vb)*sd:va.localeCompare(vb,"fr")*sd;
    }});
    rows.forEach(r=>tbody.appendChild(r));
  }});
}});
document.querySelector("thead th[data-col='5']").click();
applyFilters();
</script>
</body></html>'''


# ─── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else find_corpus()

    print(f"Chargement de {JSON.name}…")
    with open(JSON, encoding='utf-8') as f:
        data = json.load(f)  # noqa: F841 (used below)

    renvois   = data['renvois']
    index_seq = data['index_sequences']

    # Index inverse seq_id → label canonique (préférer les formes sans accolades)
    seq_label_map: dict[str, str] = {}
    for lbl, sid in index_seq.items():
        if sid not in seq_label_map:
            seq_label_map[sid] = lbl
        else:
            # Remplacer si le label courant est entre accolades et le nouveau ne l'est pas
            if '{' in seq_label_map[sid] and '{' not in lbl:
                seq_label_map[sid] = lbl

    entry_fr_texts, full_texts, entries_by_seq = parse_corpus(src)
    rows = build_rows(renvois, entry_fr_texts, full_texts, entries_by_seq, seq_label_map)

    html = generate_html(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding='utf-8')

    n = len(rows)
    n_green  = sum(1 for r in rows if r[5] >= 60)
    n_orange = sum(1 for r in rows if 35 <= r[5] < 60)
    n_red    = sum(1 for r in rows if r[5] < 35)
    print(f"\n→ Écrit : {OUT}")
    print(f"  {n} renvois · \u226560\u202f%\u00a0: {n_green} · 35–59\u202f%\u00a0: {n_orange} · <35\u202f%\u00a0: {n_red}")


if __name__ == '__main__':
    main()
