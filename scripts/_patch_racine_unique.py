#!/usr/bin/env python3
"""
Patch 08_filter_by_radical.html (avant encodage b64 dans 10_merge.py).

Modifications :
  1. Nouveau groupe FILTRES dans les onglets Radicale et Digramme :
       - "Par sections" : multi-select sur TOUTES les sous-rubriques de (k) autres_items :
         direct (n/e/g/j/o/t/c/p), termes_scitech (l/d/z/h/a), renvois (r/u/v/y)
       - "Racine unique" : une seule ligne par radicale (clé = lettres uniquement,
         sans le sous-span R1–R2) ; masque la colonne Description
  2. Export Tableau .doc quand Racine unique actif :
       colonnes Mot arabe + Radicales + Chemin/ID
       (au lieu de Chemin/ID + Entrée lexicale)
"""
import re, base64, sys, pathlib

HTML_PATH = pathlib.Path(__file__).parent.parent / "docs" / "20260325_DiSBIAC_merged.html"

# ── Toutes les rubriques filtrables, dans l'ordre d'affichage ─────────────────
# Groupe 0 : structurel (séquence / sens / sémantisme)
# Groupe 1 : autres_items directs (k → x)
# Groupe 2 : termes_scitech (i) → l, d, z, h, a
# Groupe 3 : renvois (r) → r, u, v, y
_AUTRES_ITEMS = [
    # — structurel ─────────────────────────────────────────────────────────────
    ('q', 's\u00e9quence'),
    ('s', 'sens'),
    ('m', 's\u00e9mantisme'),
    # — direct sous k ──────────────────────────────────────────────────────────
    ('n', 'noms de base'),
    ('e', 'emprunts'),
    ('g', 'term.\u00a0gram.'),
    ('j', 'interjections'),
    ('o', 'onomatop\u00e9es'),
    ('t', 'mot isol\u00e9'),
    ('c', 'mots compos\u00e9s'),
    ('p', 'inexpliqués'),
    # — (i) termes_scitech ─────────────────────────────────────────────────────
    ('l', 'le cas'),
    ('d', 'diverses'),
    ('z', 'bota./zoo.'),
    ('h', 'habillement'),
    ('a', 'autres termes'),
    # — (r) renvois ────────────────────────────────────────────────────────────
    ('r', 'renvois'),
    ('u', 'autres renvois'),
    ('v', 'renvoi vers'),
    ('y', 'renvoi s\u00e9q.\u00a0inv.'),
]

# ── CSS ───────────────────────────────────────────────────────────────────────
CSS_PATCH = """
    /* ── sect-hidden (filtre Par sections) ─────────────────────────────── */
    tbody tr.sect-hidden { display: none !important; }
    /* ── Groupe FILTRES ─────────────────────────────────────────────────── */
    .sect-drop-wrap { position: relative; display: inline-flex; align-items: center; }
    .sect-filter-btn {
      font-size: .82em; font-family: inherit; padding: 2px 8px 2px 4px;
      border: 1px solid #c0c8ef; border-radius: 3px;
      background: #fff; color: #333; cursor: pointer;
      min-width: 140px; max-width: 200px; text-align: left;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
      position: relative;
    }
    .sect-filter-btn::after { content: '\\25BE'; position: absolute; right: 5px; top: 50%; transform: translateY(-50%); }
    .sect-filter-btn:disabled { opacity: .38; cursor: default; }
    .sect-filter-btn.has-filter { background: #dce0f8; border-color: #8898cc; color: #1a1a8c; font-weight: 600; }
    .sect-filter-popup {
      display: none; position: absolute; top: calc(100% + 3px); left: 0;
      z-index: 9999; background: #fff; border: 1px solid #c0c8ef;
      border-radius: 6px; box-shadow: 0 4px 16px rgba(0,0,0,.18);
      min-width: 200px; max-height: 70vh; overflow-y: auto;
      padding: 4px 0;
    }
    .sect-filter-popup.open { display: block; }
    .rub-item { display: flex; align-items: center; gap: 6px;
      padding: 3px 10px; cursor: pointer; font-size: .85em; white-space: nowrap; }
    .rub-item:hover { background: #f0f4ff; }
    .rub-item input[type=checkbox] { cursor: pointer; flex-shrink: 0; }
    .rub-sep { border: none; border-top: 1px solid #e0e0e8; margin: 3px 0; }
    body.dark-mode .rub-item:hover { background: #2a2a4a; }
    body.dark-mode .rub-sep { border-color: #444; }
    .racine-unique-label {
      display: inline-flex; align-items: center; gap: .35em;
      font-size: .82em; font-weight: 500; cursor: pointer;
      padding: .18em .55em; border-radius: 4px;
      border: 1px solid #b8bfe8; color: #334;
      background: #f4f5fb; white-space: nowrap; user-select: none;
      transition: background .15s, border-color .15s;
    }
    .racine-unique-label:hover { background: #e8ebf8; border-color: #8898cc; }
    .racine-unique-label input[type=checkbox] { margin: 0; cursor: pointer; accent-color: #5566cc; }
    .racine-unique-label.active {
      background: #e0e4f8; border-color: #5566cc; color: #223; font-weight: 700;
    }
    body.dark-mode .sect-filter-btn { background: #252535; color: #ccc; border-color: #444; }
    body.dark-mode .sect-filter-btn.has-filter { background: #2a2a5a; border-color: #5a5a9a; color: #8abaff; }
    body.dark-mode .sect-filter-popup { background: #252535; border-color: #444; }
    body.dark-mode .racine-unique-label { background: #1e2035; border-color: #445; color: #aab; }
    body.dark-mode .racine-unique-label:hover  { background: #2a2a5a; border-color: #5a5a9a; }
    body.dark-mode .racine-unique-label.active { background: #1e2550; border-color: #8888dd; color: #cce; }
    .rub-item-grp { font-size: .75em; color: #888; text-transform: uppercase; letter-spacing: .05em; font-weight: 600; white-space: nowrap; }
    .rub-item-sub { padding-left: 1.4em; }
"""

# ── HTML – groupe FILTRES (rad) ───────────────────────────────────────────────

def _make_sect_opts(which):
    """Structure identique à 'Choix des rubriques', avec sélecteurs de groupe :
      - séquence / sens / sémantisme (sans titre)
      - hr + case-groupe 'Autres items'        → n e g j o t c p
      - hr + case-groupe 'Sci. ou tech.'       → l d z h a
      - hr + case-groupe 'Renvois'             → r u v y
    Les cases de groupe sont des master-checkboxes (cochent/déchochent leur groupe).
    """
    lines = []

    # — Groupe 0 : structurel (q s m) — sans titre ────────────────────────────
    for v, lbl in _AUTRES_ITEMS[:3]:
        lines.append(
            f'              <label class="rub-item">'
            f'<input type="checkbox" class="sect-chk-{which}" value="{v}" checked> {lbl}</label>'
        )

    # — Groupe 1 : Autres items ────────────────────────────────────────────────
    lines.append('              <hr class="rub-sep">')
    lines.append(
        f'              <label class="rub-item rub-item-grp">'
        f'<input type="checkbox" class="sect-grp-chk-{which}" data-grp="autres" checked>'
        f' Autres items</label>'
    )
    for v, lbl in _AUTRES_ITEMS[3:11]:
        lines.append(
            f'              <label class="rub-item rub-item-sub">'
            f'<input type="checkbox" class="sect-chk-{which}" data-grp="autres" value="{v}" checked> {lbl}</label>'
        )

    # — Groupe 2 : Scientifique ou technique ───────────────────────────────────
    lines.append('              <hr class="rub-sep">')
    lines.append(
        f'              <label class="rub-item rub-item-grp">'
        f'<input type="checkbox" class="sect-grp-chk-{which}" data-grp="scitech" checked>'
        f' Scientifique ou technique</label>'
    )
    for v, lbl in _AUTRES_ITEMS[11:16]:
        lines.append(
            f'              <label class="rub-item rub-item-sub">'
            f'<input type="checkbox" class="sect-chk-{which}" data-grp="scitech" value="{v}" checked> {lbl}</label>'
        )

    # — Groupe 3 : Renvois ─────────────────────────────────────────────────────
    lines.append('              <hr class="rub-sep">')
    lines.append(
        f'              <label class="rub-item rub-item-grp">'
        f'<input type="checkbox" class="sect-grp-chk-{which}" data-grp="renvois" checked>'
        f' Renvois</label>'
    )
    for v, lbl in _AUTRES_ITEMS[16:]:
        lines.append(
            f'              <label class="rub-item rub-item-sub">'
            f'<input type="checkbox" class="sect-chk-{which}" data-grp="renvois" value="{v}" checked> {lbl}</label>'
        )

    return '\n'.join(lines)

def _make_filtres_group(which):
    inner_id = 'rad-filtres-inner' if which == 'rad' else 'big-filtres-inner'
    return (
        f'      <div class="rib-group" id="grp-{which}-filtres" style="display:none">\n'
        f'        <div class="rib-group-btns" id="{inner_id}">\n'
        f'          <div class="sect-drop-wrap">\n'
        f'            <button class="sect-filter-btn" id="sect-filter-btn-{which}" disabled>Choix des rubriques</button>\n'
        f'            <div class="sect-filter-popup" id="sect-filter-popup-{which}">\n'
        f'              <label class="rub-item"><input type="checkbox" id="sect-chk-all-{which}" checked> Toutes sections</label>\n'
        f'              <hr class="rub-sep">\n'
        + _make_sect_opts(which) + '\n'
        f'            </div>\n'
        f'          </div>\n'
        f'          <label class="racine-unique-label" id="racine-unique-{which}-label"\n'
        f'            title="Une seule entr\u00e9e par radicale unique&#10;Masque la colonne Description">\n'
        f'            <input type="checkbox" id="chk-racine-unique-{which}" onchange="_toggleRacineUnique(\'{which}\')"> Racine\u00a0unique\n'
        f'          </label>\n'
        f'        </div>\n'
        f'        <div class="rib-group-label">Filtres</div>\n'
        f'      </div>\n'
    )

HTML_FILTRES_RAD = _make_filtres_group('rad')
HTML_FILTRES_BIG = _make_filtres_group('big')

# ── JS principal ──────────────────────────────────────────────────────────────
_autres_js = str([v for v, _ in _AUTRES_ITEMS])  # ['n','e',...]

JS_PATCH = f"""
// ── FILTRES : Par sections + Racine unique ───────────────────────────────────
var _AUTRES_ITEMS_RUBS = {_autres_js};
var _sectFiltersRad = new Set(_AUTRES_ITEMS_RUBS);
var _sectFiltersBig = new Set(_AUTRES_ITEMS_RUBS);
var _racineUniqueRad = false, _racineUniqueBig = false;

/* ── Par sections ────────────────────────────────────────────────────────── */
function _applySectFilter(areaId, which) {{
  var sectFilters = (which === 'rad') ? _sectFiltersRad : _sectFiltersBig;
  var area = document.getElementById(areaId);
  if (!area) return;
  area.querySelectorAll('tbody tr[data-rub]').forEach(function(r) {{
    var rub = r.dataset.rub;
    r.classList.toggle('sect-hidden', !sectFilters.has(rub));
  }});
  area.querySelectorAll('.pos-section').forEach(function(s) {{
    var hasVisible = Array.from(s.querySelectorAll('tbody tr')).some(function(r) {{
      return r.style.display !== 'none'
          && !r.classList.contains('rub-hidden')
          && !r.classList.contains('foreign-hidden')
          && !r.classList.contains('sect-hidden')
          && !r.classList.contains('rad-unique-hidden');
    }});
    s.style.display = (hasVisible && (!_currentPosFilter || s.id === 'pos-' + _currentPosFilter)) ? '' : 'none';
  }});
  /* Si Racine unique actif, le relancer pour recalculer la déduplication */
  var _ruWhich = (areaId === 'results-area') ? 'rad' : 'big';
  var _ruActive = (_ruWhich === 'rad') ? _racineUniqueRad : _racineUniqueBig;
  if (_ruActive) {{ _applyRacineUnique(areaId, true); return; }}
  _refreshBadges(areaId);
  applySticky();
}}

function _sectFilterUpdate(which) {{
  var popup = document.getElementById('sect-filter-popup-' + which);
  var btn   = document.getElementById('sect-filter-btn-' + which);
  if (!popup || !btn) return;
  var sectFilters = (which === 'rad') ? _sectFiltersRad : _sectFiltersBig;
  sectFilters.clear();
  popup.querySelectorAll('input.sect-chk-' + which + ':checked').forEach(function(c) {{
    sectFilters.add(c.value);
  }});
  /* Sync cases de groupe */
  ['autres', 'scitech', 'renvois'].forEach(function(grp) {{
    var grpChk = popup.querySelector('input.sect-grp-chk-' + which + '[data-grp="' + grp + '"]');
    if (!grpChk) return;
    var items = Array.from(popup.querySelectorAll('input.sect-chk-' + which + '[data-grp="' + grp + '"]'));
    var checkedCount = items.filter(function(c) {{ return c.checked; }}).length;
    grpChk.checked       = checkedCount === items.length;
    grpChk.indeterminate = checkedCount > 0 && checkedCount < items.length;
  }});
  var allChk = document.getElementById('sect-chk-all-' + which);
  if (allChk) {{
    allChk.checked = Array.from(popup.querySelectorAll('input.sect-chk-' + which))
                         .every(function(c) {{ return c.checked; }});
  }}
  btn.classList.toggle('has-filter', sectFilters.size < _AUTRES_ITEMS_RUBS.length);
  var areaId = (which === 'rad') ? 'results-area' : 'big-results-area';
  _applySectFilter(areaId, which);
}}

function _sectFilterEnable(which) {{
  var btn = document.getElementById('sect-filter-btn-' + which);
  if (btn) btn.disabled = false;
}}

function _resetSectFilter(which) {{
  var popup = document.getElementById('sect-filter-popup-' + which);
  if (popup) popup.querySelectorAll('input[type=checkbox]').forEach(function(c) {{ c.checked = true; }});
  var btn = document.getElementById('sect-filter-btn-' + which);
  if (btn) {{ btn.disabled = true; btn.classList.remove('has-filter'); }}
  if (which === 'rad') _sectFiltersRad = new Set(_AUTRES_ITEMS_RUBS);
  else                 _sectFiltersBig = new Set(_AUTRES_ITEMS_RUBS);
}}

/* ── Popup sect-filter ───────────────────────────────────────────────────── */
(function() {{
  ['rad', 'big'].forEach(function(which) {{
    var btn   = document.getElementById('sect-filter-btn-' + which);
    var popup = document.getElementById('sect-filter-popup-' + which);
    if (!btn || !popup) return;
    btn.addEventListener('click', function(e) {{
      if (btn.disabled) return;
      e.stopPropagation();
      popup.classList.toggle('open');
    }});
    popup.addEventListener('click', function(e) {{ e.stopPropagation(); }});
    popup.addEventListener('change', function(e) {{
      var chk = e.target;
      if (chk.id === 'sect-chk-all-' + which) {{
        /* "Toutes sections" : coche/décoche tout */
        popup.querySelectorAll('input.sect-chk-' + which).forEach(function(c) {{ c.checked = chk.checked; }});
        popup.querySelectorAll('input.sect-grp-chk-' + which).forEach(function(c) {{
          c.checked = chk.checked; c.indeterminate = false;
        }});
      }} else if (chk.classList.contains('sect-grp-chk-' + which)) {{
        /* Case de groupe : propage à tous les enfants */
        var grp = chk.dataset.grp;
        popup.querySelectorAll('input.sect-chk-' + which + '[data-grp="' + grp + '"]')
             .forEach(function(c) {{ c.checked = chk.checked; }});
      }}
      _sectFilterUpdate(which);
    }});
  }});
  document.addEventListener('click', function() {{
    document.querySelectorAll('.sect-filter-popup.open').forEach(function(p) {{ p.classList.remove('open'); }});
  }});
}})();

/* ── Racine unique ────────────────────────────────────────────────────────── */
function _toggleRacineUnique(which) {{
  var isOn  = document.getElementById('chk-racine-unique-' + which).checked;
  var label = document.getElementById('racine-unique-' + which + '-label');
  if (which === 'rad') _racineUniqueRad = isOn;
  else                 _racineUniqueBig = isOn;
  if (label) label.classList.toggle('active', isOn);
  var areaId = (which === 'rad') ? 'results-area' : 'big-results-area';
  _applyRacineUnique(areaId, isOn);
}}

function _applyRacineUnique(areaId, isOn) {{
  var area = document.getElementById(areaId);
  if (!area) return;
  area.querySelectorAll('td.desc').forEach(function(td) {{ td.style.display = isOn ? 'none' : ''; }});
  area.querySelectorAll('thead th').forEach(function(th) {{
    if (th.textContent.trim() === 'Description') th.style.display = isOn ? 'none' : '';
  }});
  if (isOn) {{
    var seen = {{}};
    area.querySelectorAll('tbody tr[data-rad]').forEach(function(row) {{
      if (row.classList.contains('rub-hidden') || row.classList.contains('foreign-hidden') || row.classList.contains('sect-hidden')) return;
      var radSpan = row.querySelector('span.rad');
      var key = '';
      if (radSpan) {{
        var clone = radSpan.cloneNode(true);
        clone.querySelectorAll('span').forEach(function(s) {{ s.remove(); }});
        key = clone.textContent.replace(/\\s+/g, '');
      }}
      if (seen[key]) {{
        row.classList.add('rad-unique-hidden');
        row.style.display = 'none';
      }} else {{
        seen[key] = true;
        row.classList.remove('rad-unique-hidden');
      }}
    }});
  }} else {{
    area.querySelectorAll('tr.rad-unique-hidden').forEach(function(row) {{
      row.classList.remove('rad-unique-hidden');
      row.style.display = '';
    }});
    _applyRubFilter(areaId);
    _applyForeignFilter(areaId);
    var which2 = (areaId === 'results-area') ? 'rad' : 'big';
    _applySectFilter(areaId, which2);
  }}
  _refreshBadges(areaId);
  applySticky();
}}

function _resetRacineUnique(which) {{
  var chk   = document.getElementById('chk-racine-unique-' + which);
  var label = document.getElementById('racine-unique-' + which + '-label');
  if (chk)   chk.checked = false;
  if (label) label.classList.remove('active');
  if (which === 'rad') _racineUniqueRad = false;
  else                 _racineUniqueBig = false;
}}
"""

# ── exportSelDoc ──────────────────────────────────────────────────────────────
EXPORT_DOC_OLD = """function exportSelDoc(areaId) {
  var area = document.getElementById(areaId);"""

EXPORT_DOC_NEW = """function exportSelDoc(areaId) {
  var _ruIsOn = (areaId === 'results-area') ? _racineUniqueRad : _racineUniqueBig;
  var area = document.getElementById(areaId);"""

EXPORT_DOC_TH_OLD = (
    "    bodyHtml += '<table><thead><tr>'\n"
    "      +'<th style=\"width:30%\" dir=\"ltr\">Chemin\\u00a0/ ID</th>'\n"
    "      +'<th dir=\"ltr\">Entr\\u00e9e lexicale</th>'\n"
    "      +'</tr></thead><tbody>';"
)
EXPORT_DOC_TH_NEW = (
    "    bodyHtml += '<table><thead><tr>'\n"
    "      +(_ruIsOn\n"
    "        ? '<th dir=\"rtl\" style=\"font-family:Traditional Arabic,serif;\">Mot arabe</th>'\n"
    "          +'<th dir=\"ltr\">Radicales</th>'\n"
    "          +'<th style=\"width:30%\" dir=\"ltr\">Chemin\\u00a0/ ID</th>'\n"
    "        : '<th style=\"width:30%\" dir=\"ltr\">Chemin\\u00a0/ ID</th>'\n"
    "          +'<th dir=\"ltr\">Entr\\u00e9e lexicale</th>')\n"
    "      +'</tr></thead><tbody>';"
)

EXPORT_DOC_CELL_OLD = (
    "      var dCell = r.querySelector('td.desc');\n"
    "      var pCell = r.querySelector('td.path');\n"
    "      var dHtml = dCell ? _prepForWord(dCell) : '\\u2014';\n"
    "      var pClone = pCell ? pCell.cloneNode(true) : null;\n"
    "      if (pClone) { var badge = pClone.querySelector('.id-badge'); if (badge) badge.remove(); }\n"
    "      var pText = pClone ? pClone.innerText.replace(/\\s+/g,' ').trim() : '';\n"
    "      bodyHtml += '<tr>'\n"
    "        +'<td style=\"width:30%;vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;'\n"
    "        +'font-family:Times New Roman,serif;font-size:10pt;color:#333;\" dir=\"ltr\">'\n"
    "        +'<p style=\"margin:0\">'+pText+'</p></td>'\n"
    "        +'<td style=\"vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;\" dir=\"ltr\">'\n"
    "        +'<p style=\"margin:0;font-family:Times New Roman,serif;font-size:12pt;\">'+dHtml+'</p></td>'\n"
    "        +'</tr>';"
)
EXPORT_DOC_CELL_NEW = (
    "      var dCell = r.querySelector('td.desc');\n"
    "      var pCell = r.querySelector('td.path');\n"
    "      var dHtml = dCell ? _prepForWord(dCell) : '\\u2014';\n"
    "      var pClone = pCell ? pCell.cloneNode(true) : null;\n"
    "      if (pClone) { var badge = pClone.querySelector('.id-badge'); if (badge) badge.remove(); }\n"
    "      var pText = pClone ? pClone.innerText.replace(/\\s+/g,' ').trim() : '';\n"
    "      var arSpan = r.querySelector('td span.ar');\n"
    "      var radSpan = r.querySelector('td span.rad');\n"
    "      var arText = arSpan ? arSpan.textContent.trim() : '';\n"
    "      var radClone = radSpan ? radSpan.cloneNode(true) : null;\n"
    "      if (radClone) { radClone.querySelectorAll('span').forEach(function(s){s.remove();}); }\n"
    "      var radText = radClone ? radClone.textContent.trim() : '';\n"
    "      bodyHtml += '<tr>'\n"
    "        +(_ruIsOn\n"
    "          ? '<td style=\"vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;'\n"
    "            +'font-family:Traditional Arabic,Arabic Typesetting,serif;font-size:14pt;'\n"
    "            +'direction:rtl;text-align:right;\" dir=\"rtl\">'+arText+'</td>'\n"
    "            +'<td style=\"vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;'\n"
    "            +'font-family:Traditional Arabic,Arabic Typesetting,serif;font-size:13pt;'\n"
    "            +'direction:rtl;text-align:right;\" dir=\"rtl\">'+radText+'</td>'\n"
    "            +'<td style=\"width:30%;vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;'\n"
    "            +'font-family:Times New Roman,serif;font-size:10pt;color:#333;\" dir=\"ltr\">'\n"
    "            +'<p style=\"margin:0\">'+pText+'</p></td>'\n"
    "          : '<td style=\"width:30%;vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;'\n"
    "            +'font-family:Times New Roman,serif;font-size:10pt;color:#333;\" dir=\"ltr\">'\n"
    "            +'<p style=\"margin:0\">'+pText+'</p></td>'\n"
    "            +'<td style=\"vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;\" dir=\"ltr\">'\n"
    "            +'<p style=\"margin:0;font-family:Times New Roman,serif;font-size:12pt;\">'+dHtml+'</p></td>')\n"
    "        +'</tr>';"
)

# ── _refreshBadges : ajouter sect-hidden + rad-unique-hidden dans isVis* ──────
REFRESH_ISVIS_OLD = (
    "  var isVisForPos = function(r) {\n"
    "    if (r.style.display === 'none') return false;\n"
    "    if (r.classList.contains('rub-hidden')) return false;\n"
    "    if (r.classList.contains('foreign-hidden')) return false;\n"
    "    return true;\n"
    "  };\n"
    "  // isVisForRad  : pour badges RACINE → ignore filtre RACINE (style.display)\n"
    "  //                respecte POSITION (section parente) + EMPRUNTS + Rubrique\n"
    "  var isVisForRad = function(r) {\n"
    "    if (r.classList.contains('rub-hidden')) return false;\n"
    "    if (r.classList.contains('foreign-hidden')) return false;\n"
    "    var sec = r.closest('.pos-section');\n"
    "    if (sec && sec.style.display === 'none') return false;\n"
    "    return true;\n"
    "  };\n"
    "  // isVisForForeign : pour compteur EMPRUNTS → ignore foreign-hidden\n"
    "  //                   respecte POSITION + RACINE + Rubrique\n"
    "  var isVisForForeign = function(r) {\n"
    "    if (r.style.display === 'none') return false;\n"
    "    if (r.classList.contains('rub-hidden')) return false;\n"
    "    var sec = r.closest('.pos-section');\n"
    "    if (sec && sec.style.display === 'none') return false;\n"
    "    return true;\n"
    "  };\n"
    "  // isVis complet (tous filtres) → uniquement pour pos-count h2 (affichage réel)\n"
    "  var isVis = function(r) {\n"
    "    if (r.style.display === 'none') return false;\n"
    "    if (r.classList.contains('rub-hidden')) return false;\n"
    "    if (r.classList.contains('foreign-hidden')) return false;\n"
    "    var sec = r.closest('.pos-section');\n"
    "    if (sec && sec.style.display === 'none') return false;\n"
    "    return true;\n"
    "  };"
)
REFRESH_ISVIS_NEW = (
    "  var isVisForPos = function(r) {\n"
    "    if (r.style.display === 'none') return false;\n"
    "    if (r.classList.contains('rub-hidden')) return false;\n"
    "    if (r.classList.contains('foreign-hidden')) return false;\n"
    "    if (r.classList.contains('sect-hidden')) return false;\n"
    "    if (r.classList.contains('rad-unique-hidden')) return false;\n"
    "    return true;\n"
    "  };\n"
    "  // isVisForRad  : pour badges RACINE → ignore filtre RACINE (style.display)\n"
    "  //                respecte POSITION + EMPRUNTS + Rubrique + Filtres\n"
    "  var isVisForRad = function(r) {\n"
    "    if (r.classList.contains('rub-hidden')) return false;\n"
    "    if (r.classList.contains('foreign-hidden')) return false;\n"
    "    if (r.classList.contains('sect-hidden')) return false;\n"
    "    if (r.classList.contains('rad-unique-hidden')) return false;\n"
    "    var sec = r.closest('.pos-section');\n"
    "    if (sec && sec.style.display === 'none') return false;\n"
    "    return true;\n"
    "  };\n"
    "  // isVisForForeign : pour compteur EMPRUNTS → ignore foreign-hidden\n"
    "  //                   respecte POSITION + RACINE + Rubrique + Filtres\n"
    "  var isVisForForeign = function(r) {\n"
    "    if (r.style.display === 'none') return false;\n"
    "    if (r.classList.contains('rub-hidden')) return false;\n"
    "    if (r.classList.contains('sect-hidden')) return false;\n"
    "    if (r.classList.contains('rad-unique-hidden')) return false;\n"
    "    var sec = r.closest('.pos-section');\n"
    "    if (sec && sec.style.display === 'none') return false;\n"
    "    return true;\n"
    "  };\n"
    "  // isVis complet (tous filtres) → uniquement pour pos-count h2 (affichage réel)\n"
    "  var isVis = function(r) {\n"
    "    if (r.style.display === 'none') return false;\n"
    "    if (r.classList.contains('rub-hidden')) return false;\n"
    "    if (r.classList.contains('foreign-hidden')) return false;\n"
    "    if (r.classList.contains('sect-hidden')) return false;\n"
    "    if (r.classList.contains('rad-unique-hidden')) return false;\n"
    "    var sec = r.closest('.pos-section');\n"
    "    if (sec && sec.style.display === 'none') return false;\n"
    "    return true;\n"
    "  };"
)

# ── _applyForeignFilter : ajouter sect-hidden + rad-unique-hidden ─────────────
FOREIGN_OLD = (
    "      .some(function(r) { return r.style.display !== 'none' && "
    "!r.classList.contains('rub-hidden') && !r.classList.contains('foreign-hidden'); });"
)
FOREIGN_NEW = (
    "      .some(function(r) { return r.style.display !== 'none' && "
    "!r.classList.contains('rub-hidden') && !r.classList.contains('foreign-hidden') && "
    "!r.classList.contains('sect-hidden') && !r.classList.contains('rad-unique-hidden'); });"
)

# ── _syncGroups ───────────────────────────────────────────────────────────────
SYNC_OLD = (
    "    ['grp-rad-sel',    'sel-action-bar'],\n"
    "    ['grp-big-racine', 'big-rad-len-bar'],\n"
    "    ['grp-big-sel',    'big-sel-action-bar'],\n"
)
SYNC_NEW = (
    "    ['grp-rad-sel',     'sel-action-bar'],\n"
    "    ['grp-rad-filtres', 'sel-action-bar'],\n"
    "    ['grp-big-racine',  'big-rad-len-bar'],\n"
    "    ['grp-big-sel',     'big-sel-action-bar'],\n"
    "    ['grp-big-filtres', 'big-sel-action-bar'],\n"
)

# ── Activer sect-filter (rad) ─────────────────────────────────────────────────
SECT_ENABLE_OLD_RAD = (
    "    _rubFilterEnable();\n"
    "    document.querySelectorAll('.kb-btn')"
)
SECT_ENABLE_NEW_RAD = (
    "    _rubFilterEnable();\n"
    "    _sectFilterEnable('rad');\n"
    "    document.querySelectorAll('.kb-btn')"
)

# ── Activer sect-filter (big) ─────────────────────────────────────────────────
SECT_ENABLE_OLD_BIG = (
    "    _rubFilterEnable();\n"
    "    document.getElementById('big-status').textContent='';\n"
)
SECT_ENABLE_NEW_BIG = (
    "    _rubFilterEnable();\n"
    "    _sectFilterEnable('big');\n"
    "    document.getElementById('big-status').textContent='';\n"
)

# ── doClear / clearBig ────────────────────────────────────────────────────────
DOCLEAR_OLD  = "function doClear() {"
DOCLEAR_NEW  = "function doClear() {\n  _resetSectFilter('rad');\n  _resetRacineUnique('rad');"
CLEARBIG_OLD = "function clearBig() {"
CLEARBIG_NEW = "function clearBig() {\n  _resetSectFilter('big');\n  _resetRacineUnique('big');"


def patch(src: str) -> str:
    import sys

    def rep(old, new, label):
        nonlocal src
        if old not in src:
            print(f"  [WARN] ancre introuvable : {label}", file=sys.stderr)
            return
        src = src.replace(old, new, 1)
        print(f"  [OK] {label}", file=sys.stderr)

    # 1. CSS
    rep("    /* ── Okabe-Ito Mode",
        CSS_PATCH + "    /* ── Okabe-Ito Mode",
        "CSS_PATCH")

    # 2. HTML – grp-rad-filtres
    RAD_FOREIGN_ANCHOR = (
        '      <div class="rib-group" id="grp-rad-foreign" style="display:none">\n'
        '        <div class="rib-group-btns">\n'
        '          <button class="btn-toggle-foreign" id="btn-toggle-foreign-rad"'
    )
    rep(RAD_FOREIGN_ANCHOR, HTML_FILTRES_RAD + RAD_FOREIGN_ANCHOR, "HTML_FILTRES_RAD")

    # 3. HTML – grp-big-filtres
    BIG_FOREIGN_ANCHOR = (
        '      <div class="rib-group" id="grp-big-foreign" style="display:none">\n'
        '        <div class="rib-group-btns">\n'
        '          <button class="btn-toggle-foreign" id="btn-toggle-foreign-big"'
    )
    rep(BIG_FOREIGN_ANCHOR, HTML_FILTRES_BIG + BIG_FOREIGN_ANCHOR, "HTML_FILTRES_BIG")

    # 4. JS principal
    rep("</script>\n</body>", JS_PATCH + "</script>\n</body>", "JS_PATCH")

    # 5-7. exportSelDoc
    rep(EXPORT_DOC_OLD,      EXPORT_DOC_NEW,      "EXPORT_DOC header")
    rep(EXPORT_DOC_TH_OLD,   EXPORT_DOC_TH_NEW,   "EXPORT_DOC th")
    rep(EXPORT_DOC_CELL_OLD, EXPORT_DOC_CELL_NEW, "EXPORT_DOC cells")

    # 8. _refreshBadges isVis*
    rep(REFRESH_ISVIS_OLD, REFRESH_ISVIS_NEW, "REFRESH_ISVIS")

    # 9. _applyForeignFilter
    rep(FOREIGN_OLD, FOREIGN_NEW, "FOREIGN_FILTER")

    # 10. _syncGroups
    rep(SYNC_OLD, SYNC_NEW, "_syncGroups")

    # 11-12. _sectFilterEnable calls
    rep(SECT_ENABLE_OLD_RAD, SECT_ENABLE_NEW_RAD, "sectFilterEnable rad")
    rep(SECT_ENABLE_OLD_BIG, SECT_ENABLE_NEW_BIG, "sectFilterEnable big")

    # 13-14. doClear / clearBig
    rep(DOCLEAR_OLD,  DOCLEAR_NEW,  "doClear")
    rep(CLEARBIG_OLD, CLEARBIG_NEW, "clearBig")

    # 15. Supprimer les tooltips natifs du navigateur sur td.path
    # (macOS Safari/Chrome affiche le texte complet d'une cellule tronquée)
    TD_PATH_OLD = '<td class="path">${formatPath(e.parents)}'
    TD_PATH_NEW = '<td class="path" title="">${formatPath(e.parents)}'
    count = src.count(TD_PATH_OLD)
    if count == 0:
        print("  [WARN] ancre introuvable : td.path title suppression", file=sys.stderr)
    else:
        src = src.replace(TD_PATH_OLD, TD_PATH_NEW)
        print(f"  [OK] td.path title suppression ({count} occurrence(s))", file=sys.stderr)

    return src


def main():
    import sys
    print(f"Lecture de {HTML_PATH} …")
    html = HTML_PATH.read_text(encoding="utf-8")

    m = re.search(r'(var _dfpB64\s*=\s*")([A-Za-z0-9+/=]+)(")', html)
    if not m:
        sys.exit("ERROR: _dfpB64 introuvable")
    print(f"  B64 length = {len(m.group(2))}")

    iframe = base64.b64decode(m.group(2)).decode("utf-8")
    print(f"  iframe décodé = {len(iframe):,} chars")

    patched = patch(iframe)
    if patched == iframe:
        sys.exit("ERROR: aucun remplacement effectué")
    print(f"  iframe patché = {len(patched):,} chars")

    new_b64 = base64.b64encode(patched.encode("utf-8")).decode("ascii")
    print(f"  nouveau B64 = {len(new_b64)}")

    new_html = html[:m.start(2)] + new_b64 + html[m.end(2):]
    HTML_PATH.write_text(new_html, encoding="utf-8")
    print(f"Fichier mis à jour : {HTML_PATH}")


if __name__ == "__main__":
    main()
