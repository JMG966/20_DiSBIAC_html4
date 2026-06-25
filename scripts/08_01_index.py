#!/usr/bin/env python3
"""
08a_index.py — Constantes arabes, parsing et extraction des entrées.
Importé via importlib par 08c_builder et 08_filter_pipeline.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

# ── Chemins par défaut ────────────────────────────────────────────────────────
_SCRIPT_DIR = Path(__file__).parent
_DOCS_DIR   = _SCRIPT_DIR.parent / "docs"

def _find_latest_corpus() -> Path:
    """Retourne le *_05.html le plus récent dans docs/."""
    candidates = sorted(_DOCS_DIR.glob("*_05.html"), key=lambda p: p.stat().st_mtime)
    if not candidates:
        raise FileNotFoundError("Aucun fichier *_05.html trouvé dans docs/")
    return candidates[-1]

DEFAULT_INPUT      = _find_latest_corpus()
DEFAULT_OUTPUT_DIR = _DOCS_DIR

# ── Constantes arabes ─────────────────────────────────────────────────────────

# Plage complète bloc arabe + supplément arabe
AR_CHAR_RE = re.compile(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]")

# Diacritiques arabes (voyelles brèves, sukun, shadda, tanwīn, annotations coraniques)
AR_DIACRITICS_RE = re.compile(
    r"[\u064B-\u065F"      # fathatan … tatweel (sukun, shadda, voyelles…)
    r"\u0610-\u061A"       # signes étendus arabe
    r"\u06D6-\u06DC"       # annotations coraniques
    r"\u06DF-\u06E4"       # annotations coraniques
    r"\u06E7\u06E8"        # annotations coraniques
    r"\u06EA-\u06ED]"      # annotations coraniques
)

# Normalisation des variantes de hamza → ء  (U+0621)
HAMZA_MAP: dict[int, int] = {
    ord("أ"): ord("ء"),  # U+0623
    ord("إ"): ord("ء"),  # U+0625
    ord("ؤ"): ord("ء"),  # U+0624
    ord("ئ"): ord("ء"),  # U+0626
    ord("ٱ"): ord("ا"),  # U+0671 alif wasla → alif
}

# Nom de la lettre pour l'affichage (translittération DIN 31635)
LETTER_NAMES: dict[str, str] = {
    "ء": "ʾ",  "أ": "ʾ",  "إ": "ʾ",  "آ": "ʾ",  "ؤ": "ʾ",  "ئ": "ʾ",
    "ب": "b",  "ت": "t",  "ث": "ṯ",  "ج": "ǧ",  "ح": "ḥ",
    "خ": "ḫ",  "د": "d",  "ذ": "ḏ",  "ر": "r",  "ز": "z",
    "س": "s",  "ش": "š",  "ص": "ṣ",  "ض": "ḍ",  "ط": "ṭ",
    "ظ": "ẓ",  "ع": "ʿ",  "غ": "ġ",  "ف": "f",  "ق": "q",
    "ك": "k",  "ل": "l",  "م": "m",  "ن": "n",  "ه": "h",
    "و": "w",  "ي": "y",  "ا": "ā",  "ى": "ā",  "ة": "ẗ",
}

ORDINALS = {
    1: "1ʳᵉ", 2: "2ᵉ", 3: "3ᵉ", 4: "4ᵉ",
    5: "5ᵉ", 6: "6ᵉ", 7: "7ᵉ",
}

# Ordre traditionnel de l'alphabet arabe
ARABIC_ALPHABET = list("ءابتثجحخدذرزسشصضطظعغفقكلمنهوي")


def strip_diacritics(text: str) -> str:
    """Supprime les diacritiques arabes (voyelles, shadda, sukun…)."""
    return AR_DIACRITICS_RE.sub("", text)


def normalize_hamza(text: str) -> str:
    """Uniformise toutes les formes de hamza en ء (U+0621)."""
    return text.translate(HAMZA_MAP)


def to_radicals(arabic_word: str, norm_hamza: bool = True) -> str:
    """
    Retourne le squelette consonantique d'un mot arabe :
      1. gémination : consonne + shadda → double consonne
      2. supprime les diacritiques
      3. ne garde que les caractères arabes
      4. optionnellement normalise le hamza
    """
    # 1. Gémination
    result: list[str] = []
    chars = list(arabic_word)
    i = 0
    while i < len(chars):
        c = chars[i]
        if i + 1 < len(chars) and chars[i + 1] == "\u0651":  # shadda
            result.append(c)
            result.append(c)
            i += 2
        else:
            result.append(c)
            i += 1
    s = "".join(result)
    # 2. Supprimer les diacritiques
    s = strip_diacritics(s)
    # 3. Ne garder que les caractères arabes
    s = "".join(c for c in s if AR_CHAR_RE.match(c))
    # 4. Normaliser le hamza
    if norm_hamza:
        s = normalize_hamza(s)
    return s


def first_arabic_run(text: str) -> str:
    """
    Extrait le premier mot arabe (séquence continue de caractères arabes
    et de diacritiques) dans un texte mixte arabe/latin.
    Inclut délibérément les diacritiques (ils seront supprimés ensuite).
    """
    # Séquence de caractères arabes et diacritiques combinants
    m = re.search(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]+", text)
    return m.group(0) if m else ""


# ── Parsing HTML ──────────────────────────────────────────────────────────────

def load_soup(path: Path) -> BeautifulSoup:
    print(f"[INFO] Chargement de {path} …", file=sys.stderr)
    text = path.read_text(encoding="utf-8")
    soup = BeautifulSoup(text, "html.parser")
    print("[INFO] Parsing terminé.", file=sys.stderr)
    return soup


def build_label_index(soup: BeautifulSoup) -> dict[str, str]:
    """
    Construit un index {id → texte_du_premier_paragraphe_enfant} pour
    tous les <div> portant un attribut id dans le document.
    Utilisé pour récupérer rapidement les labels des parents.
    """
    index: dict[str, str] = {}
    for div in soup.find_all("div", id=True):
        div_id: str = str(div["id"])
        # Premier <p> enfant direct
        for child in div.children:
            if isinstance(child, Tag) and child.name == "p":
                index[div_id] = child.get_text(" ").strip()
                break
    return index


def get_parent_chain(entry_id: str, label_index: dict[str, str]) -> dict[str, str]:
    """
    Construit le chemin de parents d'une entrée :
      f1 → f1-q1 → f1-q1-s1
    Retourne un dict {niveau: label_texte}.
    """
    parts = entry_id.split("-")
    chain: dict[str, str] = {}
    for k in range(1, len(parts)):  # on s'arrête avant le dernier (l'entrée elle-même)
        parent_id = "-".join(parts[:k])
        if parent_id in label_index:
            chain[parent_id] = label_index[parent_id]
    return chain


# ── Mots d'emprunt : marqueurs étymologiques ────────────────────────────────

FOREIGN_LANGUAGE_MARKERS: list[str] = [
    "du persan", "mot persan", "emprunt au persan", "apparenté au persan", "du vieux perse",
    "from pers", "mot d'origine iranienne", "du grec", "mot grec", "emprunt au grec",
    "emprunté au grec", "apparenté au grec", "via le grec", "du nom grec", "comme le grec",
    "comp. le grec", "du toponyme grec", "mot italique", "du turc", "mot turc",
    "via le turc", "du vieux-turc", "emprunt au turc", "du pehlevi", "Du pehlevi",
    "étymon pehlevi", "composition des mots pehlevis", "dont le pehlevi",
    "apparenté au pehlevi", "d'un pehlevi reconstitué", "dans l'akkadien", "via l'akkadien",
    "apparenté à l'akkadien", "rapprocher de l'akkadien", "du génois", "du sanskrit",
    "d'origine sanskrite", "cf. sanskrit", "du pali", "du sumérien", "cf. sumérien",
    "d'origine sumérienne", "du latin", "emprunt au latin", "du bas latin", "via le latin",
    "de l'italien", "de l'ancien égyptien", "emprunt à l'égyptien", "du copte sahidique",
    "du copte bohaïrique", "du copte", "mois copte", "mot d'origine copte", "de l'hébreu",
    "emprunté à l'hébreu", "devin hébreux", "du syriaque", "mot syriaque",
    "par l'intermédiaire du syriaque", "via le syriaque", "mois syriaque", "mois syrien",
    "du calendrier syrien", "le sogdien", "emprunt à l'araméen", "mot d'origine araméenne",
    "par l'araméen", "de l'araméen", "emprunt à l'espagnol", "emprunt au français",
    "du français", "du francique", "de l'allemand", "mot d'origine mongole", "du mongol",
    "vieux mot babylonien", "du néo-babylonien", "de la racine sémitique", "via le sémitique",
    "du sémitique occidental", "dans d'autres langues sémitiques", "d'origine iranienne",
    "comme le persan", "du chinois", "à une langue africaine",
]

# Pré-compilation pour la détection (insensible à la casse SAUF "Du pehlevi")
_FOREIGN_RE_CI = re.compile(
    "|".join(
        re.escape(m) for m in FOREIGN_LANGUAGE_MARKERS if m != "Du pehlevi"
    ),
    re.IGNORECASE,
)
_FOREIGN_RE_CS = re.compile(re.escape("Du pehlevi"))  # sensible à la casse


def is_foreign_entry(text: str) -> bool:
    """Retourne True si le texte contient un marqueur d'emprunt étranger."""
    # Normaliser les espaces blancs (sauts de ligne inclus) en espace simple
    normalized = " ".join(text.split())
    return bool(_FOREIGN_RE_CI.search(normalized) or _FOREIGN_RE_CS.search(normalized))


# ── Structure d'une entrée extraite ──────────────────────────────────────────

class EntryRecord:
    __slots__ = (
        "entry_id", "arabic_word", "radicals",
        "header_text", "header_html", "description",
        "position", "parent_chain",
        "sequence_id", "sequence_label",
    )

    def __init__(
        self,
        entry_id: str,
        arabic_word: str,
        radicals: str,
        header_text: str,
        header_html: str,
        description: str,
        position: int,
        parent_chain: dict[str, str],
        sequence_id: str,
        sequence_label: str,
    ):
        self.entry_id = entry_id
        self.arabic_word = arabic_word
        self.radicals = radicals
        self.header_text = header_text
        self.header_html = header_html
        self.description = description
        self.position = position
        self.parent_chain = parent_chain
        self.sequence_id = sequence_id
        self.sequence_label = sequence_label


# ── Extraction principale ─────────────────────────────────────────────────────

def extract_entries(
    soup: BeautifulSoup,
    letter: str,
    label_index: dict[str, str],
    norm_hamza: bool = True,
) -> dict[int, list[EntryRecord]]:
    """
    Parcourt toutes les <div class="lexical_entry"> et retourne un dictionnaire
    {position: [EntryRecord, …]} pour les entrées dont le premier mot arabe
    contient `letter` au rang `position`.
    """
    if norm_hamza:
        letter_normalized = normalize_hamza(letter)
    else:
        letter_normalized = letter

    results: dict[int, list[EntryRecord]] = defaultdict(list)
    total = 0
    matched = 0

    for div in soup.find_all("div", class_="lexical_entry", id=True):
        total += 1
        entry_id: str = str(div["id"])

        # Cherche le paragraphe en-tête
        header_p = div.find("p", class_="lexical_entry_header")
        if header_p is None:
            continue

        # Cherche le premier <strong> dans le paragraphe
        strong = header_p.find("strong")
        strong_text = strong.get_text("") if strong else ""

        # Mot arabe brut (premier run arabe dans le strong)
        arabic_word = first_arabic_run(strong_text)
        if not arabic_word:
            # Parfois le mot arabe est directement dans le paragraphe (sans strong)
            arabic_word = first_arabic_run(header_p.get_text(""))
        if not arabic_word:
            continue

        # Squelette consonantique
        radicals = to_radicals(arabic_word, norm_hamza=norm_hamza)
        if not radicals:
            continue

        # Position de la lettre cible dans les radicales
        try:
            pos = radicals.index(letter_normalized) + 1
        except ValueError:
            continue

        # Texte complet du header (pour l'affichage)
        header_text = header_p.get_text(" ").strip()

        # HTML du header (avec mot arabe + translittération + description)
        # On supprime les notes de bas de page (.fn-ref) pour éviter le bruit
        header_p_clean = copy.copy(header_p)
        for fn in header_p_clean.find_all(class_="fn-ref"):
            fn.decompose()
        # Supprime aussi les <br/> en début de contenu
        header_html = header_p_clean.decode_contents().strip()
        header_html = re.sub(r'^(<br\s*/?>\.?\s*)+', '', header_html, flags=re.IGNORECASE)

        # Partie description (après le premier <strong> = headword)
        # On exclut les .fn-ref (notes de bas de page : superscript + bulle)
        desc_parts: list[str] = []
        found_strong = False
        for node in header_p.children:
            if isinstance(node, Tag) and node.name == "strong" and not found_strong:
                found_strong = True
                continue  # passe le premier strong (headword)
            if found_strong:
                if isinstance(node, NavigableString):
                    desc_parts.append(str(node))
                elif isinstance(node, Tag):
                    # Exclut les balises de note de bas de page (fn-ref)
                    raw_cls = node.get("class")
                    node_classes: list[str] = list(raw_cls) if raw_cls else []
                    if "fn-ref" in node_classes:
                        continue
                    desc_parts.append(node.get_text(""))
        description = " ".join(desc_parts).strip()
        # Nettoyage : espaces multiples, tiret initial
        description = re.sub(r"\s+", " ", description).lstrip("– ").strip()

        # Chaîne de parents
        parent_chain = get_parent_chain(entry_id, label_index)

        # Séquence (toujours fN-qM = 2 premiers segments de l'id)
        id_parts = entry_id.split("-")
        sequence_id = "-".join(id_parts[:2]) if len(id_parts) >= 2 else ""
        sequence_label = label_index.get(sequence_id, "")

        matched += 1
        results[pos].append(
            EntryRecord(
                entry_id=entry_id,
                arabic_word=arabic_word,
                radicals=radicals,
                header_text=header_text,
                header_html=header_html,
                description=description,
                position=pos,
                parent_chain=parent_chain,
                sequence_id=sequence_id,
                sequence_label=sequence_label,
            )
        )

    print(
        f"[INFO] {matched} entrées trouvées sur {total} "
        f"(lettre cible : {letter}).",
        file=sys.stderr,
    )
    return results


# ── Générateur HTML ───────────────────────────────────────────────────────────

_CSS = """
    body {
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 14px;
        max-width: 1400px;
        margin: 2em auto;
        background: #f7f7f7;
        color: #222;
    }
    h1 { font-size: 1.6em; color: #1a1a8c; border-bottom: 2px solid #1a1a8c; padding-bottom: .3em; }
    h2 {
        font-size: 1.25em;
        color: #c06080;
        border-left: 5px solid #c06080;
        padding-left: .5em;
        margin-top: 2em;
    }
    .summary {
        background: #fff;
        border: 1px solid #ddd;
        border-radius: 6px;
        padding: 1em 1.5em;
        margin-bottom: 1.5em;
        display: flex;
        flex-wrap: wrap;
        gap: .7em 1.5em;
    }
    .summary-item {
        display: flex;
        align-items: center;
        gap: .4em;
        font-size: .95em;
        text-decoration: none;
        color: inherit;
        cursor: pointer;
        border-radius: 5px;
        padding: 2px 6px;
        transition: background .15s;
        background: none;
        border: none;
        font-family: inherit;
    }
    .summary-item:hover {
        background: #e0e4f8;
    }
    .summary-item.active {
        background: #c06080;
        color: #fff;
    }
    .summary-item.active .badge {
        background: #fff;
        color: #c06080;
    }
    .show-all-btn {
        display: flex; align-items: center;
        font-size: .95em; color: #1a1a8c;
        background: #e8eeff; border: 1px solid #c0c8ef;
        border-radius: 5px; padding: 2px 10px;
        cursor: pointer; transition: background .15s;
        font-family: inherit;
    }
    .show-all-btn:hover { background: #d0daff; }
    .badge {
        background: #c06080;
        color: #fff;
        border-radius: 10px;
        padding: 1px 8px;
        font-size: .85em;
        font-weight: bold;
    }
    /* En-tête global sticky (titre + méta + résumé) */
    .page-header {
        position: sticky;
        top: 0;
        z-index: 30;
        background: #f7f7f7;
        padding: .5em .8em .4em;
        margin-bottom: 0;
        border-bottom: 2px solid #c06080;
        box-shadow: 0 2px 8px rgba(0,0,0,.10);
    }
    .page-header h1 { margin: 0 0 .2em; font-size: 1.4em; }
    .page-header p  { margin: .1em 0; font-size: .92em; }
    .page-header .summary {
        margin: .4em 0 0;
        padding: .4em .8em;
        border: none;
        box-shadow: none;
        background: transparent;
    }
    /* Sections par position radicale */
    .pos-section { padding-top: 1.5em; }

    /* h2 sticky juste sous l'en-tête global */
    h2 {
        position: sticky;
        /* top calculé en JS = hauteur .page-header */
        z-index: 20;
        background: #edeef8;
        margin: 0;
        padding: .45em .8em .45em .65em;
        box-shadow: 0 2px 6px rgba(0,0,0,.12);
    }

    table {
        width: 100%;
        border-collapse: collapse;
        background: #fff;
        box-shadow: 0 1px 3px rgba(0,0,0,.08);
        margin-bottom: 0;
        font-size: .93em;
    }
    thead tr {
        position: sticky;
        /* top : calculé en JS = hauteur du h2 parent */
        z-index: 19;
        background: #2b2b6b;
        color: #fff;
    }
    thead th {
        padding: .5em .7em;
        text-align: left;
        font-weight: 600;
        white-space: nowrap;
    }
    thead th.sortable { cursor: pointer; user-select: none; }
    thead th.sortable:hover { background: #3a3a8b; }
    tbody tr:nth-child(even) { background: #fdf4f7; }
    tbody tr:hover { background: #ffe8ef; }
    td { padding: .4em .7em; vertical-align: top; border-bottom: 1px solid #ece4e8; }
    .seq { font-size: .85em; color: #555; white-space: nowrap; max-width: 180px; }
    .seq a { color: #1a7a1a; text-decoration: none; font-style: italic; }
    .seq a:hover { text-decoration: underline; }
    .ar { font-family: 'Amiri', 'Scheherazade New', 'Arial', serif;
          font-size: 1.25em; direction: rtl; unicode-bidi: bidi-override; color: #1a1a8c; }
    .rad { font-family: monospace; font-size: 1.1em; color: #555; letter-spacing: .08em; display: block; direction: rtl; text-align: right; white-space: nowrap; }
    .rad .target { color: #c00; font-weight: bold; font-size: 1.15em; }
    .translit { font-style: italic; color: #444; }
    .desc { color: #333; max-width: 440px; }
    .path { font-size: .85em; color: #888; line-height: 1.5; }
    .path a { color: #1a1a8c; text-decoration: none; }
    .path a:hover { text-decoration: underline; }
    .id-badge {
        display: inline-block;
        font-family: monospace;
        font-size: .82em;
        background: #e8eeff;
        border: 1px solid #c0c8ef;
        border-radius: 4px;
        padding: 0 5px;
        color: #1a1a8c;
        text-decoration: none;
    }
    .no-result { color: #999; font-style: italic; padding: 1em 0; }
"""

_HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8"/>
  <title>Radical {letter} ({translit}) — DiSBIAC</title>
  <style>{css}</style>
</head>
<body>
<div class="page-header" id="page-header">
<h1>Entrées avec <span class="ar">{letter}</span> ({translit}) comme radicale — DiSBIAC</h1>
<p style="color:#555">
  Corpus : <em>{corpus_name}</em> — Lettre : <strong>{letter}</strong> ({translit})
  — Normalisation hamza : {norm_label}
  — Total : <strong>{total}</strong> entrées trouvées.
</p>
{summary}
</div>
{tables}
<script>
function applySticky() {{
  var ph = document.getElementById('page-header');
  var hH = ph ? ph.getBoundingClientRect().height : 0;
  document.querySelectorAll('.pos-section').forEach(function(sec) {{
    var h2 = sec.querySelector('h2');
    var tr = sec.querySelector('thead tr');
    if (h2) {{
      h2.style.top = hH + 'px';
      if (tr) tr.style.top = (hH + h2.getBoundingClientRect().height) + 'px';
    }}
  }});
}}
function filterByPos(pos) {{
  var secs = document.querySelectorAll('.pos-section');
  var btns = document.querySelectorAll('.summary-item[data-pos]');
  var showAll = document.getElementById('show-all-btn');
  if (!pos) {{
    secs.forEach(function(s) {{ s.style.display = ''; }});
    btns.forEach(function(b) {{ b.classList.remove('active'); }});
    if (showAll) showAll.style.display = 'none';
  }} else {{
    secs.forEach(function(s) {{ s.style.display = s.id === 'pos-' + pos ? '' : 'none'; }});
    btns.forEach(function(b) {{ b.classList.toggle('active', b.dataset.pos == pos); }});
    if (showAll) showAll.style.display = '';
  }}
  applySticky();
}}
function seqKey(sid) {{
  var m = sid.match(/(\\d+)/g);
  return m ? m.map(Number) : [];
}}
function seqCmp(a, b, asc) {{
  var ka = seqKey(a.dataset.seq || ''), kb = seqKey(b.dataset.seq || '');
  if (!ka.length && !kb.length) return 0;
  if (!ka.length) return 1;
  if (!kb.length) return -1;
  for (var i = 0; i < Math.max(ka.length, kb.length); i++) {{
    var d = (ka[i] || 0) - (kb[i] || 0);
    if (d !== 0) return asc ? d : -d;
  }}
  return 0;
}}
function sortTableBySeq(th) {{
  var tbody = th.closest('table').querySelector('tbody');
  var rows = Array.from(tbody.querySelectorAll('tr'));
  var asc = th.dataset.dir !== 'asc';
  th.dataset.dir = asc ? 'asc' : 'desc';
  th.textContent = 'Chemin\u00a0/ ID ' + (asc ? '\u25b2' : '\u25bc');
  rows.sort(function(a, b) {{ return seqCmp(a, b, asc); }});
  rows.forEach(function(r) {{ tbody.appendChild(r); }});
}}
document.addEventListener('DOMContentLoaded', function () {{
  applySticky();
}});
</script>
</body>
</html>
"""


def _highlight_radicals(radicals: str, pos: int) -> str:
    """Retourne le squelette consonantique avec la lettre à la position cible en rouge."""
    parts = []
    for i, ch in enumerate(radicals, 1):
        if i == pos:
            parts.append(f'<span class="target">{ch}</span>')
        else:
            parts.append(ch)
    return " ".join(parts)


def _format_path(rec: EntryRecord, source_file_name: str) -> str:
    """Construit le chemin HTML (fascicule > séquence > sens > id)."""
    parts = []
    for pid, label in rec.parent_chain.items():
        # Lien vers l'entrée parente dans le fichier source
        href = f"{source_file_name}#{pid}"
        truncated = (label[:80] + "…") if len(label) > 80 else label
        parts.append(f'<a href="{href}" target="disbiac_window">{truncated}</a>')
    return " &rsaquo; ".join(parts)


def generate_html(
    results: dict[int, list[EntryRecord]],
    letter: str,
    norm_hamza: bool,
    corpus_path: Path,
) -> str:
    """Génère le document HTML complet."""
    translit = LETTER_NAMES.get(letter, letter)
    total = sum(len(v) for v in results.values())
    source_name = corpus_path.name

    # Résumé
    summary_items = []
    for pos in sorted(results):
        n = len(results[pos])
        ord_label = ORDINALS.get(pos, f"{pos}ᵉ")
        summary_items.append(
            f'<button class="summary-item" data-pos="{pos}" onclick="filterByPos({pos})">'
            f'{ord_label} radicale : <span class="badge">{n}</span>'
            f'</button>'
        )
    show_all = '<button class="show-all-btn" id="show-all-btn" onclick="filterByPos(0)" style="display:none">Tout afficher</button>'
    summary_html = (
        '<div class="summary">' + "".join(summary_items) + show_all + "</div>"
        if summary_items
        else '<p class="no-result">Aucune entrée trouvée.</p>'
    )

    # Tables par position
    tables_html_parts: list[str] = []
    for pos in sorted(results):
        entries = results[pos]
        ord_label = ORDINALS.get(pos, f"{pos}ᵉ")
        n = len(entries)
        rows: list[str] = []
        for rec in entries:
            path_html = _format_path(rec, source_name)
            rad_html = _highlight_radicals(rec.radicals, pos)
            entry_href = f"../docs/{source_name}#{rec.entry_id}"
            rows.append(
                f'<tr data-seq="{rec.sequence_id}">'
                f'<td><span class="ar">{rec.arabic_word}</span></td>'
                f'<td><span class="rad">{rad_html}</span></td>'
                f'<td class="desc">{rec.header_html or "—"}</td>'
                f'<td class="path">{path_html}<br/>'
                f'<a class="id-badge" href="{entry_href}" target="disbiac_window">{rec.entry_id}</a></td>'
                f"</tr>"
            )
        table = (
            f'<div class="pos-section" id="pos-{pos}">'
            f'<h2><span class="ar">{letter}</span> en {ord_label} position radicale'
            f" <span style='font-weight:normal;font-size:.85em;color:#999'>({n} entrées)</span></h2>\n"
            f"<table>\n"
            f"<thead><tr>"
            f"<th>Mot arabe</th>"
            f"<th>Radicales</th>"
            f"<th>Description</th>"
            f'<th class="sortable" onclick="sortTableBySeq(this)">Chemin / ID ⇅</th>'
            f"</tr></thead>\n"
            f"<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>\n</div>"
        )
        tables_html_parts.append(table)

    return _HTML_TEMPLATE.format(
        letter=letter,
        translit=translit,
        css=_CSS,
        corpus_name=corpus_path.name,
        total=total,
        norm_label="oui" if norm_hamza else "non",
        summary=summary_html,
        tables="\n".join(tables_html_parts),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# MODE 2 : fichier unique avec clavier arabe + filtrage JS
# ═══════════════════════════════════════════════════════════════════════════════


def extract_all_entries(soup: BeautifulSoup, label_index: dict[str, str]) -> list[list]:
    """Extrait toutes les entrées sous forme de listes JSON-sérialisables."""
    data: list[list] = []
    for div in soup.find_all("div", class_="lexical_entry", id=True):
        entry_id = str(div["id"])
        header_p = div.find("p", class_="lexical_entry_header")
        if header_p is None:
            continue
        strong = header_p.find("strong")
        strong_text = strong.get_text("") if strong else ""
        arabic_word = first_arabic_run(strong_text) or first_arabic_run(header_p.get_text(""))
        if not arabic_word:
            continue
        radicals = to_radicals(arabic_word, norm_hamza=True)
        if not radicals:
            continue

        header_p_clean = copy.copy(header_p)
        for fn in header_p_clean.find_all(class_="fn-ref"):
            fn.decompose()
        header_html = re.sub(
            r'^(<br\s*/?>\s*)+', '',
            header_p_clean.decode_contents().strip(),
            flags=re.IGNORECASE,
        )

        id_parts = entry_id.split("-")
        sequence_id = "-".join(id_parts[:2]) if len(id_parts) >= 2 else ""
        sequence_label = label_index.get(sequence_id, "")

        parent_chain = get_parent_chain(entry_id, label_index)
        parent_items = [[pid, lbl] for pid, lbl in parent_chain.items()]

        # Détection des emprunts : attribut data-type="emprunt" (marquage manuel)
        # OU marqueur textuel dans le contenu de l'entrée
        full_text = div.get_text(" ")
        foreign = 1 if (div.get("data-type") == "emprunt" or is_foreign_entry(full_text)) else 0

        data.append([arabic_word, radicals, header_html, sequence_id, sequence_label, entry_id, parent_items, foreign])

    print(f"[INFO] {len(data)} entrées extraites.", file=sys.stderr)
    return data



