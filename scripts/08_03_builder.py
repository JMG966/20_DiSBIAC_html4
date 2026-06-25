#!/usr/bin/env python3
"""
08c_builder.py — Génération HTML (lettre unique, index, widget).
Importé via importlib par 08_filter_pipeline.
"""

from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup

_SCRIPTS_DIR = Path(__file__).parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

_idx    = importlib.import_module("08a_index")
_assets = importlib.import_module("08b_assets")

# Alias (utilisés dans generate_html, _format_path, inject_widget…)
LETTER_NAMES    = _idx.LETTER_NAMES
ORDINALS        = _idx.ORDINALS
ARABIC_ALPHABET = _idx.ARABIC_ALPHABET
HAMZA_MAP       = _idx.HAMZA_MAP
EntryRecord     = _idx.EntryRecord      # type: ignore[attr-defined]
_CSS            = _assets._CSS          # type: ignore[attr-defined]
_HTML_TEMPLATE  = _assets._HTML_TEMPLATE  # type: ignore[attr-defined]
_WIDGET_MARKER  = _assets._WIDGET_MARKER  # type: ignore[attr-defined]
_WIDGET_SCRIPT  = _assets._WIDGET_SCRIPT  # type: ignore[attr-defined]

def _highlight_radicals(radicals: str, pos: int) -> str:
    """Retourne le squelette consonantique avec la lettre à la position cible en rouge."""
    parts = []
    for i, ch in enumerate(radicals, 1):
        if i == pos:
            parts.append(f'<span class="target">{ch}</span>')
        else:
            parts.append(ch)
    return " ".join(parts)


def _format_path(rec: Any, source_file_name: str) -> str:
    """Construit le chemin HTML (fascicule > séquence > sens > id)."""
    parts = []
    for pid, label in rec.parent_chain.items():
        # Lien vers l'entrée parente dans le fichier source
        href = f"{source_file_name}#{pid}"
        truncated = (label[:80] + "…") if len(label) > 80 else label
        parts.append(f'<a href="{href}" target="disbiac_window">{truncated}</a>')
    return " &rsaquo; ".join(parts)


def generate_html(
    results: dict[int, list[Any]],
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


def build_index_html(
    soup: BeautifulSoup,
    label_index: "dict[str, str]",
    corpus_path: Path,
    output_dir: Path,
) -> None:
    """Génère docs/08_filter_by_radical.html."""
    import json

    print("[INFO] Extraction de toutes les entr\u00e9es\u2026", file=sys.stderr)
    all_data    = _idx.extract_all_entries(soup, label_index)
    json_data   = json.dumps(all_data, ensure_ascii=False, separators=(",", ":"))
    corpus_name = corpus_path.name
    corpus_rel  = corpus_name
    n_total     = len(all_data)

    keyboard_btns = "\n".join(
        f'<button class="kb-btn" data-letter="{ch}" title="{_idx.LETTER_NAMES.get(ch, ch)}">'
        f'<span class="ar">{ch}</span>'
        f'<span class="kb-tr">{_idx.LETTER_NAMES.get(ch, ch)}</span>'
        f'</button>'
        for ch in _idx.ARABIC_ALPHABET
    )
    hamza_map_js    = json.dumps(
        {chr(k): chr(v) for k, v in _idx.HAMZA_MAP.items()}, ensure_ascii=False
    )
    letter_names_js = json.dumps(_idx.LETTER_NAMES, ensure_ascii=False)
    ordinals_js     = json.dumps(_idx.ORDINALS,     ensure_ascii=False)
    ar_alpha_js     = json.dumps(_idx.ARABIC_ALPHABET, ensure_ascii=False)

    # Nom du fichier ODT source (déduit du nom du corpus : {stem}_05 → {stem}.odt)
    import re as _re
    odt_name = _re.sub(r'_\d+$', '', corpus_path.stem) + '.odt'
    rib_info = (
        f'    <span id="rib-info"><em>Source\u00a0: {odt_name}</em></span>\n'
    )

    # ── Contenu de l'onglet Aide (les_refs/aide.html) ──────────────────────
    _aide_path = _SCRIPTS_DIR.parent / "les_refs" / "aide.html"
    _help_content = _aide_path.read_text(encoding="utf-8").strip() if _aide_path.exists() else ""

    html = (
        _assets._INDEX_HTML_HEADER
        + _assets._CSS
        + _assets._INDEX_CSS_EXTRA
        + rib_info
        + _assets._INDEX_HTML_MID1
        + f'          <div id="kb-popup">{keyboard_btns}</div>\n'
        + _assets._INDEX_HTML_MID2.replace("{HELP_CONTENT}", _help_content)
        + f"const ENTRIES      = {json_data};\n"
        + f'const CORPUS       = "{corpus_rel}";\n'
        + f"const LETTER_NAMES = {letter_names_js};\n"
        + f"const HAMZA_NORM   = {hamza_map_js};\n"
        + f"const ORDINALS     = {ordinals_js};\n"
        + f"const AR_ALPHA     = {ar_alpha_js};\n"
        + _assets._INDEX_JS_STATIC
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    html = html.replace('body.dark-mode { ', 'html.dark-mode body { ')
    html = html.replace('body.dark-mode ', 'html.dark-mode ')
    html = html.replace('body.cb { ', 'html.cb body { ')
    html = html.replace('body.cb ', 'html.cb ')
    out_path = output_dir / "08_filter_by_radical.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"[OK] Index g\u00e9n\u00e9r\u00e9 : {out_path}", file=sys.stderr)
    print(str(out_path))


def inject_widget(corpus_path: Path) -> None:
    html = corpus_path.read_text(encoding="utf-8")
    if _WIDGET_MARKER in html:
        print("[INFO] Widget déjà présent, rien à faire.", file=sys.stderr)
        return
    if "</body>" not in html:
        print("[ERREUR] Balise </body> introuvable.", file=sys.stderr)
        sys.exit(1)
    html = html.replace("</body>", _WIDGET_SCRIPT + "\n</body>", 1)
    corpus_path.write_text(html, encoding="utf-8")
    print(f"[OK] Widget injecté dans {corpus_path}", file=sys.stderr)


def remove_widget(corpus_path: Path) -> None:
    html = corpus_path.read_text(encoding="utf-8")
    if _WIDGET_MARKER not in html:
        print("[INFO] Widget absent, rien à retirer.", file=sys.stderr)
        return
    pattern = re.compile(re.escape(_WIDGET_MARKER) + r".*?</script>\s*", re.DOTALL)
    html = pattern.sub("", html)
    corpus_path.write_text(html, encoding="utf-8")
    print(f"[OK] Widget retiré de {corpus_path}", file=sys.stderr)


# ── Mode --list-letters ───────────────────────────────────────────────────────


