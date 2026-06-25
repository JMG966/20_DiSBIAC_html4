#!/usr/bin/env python3
"""
08b_assets.py — Constantes CSS, HTML et JS (assets statiques).
Importé via importlib par 08c_builder.
"""

# ── CSS page lettre unique ──────────────────────────────────────────────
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
        display: flex; align-items: center; gap: 5px;
        font-size: .95em; color: #1a1a8c;
        background: #e8eeff; border: 1px solid #c0c8ef;
        border-radius: 5px; padding: 2px 10px;
        cursor: pointer; transition: background .15s;
        font-family: inherit;
    }
    .show-all-btn:hover { background: #d0daff; }
    .show-all-btn .badge { background: #888; }
    .show-all-btn.active { background: #c06080; border-color: #a04060; color: #fff; }
    .show-all-btn.active .badge { background: #fff; color: #c06080; }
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
    if (showAll) showAll.classList.add('active');
  }} else {{
    secs.forEach(function(s) {{ s.style.display = s.id === 'pos-' + pos ? '' : 'none'; }});
    btns.forEach(function(b) {{ b.classList.toggle('active', b.dataset.pos == pos); }});
    if (showAll) showAll.classList.remove('active');
  }}
  _refreshBadges('results-area');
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




# ── En-tête HTML de la page index ──────────────────────────────────────
_INDEX_HTML_HEADER = (
    "<!DOCTYPE html>\n"
    '<html lang="fr" class="embedded">\n'
    "<head>\n"
    '  <meta charset="utf-8"/>\n'
    '  <meta name="viewport" content="width=device-width, initial-scale=1"/>\n'
    "  <title>Filtrage par radicale \u2014 DiSBIAC</title>\n"
    "  <script>(function(){try{var t=localStorage.getItem('disbiac-theme');"
    "if(t==='dark')document.documentElement.className+=' dark-mode';"
    "else if(t==='okabe')document.documentElement.className+=' cb';"
    "}catch(e){}}());</script>\n"
    "  <style>\n"
)

# ── Segments statiques de la page index ─────────────────────────────────
_INDEX_CSS_EXTRA = """    /* ── Reset corps de page index ─────────────────────── */
    html { height: 100%; }
    body { margin: 0 !important; padding: 0; max-width: none !important; height: 100%; display: flex; flex-direction: column; overflow: hidden; }
    /* Mode embarqué dans iframe : pleine largeur */
    html.embedded body { max-width: none; }
    /* ── Clavier widget ────────────────────────────────── */
    .keyboard { display: inline-flex; align-items: center; }
    #kb-toggle {
      display: inline-flex; align-items: center; gap: .5em;
      padding: 3px 8px; border: 1px solid transparent; border-radius: 3px;
      background: transparent; cursor: pointer; font-size: .84em;
      font-family: inherit; color: #333; transition: background .1s, border-color .1s;
    }
    #kb-toggle:hover { background: #e8ebf8; border-color: #c0c8ef; }
    #kb-toggle.has-active { background: #dce0f8; border-color: #8898cc; color: #1a1a8c; font-weight: 600; }
    #kb-toggle .kb-tog-ar { font-family: 'Amiri', serif; font-size: 1.25em; line-height: 1; }
    #kb-popup {
      display: none; position: absolute; top: 100%; left: 0;
      z-index: 9999;
      background: #fff; border: 1px solid #c0c8ef; border-radius: 8px;
      padding: .5em; box-shadow: 0 4px 18px rgba(0,0,0,.18);
      width: min(480px, 90vw);
      flex-wrap: wrap; gap: 5px; justify-content: center;
    }
    #kb-popup.open { display: flex; }
    .kb-btn {
      display: flex; flex-direction: column; align-items: center;
      padding: 4px 7px; min-width: 42px;
      border: 1px solid #c0c8ef; border-radius: 5px;
      background: #f0f4ff; cursor: pointer;
      font-size: .85em; line-height: 1.2; transition: background .15s;
    }
    .kb-btn:hover  { background: #d0daff; }
    .kb-btn.active  { background: #c06080; color: #fff; border-color: #c06080; }
    .kb-btn.active2 { background: #1a7a1a; color: #fff; border-color: #1a7a1a; }
    .kb-btn .ar    { font-size: 1.3em; line-height: 1; }
    .kb-btn .kb-tr { font-size: .75em; color: #888; }
    .kb-btn.active  .kb-tr { color: #fdd; }
    .kb-btn.active2 .kb-tr { color: #dfd; }
    /* ── Ribbon Office-style ─────────────────────────────────── */
    #ribbon { flex-shrink: 0; z-index: 30; background: #fff; box-shadow: 0 2px 6px rgba(0,0,0,.14); }
    /* ▸ Barre de titre */
    #rib-titlebar {
      background: #1a1a8c; display: flex; align-items: center;
      padding: 3px 10px; min-height: 26px;
    }
    #main-title {
      flex: 1; font-size: .8em; font-weight: bold; font-family: sans-serif;
      color: rgba(255,255,255,.92);
      text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    #main-title .ar { color: #fff; font-size: 1.4em; vertical-align: middle; }
    #rib-info {
      font-size: .72em; color: rgba(255,255,255,.48);
      white-space: nowrap; padding-left: .8em;
    }
    /* ▸ Barre d'onglets — masquée en mode embarqué (redondant avec le ruban parent) */
    #rib-tabbar {
      display: none;
    }
    .rib-tab {
      padding: 6px 16px 5px; color: #555; background: transparent; border: none;
      border-bottom: 3px solid transparent; margin-bottom: -1px;
      cursor: pointer; font-size: .88em; font-family: inherit;
      border-radius: 3px 3px 0 0;
      transition: color .12s, border-color .12s, background .12s; white-space: nowrap;
    }
    .rib-tab:hover  { color: #1a1a8c; background: #eef0fc; }
    .rib-tab.active { color: #1a1a8c; font-weight: 600; border-bottom-color: #1a1a8c; }
    /* ▸ Barre d'outils */
    #ribbon-tools {
      display: flex; align-items: stretch; flex-wrap: wrap;
      background: #fafafa; padding: 2px 4px 0;
      border-bottom: 1px solid #d4d6e8; position: relative; overflow: visible;
    }
    #pane-rad   { display: contents; }
    #pane-big   { display: contents; }
    #pane-help  { display: contents; }
    #pane-about { display: contents; }
    /* ▸ Groupes style Office */
    .rib-group {
      display: flex; flex-direction: column; align-items: stretch;
      padding: 2px 8px 0; min-height: 52px; border-right: 1px solid #e4e6f0;
    }
    .rib-group:last-child { border-right: none; }
    .rib-group-btns {
      display: flex; align-items: center; gap: 3px;
      flex: 1; flex-wrap: wrap; align-content: center; padding-bottom: 2px;
    }
    .rib-group-label {
      font-size: .62em; color: #9a9ca8; text-align: center;
      padding: 1px 0 3px; margin-top: auto;
      border-top: 1px solid #e8eaf4; white-space: nowrap;
      letter-spacing: .03em; text-transform: uppercase;
    }
    /* ▸ Contenu interne : neutraliser les styles standalone */
    .rib-group-btns .summary     { display: flex; flex-wrap: wrap; gap: .3em; align-items: center;
      margin: 0; padding: 0; border: none; box-shadow: none; background: transparent; }
    .rib-group-btns .rad-len-bar { display: flex; flex-wrap: wrap; gap: .3em; align-items: center; }
    .rib-group-btns .sel-action-bar { display: flex; flex-wrap: wrap; gap: .3em; align-items: center; }
    .rib-group-btns .summary-item {
      font-size: .82em; padding: 3px 8px;
      flex-direction: column; align-items: center; gap: 2px; text-align: center;
    }
    .rib-group-btns .summary-item .badge { font-size: .78em; }
    .rib-group-btns .summary-item.active { background: #dce0f8; color: #1a1a8c; }
    .rib-group-btns .summary-item.active .badge { background: #8898cc; color: #fff; }
    .rib-group-btns .show-all-btn {
      font-size: .82em; padding: 3px 8px;
      background: transparent; border: 1px solid transparent; border-radius: 3px;
      flex-direction: column; align-items: center; gap: 2px; text-align: center; }
    .rib-group-btns .show-all-btn .badge { font-size: .78em; }
    .rib-group-btns .show-all-btn:hover { background: #e8ebf8; border-color: #c0c8ef; }
    .rib-group-btns .show-all-btn.active { background: #dce0f8; color: #1a1a8c; border-color: #c0c8ef; }
    .rib-group-btns .show-all-btn.active .badge { background: #8898cc; color: #fff; }
    /* ── Pane Radicale ───────────────────────────────────────── */
    #btn-clear {
      padding: 3px 8px; background: transparent; color: #555;
      border: 1px solid transparent; border-radius: 3px; cursor: pointer;
      font-size: .84em; font-family: inherit; transition: background .1s, border-color .1s;
    }
    #btn-clear:hover { background: #fde8ec; border-color: #f0b0bc; color: #b03040; }
    #status { font-size: .82em; color: #888; }
    #results-area { margin-top: 1em; padding: 0 1em; }
    #results-area, #big-results-area {
      overflow-y: scroll;
      flex: 1;
      min-height: 0;
    }
    #results-area > :last-child, #big-results-area > :last-child {
      margin-bottom: 1em;
    }
    /* Scrollbar toujours présente et draggable (non-overlay WebKit) */
    #results-area::-webkit-scrollbar,
    #big-results-area::-webkit-scrollbar { width: 7px; }
    #results-area::-webkit-scrollbar-track,
    #big-results-area::-webkit-scrollbar-track { background: transparent; }
    #results-area::-webkit-scrollbar-thumb,
    #big-results-area::-webkit-scrollbar-thumb {
      background: rgba(0,0,0,.22); border-radius: 4px;
    }
    #results-area::-webkit-scrollbar-thumb:hover,
    #big-results-area::-webkit-scrollbar-thumb:hover { background: rgba(0,0,0,.42); }
    .pos-section { padding-top: 0; margin-bottom: .5em; }
    .empty-state {
      text-align: center; padding: 3em 1em; color: #aaa; font-size: 1.1em;
    }
    /* ── Pane Digramme ─────────────────────────────────────────── */
    #big-slots {
      display: flex; align-items: center; gap: .5em; flex-wrap: wrap;
    }
    .big-slot-btn {
      font-family: 'Amiri', serif; font-size: 1.8em; min-width: 1.8em;
      text-align: center; border: 2px solid #c0c8ef; border-radius: 6px;
      background: #f0f4ff; cursor: pointer; padding: 1px 8px; direction: rtl; line-height: 1.3;
      transition: border-color .15s, background .15s;
    }
    .big-slot-btn.slot1.filled { border-color: #c06080; background: #fff0f4; color: #c06080; }
    .big-slot-btn.slot2.filled { border-color: #1a7a1a; background: #f0fff4; color: #1a7a1a; }
    .big-slot-btn.empty  { color: #bbb; }
    .big-slot-btn.active-slot       { box-shadow: 0 0 0 3px #c0608088; }
    .big-slot-btn.slot2.active-slot { box-shadow: 0 0 0 3px #1a7a1a88; }
    .big-plus { font-size: 1.3em; color: #888; font-weight: bold; }
    #big-swap {
      padding: 3px 8px; background: transparent; border: 1px solid transparent;
      border-radius: 3px; cursor: pointer; font-size: .84em; font-family: inherit;
      color: #333; transition: background .1s, border-color .1s;
    }
    #big-swap:hover { background: #e8ebf8; border-color: #c0c8ef; }
    #big-clear {
      padding: 3px 8px; background: transparent; color: #555;
      border: 1px solid transparent; border-radius: 3px; cursor: pointer;
      font-size: .84em; font-family: inherit; transition: background .1s, border-color .1s;
    }
    #big-clear:hover { background: #fde8ec; border-color: #f0b0bc; color: #b03040; }
    #big-modes { display: flex; flex-wrap: wrap; gap: .3em; align-items: center; }
    .mode-btn {
      padding: 3px 8px; border: 1px solid transparent; border-radius: 3px;
      background: transparent; cursor: pointer; font-size: .82em; font-family: inherit;
      color: #333; transition: background .1s, border-color .1s;
      display: inline-flex; flex-direction: column; align-items: center; gap: 1px;
    }
    .mode-btn:hover  { background: #e8ebf8; border-color: #c0c8ef; }
    .mode-btn.active { background: #dce0f8; color: #1a1a8c; border-color: #8898cc; font-weight: 600; }
    .mode-btn.viewing { outline: 2px solid #8898cc; outline-offset: 1px; }
    .mode-count {
      background: #8898cc; color: #fff; border-radius: 8px;
      padding: 0 4px; font-size: .78em; font-weight: normal; line-height: 1.4;
      display: inline-block; min-width: 1.6em; text-align: center;
    }
    .mode-btn.active .mode-count { background: #1a1a8c; }
    #big-status { font-size: .88em; color: #888; }
    .rad .target2 { color: #1a7a1a; font-weight: bold; font-size: 1.15em; }
    .mode-label {
      display: inline-block; font-size: .78em; background: #e8eeff;
      border: 1px solid #c0c8ef; border-radius: 3px; padding: 0 5px;
      color: #1a1a8c; vertical-align: middle; margin-right: 4px;
    }
    /* ── Sélection ─────────────────────────────────────────── */
    .sel-col { width: 2em; text-align: center; padding: 3px !important; }
    .sel-all-btn {
      background: none; border: 1px solid #c0c8ef; border-radius: 3px;
      cursor: pointer; font-size: .95em; padding: 1px 4px; color: #555; line-height: 1;
    }
    .sel-all-btn:hover { background: #d0daff; }
    .entry-chk { cursor: pointer; width: 1em; height: 1em; }
    .btn-show-sel {
      padding: 3px 8px; background: transparent; color: #1a1a8c;
      border: 1px solid transparent; border-radius: 3px; cursor: pointer;
      font-size: .82em; font-family: inherit; transition: background .1s, border-color .1s;
    }
    .btn-show-sel:hover:not(:disabled) { background: #dce0f8; border-color: #8898cc; }
    .btn-show-sel:disabled { color: #bbb; cursor: default; }
    .btn-show-sel:disabled:hover { background: transparent; border-color: transparent; }
    .btn-show-sel[data-mode="sel"] { background: #e8ebf8; border-color: #c0c8ef; }
    .btn-export-doc {
      padding: 3px 8px; background: transparent; color: #1a5a1a;
      border: 1px solid transparent; border-radius: 3px; cursor: pointer;
      font-size: .82em; font-family: inherit; transition: background .1s, border-color .1s;
    }
    .btn-export-doc:hover:not(:disabled) { background: #d8f0d8; border-color: #80b080; }
    .btn-export-doc:disabled { color: #bbb; cursor: default; }
    .btn-export-doc:disabled:hover { background: transparent; border-color: transparent; }
    .btn-export-lst {
      padding: 3px 8px; background: transparent; color: #1a4a6a;
      border: 1px solid transparent; border-radius: 3px; cursor: pointer;
      font-size: .82em; font-family: inherit; transition: background .1s, border-color .1s;
    }
    .btn-export-lst:hover:not(:disabled) { background: #d0e8f0; border-color: #80a8c0; }
    .btn-export-lst:disabled { color: #bbb; cursor: default; }
    .btn-export-lst:disabled:hover { background: transparent; border-color: transparent; }
    .rad-len-bar {
      display: flex; flex-wrap: wrap; gap: .3em; align-items: center;
    }
    .rad-len-bar > span { font-size: .75em; color: #888; align-self: center; margin-right: .2em; }
    .sel-action-bar {
      display: flex; flex-wrap: wrap; gap: .3em; align-items: center;
    }
    .rlen-btn {
      padding: 3px 8px; border: 1px solid transparent; border-radius: 3px;
      background: transparent; color: #333; cursor: pointer; font-size: .82em;
      white-space: nowrap; display: inline-flex; flex-direction: column; align-items: center; gap: 1px;
      flex-shrink: 0; -webkit-appearance: none; appearance: none;
      transition: background .1s, border-color .1s;
    }
    .rlen-btn:hover { background: #e8ebf8; border-color: #c0c8ef; }
    .rlen-btn.active {
      background: #dce0f8; color: #1a1a8c; border-color: #8898cc; font-weight: 600;
    }
    .rlen-count {
      background: #8898cc; color: #fff; border-radius: 8px;
      padding: 0px 4px; font-size: .8em; font-weight: normal; line-height: 1.4;
      display: inline-block;
    }
    .rlen-btn.active .rlen-count { background: #1a1a8c; }
    /* ── Boutons thème ──────────────────────────────────────── */
    .rib-tool-btn {
      padding: 3px 8px; border: 1px solid transparent; border-radius: 3px;
      background: transparent; cursor: pointer; font-size: .82em; font-family: inherit;
      color: #333; transition: background .1s, border-color .1s;
    }
    .rib-tool-btn:hover  { background: #e8ebf8; border-color: #c0c8ef; }
    .rib-tool-btn.active { background: #dce0f8; color: #1a1a8c; border-color: #8898cc; font-weight: 600; }
    /* ── Onglets Help & About – éditeur de texte riche ────── */
    .editor-pane {
      padding: 10px 16px; height: calc(100vh - 122px);
      display: flex; flex-direction: column; gap: 8px; box-sizing: border-box;
    }
    .editor-toolbar {
      display: flex; align-items: center; flex-wrap: wrap; gap: 4px;
      background: #f4f6fc; border: 1px solid #d4d6e8; border-radius: 5px;
      padding: 4px 6px; flex-shrink: 0;
    }
    .editor-toolbar button {
      padding: 3px 7px; background: transparent; border: 1px solid transparent;
      border-radius: 3px; cursor: pointer; font-size: .9em; font-family: inherit;
      color: #333; transition: background .1s, border-color .1s; min-width: 26px;
    }
    .editor-toolbar button:hover  { background: #e8ebf8; border-color: #c0c8ef; }
    .editor-toolbar button.active { background: #dce0f8; color: #1a1a8c; border-color: #8898cc; font-weight: 600; }
    .editor-toolbar select {
      padding: 2px 4px; border: 1px solid #c0c8ef; border-radius: 3px;
      font-size: .85em; font-family: inherit; background: #fff; color: #333; cursor: pointer;
    }
    .editor-toolbar .editor-sep { width: 1px; height: 20px; background: #d4d6e8; margin: 0 3px; flex-shrink: 0; }
    .editor-content {
      flex: 1; border: 1px solid #d4d6e8; border-radius: 5px;
      padding: 12px 16px; overflow-y: auto; outline: none;
      font-size: 14px; line-height: 1.6; background: #fff; min-height: 200px;
    }
    .editor-content:focus { border-color: #8898cc; box-shadow: 0 0 0 2px rgba(136,152,204,.18); }
    body.dark-mode .editor-toolbar { background: #252535; border-color: #444; }
    body.dark-mode .editor-toolbar button { color: #ccc; }
    body.dark-mode .editor-toolbar button:hover  { background: #2a2a4a; border-color: #444; }
    body.dark-mode .editor-toolbar button.active { background: #2a2a5a; color: #8abaff; border-color: #5a5a9a; }
    body.dark-mode .editor-toolbar select { background: #252535; color: #ccc; border-color: #444; }
    body.dark-mode .editor-toolbar .editor-sep { background: #444; }
    body.dark-mode .editor-content { background: #1e1e2e; color: #e8e8e8; border-color: #444; }
    /* ── Dark Mode ─────────────────────────────────────────── */
    body.dark-mode { background: #1a1a1a; color: #e8e8e8; }
    body.dark-mode #ribbon { background: #222; box-shadow: 0 2px 6px rgba(0,0,0,.4); }
    body.dark-mode #rib-tabbar { background: #2a2a3a; border-bottom-color: #444; }
    body.dark-mode .rib-tab { color: #aaa; }
    body.dark-mode .rib-tab:hover { color: #8abaff; background: #2a2a4a; }
    body.dark-mode .rib-tab.active { color: #8abaff; border-bottom-color: #8abaff; background: #2a2a3a; }
    body.dark-mode #ribbon-tools { background: #252535; border-bottom-color: #444; }
    body.dark-mode .rib-group { border-right-color: #444; }
    body.dark-mode .rib-group-label { color: #777; border-top-color: #444; }
    body.dark-mode #kb-toggle { color: #ccc; }
    body.dark-mode #kb-toggle:hover { background: #2a2a4a; border-color: #5a5a8a; }
    body.dark-mode #kb-toggle.has-active { background: #2a2a5a; border-color: #5a5a9a; color: #8abaff; }
    body.dark-mode #kb-popup { background: #252535; border-color: #444; }
    body.dark-mode .kb-btn { background: #2a2a4a; border-color: #444; color: #ccc; }
    body.dark-mode .kb-btn:hover { background: #3a3a6a; }
    body.dark-mode .kb-btn .kb-tr { color: #888; }
    body.dark-mode #btn-clear { color: #aaa; }
    body.dark-mode #btn-clear:hover { background: #4a2a2a; border-color: #8a4040; color: #f0a0a0; }
    body.dark-mode .rib-tool-btn { color: #ccc; }
    body.dark-mode .rib-tool-btn:hover { background: #2a2a4a; border-color: #444; }
    body.dark-mode .rib-tool-btn.active { background: #2a2a5a; color: #8abaff; border-color: #5a5a9a; }
    body.dark-mode table { background: #1e1e2e; box-shadow: 0 1px 3px rgba(0,0,0,.3); }
    body.dark-mode thead tr { background: #2b2b5b; }
    body.dark-mode tbody tr:nth-child(even) { background: #202030; }
    body.dark-mode tbody tr:hover { background: #2a2a4a; }
    body.dark-mode td { border-bottom-color: #3a3a5a; }
    body.dark-mode h2 { background: #252535; color: #a080c0; border-left-color: #a080c0; }
    body.dark-mode .ar { color: #8abaff; }
    body.dark-mode .translit { color: #aaa; }
    body.dark-mode .desc { color: #ddd; }
    body.dark-mode .path { color: #aaa; }
    body.dark-mode .path a { color: #8abaff; }
    body.dark-mode .id-badge { background: #2a2a4a; border-color: #444; color: #8abaff; }
    body.dark-mode .seq a { color: #5abd7a; }
    body.dark-mode .rad { color: #aaa; }
    body.dark-mode .summary { border-color: #444; }
    body.dark-mode .summary-item { color: #ccc; }
    body.dark-mode .summary-item:hover { background: #2a2a4a; }
    body.dark-mode .summary-item.active { background: #4a2880; color: #fff; }
    body.dark-mode .summary-item.active .badge { background: #fff; color: #4a2880; }
    body.dark-mode .badge { background: #4a2880; }
    body.dark-mode .show-all-btn { background: #2a2a4a; border-color: #444; color: #8abaff; }
    body.dark-mode .show-all-btn:hover { background: #3a3a6a; }
    body.dark-mode .no-result { color: #666; }
    body.dark-mode .empty-state { color: #666; }
    body.dark-mode .mode-btn { color: #ccc; }
    body.dark-mode .mode-btn:hover { background: #2a2a4a; border-color: #444; }
    body.dark-mode .mode-btn.active { background: #2a2a5a; color: #8abaff; border-color: #5a5a9a; }
    body.dark-mode .mode-count { background: #3a3a78; }
    body.dark-mode .mode-btn.active .mode-count { background: #7aadff; color: #0e0e28; }
    body.dark-mode .big-slot-btn { background: #2a2a4a; border-color: #444; color: #ccc; }
    body.dark-mode .big-slot-btn.slot1.filled { border-color: #c06080; background: #3a1a2a; color: #e080a0; }
    body.dark-mode .big-slot-btn.slot2.filled { border-color: #5abd7a; background: #1a3a2a; color: #5abd7a; }
    body.dark-mode #big-swap { color: #aaa; }
    body.dark-mode #big-swap:hover { background: #2a2a4a; border-color: #444; }
    body.dark-mode #big-clear { color: #aaa; }
    body.dark-mode #big-clear:hover { background: #4a2a2a; border-color: #8a4040; color: #f0a0a0; }
    body.dark-mode .mode-label { background: #2a2a4a; border-color: #444; color: #8abaff; }
    body.dark-mode .rlen-btn { color: #ccc; }
    body.dark-mode .rlen-btn:hover { background: #2a2a4a; border-color: #444; }
    body.dark-mode .rlen-btn.active { background: #2a2a5a; color: #8abaff; border-color: #5a5a9a; }
    body.dark-mode .rlen-count { background: #3a3a78; }
    body.dark-mode .rlen-btn.active .rlen-count { background: #7aadff; color: #0e0e28; }
    body.dark-mode .btn-show-sel { color: #8abaff; }
    body.dark-mode .btn-show-sel:hover:not(:disabled) { background: #2a2a5a; border-color: #5a5a9a; }
    body.dark-mode .btn-export-doc { color: #5abd7a; }
    body.dark-mode .btn-export-doc:hover:not(:disabled) { background: #1a3a1a; border-color: #5a8a5a; }
    body.dark-mode .btn-export-lst { color: #5a9ad9; }
    body.dark-mode .btn-export-lst:hover:not(:disabled) { background: #1a2a3a; border-color: #4a6a8a; }
    body.dark-mode .sel-all-btn { background: #2a2a4a; border-color: #444; color: #ccc; }
    body.dark-mode .sel-all-btn:hover { background: #3a3a6a; }
    body.dark-mode #rib-info { color: rgba(255,255,255,.6); }
    body.dark-mode #status, body.dark-mode #big-status { color: #888; }
    /* ── Okabe-Ito Mode ─────────────────────────────────────── */
    body.cb table thead tr { background: #004B82; }
    body.cb tbody tr:nth-child(even) { background: #f0f4fa; }
    body.cb tbody tr:hover { background: #e0eaf8; }
    body.cb h1 { color: #0072B2; border-bottom-color: #0072B2; }
    body.cb h2 { color: #CC79A7; border-left-color: #CC79A7; background: #f8f0f8; }
    body.cb .ar { color: #0072B2; }
    body.cb .rad .target  { color: #D55E00; }
    body.cb .rad .target2 { color: #009E73; }
    body.cb .badge { background: #CC79A7; }
    body.cb .summary-item.active { background: #CC79A7; color: #fff; }
    body.cb .summary-item.active .badge { background: #fff; color: #CC79A7; }
    body.cb .id-badge { background: #e8f0fc; border-color: #8abaff; color: #0072B2; }
    body.cb .path a { color: #0072B2; }
    body.cb .seq a { color: #009E73; }
    body.cb .show-all-btn { background: #e8f0fc; border-color: #8abaff; color: #0072B2; }
    body.cb .show-all-btn:hover { background: #d0e4fc; }
    body.cb #rib-titlebar { background: #0072B2; }
    body.cb .rib-tab.active { color: #0072B2; border-bottom-color: #0072B2; }
    body.cb .rib-tab:hover { color: #0072B2; background: #e8f0fc; }
    body.cb .mode-btn.active { background: #e8f0fc; color: #0072B2; border-color: #8abaff; }
    body.cb .rlen-btn.active { background: #e8f0fc; color: #0072B2; border-color: #8abaff; }
    body.cb .kb-btn.active  { background: #D55E00; border-color: #D55E00; color: #fff; }
    body.cb .kb-btn.active2 { background: #009E73; border-color: #009E73; color: #fff; }
    body.cb .kb-btn.active  .kb-tr { color: #fdd; }
    body.cb .kb-btn.active2 .kb-tr { color: #dfd; }
    body.cb .big-slot-btn.slot1.filled { border-color: #D55E00; background: #fff0e8; color: #D55E00; }
    body.cb .big-slot-btn.slot2.filled { border-color: #009E73; background: #e8fff8; color: #009E73; }
    body.cb .big-slot-btn.slot1.active-slot { box-shadow: 0 0 0 3px #D55E0088; }
    body.cb .big-slot-btn.slot2.active-slot { box-shadow: 0 0 0 3px #009E7388; }
    body.cb .rib-tool-btn.active { background: #e8f0fc; color: #0072B2; border-color: #8abaff; }
    /* ── Classe utilitaire : compteur de section dans h2 ───────────────────────── */
    .pos-count { font-weight:normal; font-size:.85em; color:#999; }
    body.dark-mode .pos-count { color:#aaa; }
    body.dark-mode .rad .target  { color: #ff6060; font-weight: bold; }
    body.dark-mode .rad .target2 { color: #6bddaa; font-weight: bold; }
    body.dark-mode .pos-count-small { color:#999; }
    html.dark-mode { background: #1a1a1a; }
    html.cb table thead tr { background: #004B82; }
    /* ── Emprunts ─────────────────────────────────── */
    tbody tr.foreign-row td { background: #fff3e0 !important; color: #7a3800 !important; }
    tbody tr.foreign-row td .ar  { color: #b85c00 !important; }
    tbody tr.foreign-row td .rad { color: #b85c00 !important; }
    tbody tr.foreign-row td a    { color: #b85c00 !important; }
    tbody tr.foreign-hidden { display: none !important; }
    .btn-toggle-foreign {
      padding: 3px 8px; border: 1px solid transparent; border-radius: 3px;
      background: transparent; cursor: pointer; font-size: .82em; font-family: inherit;
      color: #7a3800; transition: background .1s, border-color .1s;
    }
    .btn-toggle-foreign:hover { background: #fff0d8; border-color: #e8a860; }
    .btn-toggle-foreign.active { background: #fff0d8; border-color: #e8a860; font-weight: 600; }
    body.dark-mode tbody tr.foreign-row td { background: #2a1800 !important; color: #ffb060 !important; }
    body.dark-mode tbody tr.foreign-row td .ar  { color: #ffb060 !important; }
    body.dark-mode tbody tr.foreign-row td .rad { color: #ffb060 !important; }
    body.dark-mode tbody tr.foreign-row td a    { color: #ffb060 !important; }
    body.dark-mode .btn-toggle-foreign { color: #ffb060; }
    body.dark-mode .btn-toggle-foreign:hover { background: #2a1800; border-color: #805030; }
    body.dark-mode .btn-toggle-foreign.active { background: #2a1800; border-color: #805030; }
    body.cb tbody tr.foreign-row td { background: #fff0d8 !important; color: #E69F00 !important; }
    body.cb tbody tr.foreign-row td .ar  { color: #E69F00 !important; }
    body.cb tbody tr.foreign-row td .rad { color: #E69F00 !important; }
    body.cb tbody tr.foreign-row td a    { color: #E69F00 !important; }
    body.cb .btn-toggle-foreign { color: #E69F00; }
    body.cb .btn-toggle-foreign:hover { background: #fff0d8; border-color: #E69F00; }
    body.cb .btn-toggle-foreign.active { background: #fff0d8; border-color: #E69F00; }
  </style>
</head>
<body>
<div id="ribbon">
  <div id="rib-titlebar">
    <span id="main-title">Filtrage par radicale \u2014 DiSBIAC</span>
"""

_INDEX_HTML_MID1 = """  </div>
  <div id="rib-tabbar">
    <button id="tab-rad"   class="rib-tab active" onclick="switchTab('rad')">&#x1F524; Radicale</button>
    <button id="tab-big"   class="rib-tab"        onclick="switchTab('big')">&#x1F522; Digramme</button>
    <button id="tab-help"  class="rib-tab"        onclick="switchTab('help')">&#x2753; Aide</button>
    <button id="tab-about" class="rib-tab"        onclick="switchTab('about')">&#x2139;&#xFE0F; &Agrave; propos</button>
  </div>
  <div id="ribbon-tools">
    <div class="rib-group" id="grp-lettres">
      <div class="rib-group-btns">
        <div class="keyboard" id="shared-keyboard">
          <button id="kb-toggle" type="button">&#x1F524; Clavier &#x25BE;</button>"""


_INDEX_HTML_MID2 = """        </div>
        <button id="btn-clear">\u2715 R\u00e9initialiser</button>
        <span id="status"></span>
      </div>
      <div class="rib-group-label">Lettres</div>
    </div>
    <div id="pane-rad">
      <div class="rib-group" id="grp-rad-pos" style="display:none">
        <div class="rib-group-btns"><div class="summary" id="summary-bar"></div></div>
        <div class="rib-group-label">Position</div>
      </div>
      <div class="rib-group" id="grp-rad-racine" style="display:none">
        <div class="rib-group-btns"><div class="rad-len-bar" id="rad-len-bar"></div></div>
        <div class="rib-group-label">Racine</div>
      </div>
      <div class="rib-group" id="grp-rad-sel" style="display:none">
        <div class="rib-group-btns"><div class="sel-action-bar" id="sel-action-bar"></div></div>
        <div class="rib-group-label">S\u00e9lection &amp; Export</div>
      </div>
      <div class="rib-group" id="grp-rad-foreign" style="display:none">
        <div class="rib-group-btns">
          <button class="btn-toggle-foreign" id="btn-toggle-foreign-rad" onclick="toggleForeign('rad')">
            \U0001f30d Afficher les emprunts
          </button>
          <span class="rib-group-count" id="foreign-count-rad" style="font-size:.75em;color:#888"></span>
        </div>
        <div class="rib-group-label">Emprunts</div>
      </div>
    </div>
    <div id="pane-big" style="display:none">
      <div class="rib-group">
        <div class="rib-group-btns">
          <div id="big-slots">
            <button id="big-l2" class="big-slot-btn slot2 empty"             title="2\u1d49 lettre \u2014 cliquez le clavier">\u25a1</button>
            <span class="big-plus">+</span>
            <button id="big-l1" class="big-slot-btn slot1 empty active-slot" title="1\u02b3\u1d49 lettre \u2014 cliquez le clavier">\u25a1</button>
            <button id="big-swap">\u21c4 Inverser</button>
            <button id="big-clear">\u2715 R\u00e9initialiser</button>
            <span id="big-status"></span>
          </div>
        </div>
        <div class="rib-group-label">Digramme</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns" id="big-modes">
          <button class="mode-btn active" data-mode="1">Cons\u00e9cutif direct</button>
          <button class="mode-btn"        data-mode="2">Paire directe</button>
          <button class="mode-btn"        data-mode="3">Cons\u00e9cutif inverse</button>
          <button class="mode-btn"        data-mode="4">Paire inverse</button>
        </div>
        <div class="rib-group-label">Mode</div>
      </div>
      <div class="rib-group" id="grp-big-racine" style="display:none">
        <div class="rib-group-btns"><div class="rad-len-bar" id="big-rad-len-bar"></div></div>
        <div class="rib-group-label">Racine</div>
      </div>
      <div class="rib-group" id="grp-big-sel" style="display:none">
        <div class="rib-group-btns"><div class="sel-action-bar" id="big-sel-action-bar"></div></div>
        <div class="rib-group-label">S\u00e9lection &amp; Export</div>
      </div>
      <div class="rib-group" id="grp-big-foreign" style="display:none">
        <div class="rib-group-btns">
          <button class="btn-toggle-foreign" id="btn-toggle-foreign-big" onclick="toggleForeign('big')">
            \U0001f30d Afficher les emprunts
          </button>
          <span class="rib-group-count" id="foreign-count-big" style="font-size:.75em;color:#888"></span>
        </div>
        <div class="rib-group-label">Emprunts</div>
      </div>
    </div>
    <div id="pane-help" style="display:none">
      <div class="rib-group">
        <div class="rib-group-btns">
          <select id="sel-font-help" title="Police" onchange="edCmd('help','fontName',this.value);this.blur()">
            <option value="Arial">Arial</option>
            <option value="Times New Roman">Times New Roman</option>
            <option value="Courier New">Courier New</option>
            <option value="Georgia">Georgia</option>
            <option value="Verdana">Verdana</option>
          </select>
          <select id="sel-size-help" title="Taille" onchange="edSetFontSize('help',this.value);this.blur()">
            <option value="8">8 pt</option>
            <option value="9">9 pt</option>
            <option value="10">10 pt</option>
            <option value="11">11 pt</option>
            <option value="12" selected>12 pt</option>
            <option value="14">14 pt</option>
            <option value="16">16 pt</option>
            <option value="18">18 pt</option>
            <option value="20">20 pt</option>
            <option value="24">24 pt</option>
            <option value="28">28 pt</option>
            <option value="36">36 pt</option>
            <option value="48">48 pt</option>
            <option value="72">72 pt</option>
          </select>
        </div>
        <div class="rib-group-label">Police</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns">
          <button class="rib-tool-btn" data-cmd="bold"      onclick="edCmd('help','bold')"      title="Gras (Ctrl+B)"><b>G</b></button>
          <button class="rib-tool-btn" data-cmd="italic"    onclick="edCmd('help','italic')"    title="Italique (Ctrl+I)"><i>I</i></button>
          <button class="rib-tool-btn" data-cmd="underline" onclick="edCmd('help','underline')" title="Soulign\u00e9 (Ctrl+U)"><u>S</u></button>
          <button class="rib-tool-btn" id="fmt-paint-help" onclick="edFormatPainter('help',this)" title="Copier le format">&#x1F58C;&#xFE0F;</button>
        </div>
        <div class="rib-group-label">Mise en forme</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns">
          <button class="rib-tool-btn" onclick="edCmd('help','insertUnorderedList')" title="Liste \u00e0 puces">&#x2022; Puces</button>
          <button class="rib-tool-btn" onclick="edCmd('help','insertOrderedList')"   title="Liste num\u00e9rot\u00e9e">1. Num.</button>
          <button class="rib-tool-btn" onclick="edCmd('help','indent')"              title="Augmenter le retrait">&#x21E5; +</button>
          <button class="rib-tool-btn" onclick="edCmd('help','outdent')"             title="Diminuer le retrait">&#x21E4; &minus;</button>
        </div>
        <div class="rib-group-label">Paragraphe</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns">
          <button class="rib-tool-btn" onclick="edInsertImage('help')" title="Ins\u00e9rer une image">&#x1F4F7; Image</button>
        </div>
        <div class="rib-group-label">Ins\u00e9rer</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns">
          <button class="rib-tool-btn" onclick="edClear('help')" title="Effacer le contenu" style="color:#c06060">&#x1F5D1; Vider</button>
        </div>
        <div class="rib-group-label">Actions</div>
      </div>
    </div>
    <div id="pane-about" style="display:none">
      <div class="rib-group">
        <div class="rib-group-btns">
          <select id="sel-font-about" title="Police" onchange="edCmd('about','fontName',this.value);this.blur()">
            <option value="Arial">Arial</option>
            <option value="Times New Roman">Times New Roman</option>
            <option value="Courier New">Courier New</option>
            <option value="Georgia">Georgia</option>
            <option value="Verdana">Verdana</option>
          </select>
          <select id="sel-size-about" title="Taille" onchange="edSetFontSize('about',this.value);this.blur()">
            <option value="8">8 pt</option>
            <option value="9">9 pt</option>
            <option value="10">10 pt</option>
            <option value="11">11 pt</option>
            <option value="12" selected>12 pt</option>
            <option value="14">14 pt</option>
            <option value="16">16 pt</option>
            <option value="18">18 pt</option>
            <option value="20">20 pt</option>
            <option value="24">24 pt</option>
            <option value="28">28 pt</option>
            <option value="36">36 pt</option>
            <option value="48">48 pt</option>
            <option value="72">72 pt</option>
          </select>
        </div>
        <div class="rib-group-label">Police</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns">
          <button class="rib-tool-btn" data-cmd="bold"      onclick="edCmd('about','bold')"      title="Gras (Ctrl+B)"><b>G</b></button>
          <button class="rib-tool-btn" data-cmd="italic"    onclick="edCmd('about','italic')"    title="Italique (Ctrl+I)"><i>I</i></button>
          <button class="rib-tool-btn" data-cmd="underline" onclick="edCmd('about','underline')" title="Soulign\u00e9 (Ctrl+U)"><u>S</u></button>
          <button class="rib-tool-btn" id="fmt-paint-about" onclick="edFormatPainter('about',this)" title="Copier le format">&#x1F58C;&#xFE0F;</button>
        </div>
        <div class="rib-group-label">Mise en forme</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns">
          <button class="rib-tool-btn" onclick="edCmd('about','insertUnorderedList')" title="Liste \u00e0 puces">&#x2022; Puces</button>
          <button class="rib-tool-btn" onclick="edCmd('about','insertOrderedList')"   title="Liste num\u00e9rot\u00e9e">1. Num.</button>
          <button class="rib-tool-btn" onclick="edCmd('about','indent')"              title="Augmenter le retrait">&#x21E5; +</button>
          <button class="rib-tool-btn" onclick="edCmd('about','outdent')"             title="Diminuer le retrait">&#x21E4; &minus;</button>
        </div>
        <div class="rib-group-label">Paragraphe</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns">
          <button class="rib-tool-btn" onclick="edInsertImage('about')" title="Ins\u00e9rer une image">&#x1F4F7; Image</button>
        </div>
        <div class="rib-group-label">Ins\u00e9rer</div>
      </div>
      <div class="rib-group">
        <div class="rib-group-btns">
          <button class="rib-tool-btn" onclick="edClear('about')" title="Effacer le contenu" style="color:#c06060">&#x1F5D1; Vider</button>
        </div>
        <div class="rib-group-label">Actions</div>
      </div>
    </div>
    <div class="rib-group" id="grp-theme" style="margin-left:auto">
      <div class="rib-group-btns">
        <button id="btn-dark" class="rib-tool-btn" onclick="toggleDarkMode()">&#x1F319; Dark</button>
        <button id="btn-cb"   class="rib-tool-btn" onclick="toggleCB()">&#x1F441; Okabe-Ito</button>
      </div>
      <div class="rib-group-label">Th\u00e8me</div>
    </div>
  </div>
</div>
<div id="results-area">
  <div class="empty-state">\u2190 Cliquez une lettre ou tapez dans le champ</div>
</div>
<div id="big-results-area" style="display:none;margin-top:1em">
  <div class="empty-state">\u2190 S\u00e9lectionnez deux lettres et un mode</div>
</div>

<div id="help-area" class="editor-pane" style="display:none">
  <div class="editor-content" id="help-content" contenteditable="true"
       oninput="edSave('help')" onkeydown="edKeydown(event,'help')">{HELP_CONTENT}</div>
</div>

<div id="about-area" class="editor-pane" style="display:none">
  <div class="editor-content" id="about-content" contenteditable="true"
       oninput="edSave('about')" onkeydown="edKeydown(event,'about')"></div>
</div>

<script>
"""

# ── JS statique (corps du <script> de la page index) ────────────────────
_INDEX_JS_STATIC = r"""/* Translittération latine → arabe (utilisé pour extraire la radicale du √ dans hHtml) */
const TRANSLIT_TO_AR = {'ʾ':'ء','b':'ب','t':'ت','ṯ':'ث','ǧ':'ج','ḥ':'ح','ḫ':'خ','d':'د','ḏ':'ذ','r':'ر','z':'ز','s':'س','š':'ش','ṣ':'ص','ḍ':'ض','ṭ':'ط','ẓ':'ظ','ʿ':'ع','ġ':'غ','f':'ف','q':'ق','k':'ك','l':'ل','m':'م','n':'ن','h':'ه','w':'و','y':'ي','ā':'ا','ẗ':'ة'};
const AR_CHAR_RE = /[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]/;
const SQRT_RE = /\u221a([^\s<,;.]+)/;
/* Radicale autoritaire : contenu après √ dans hHtml (translittéré → arabe), sinon toRad() */
/* Fallback : arW_norm (déjà normalisé côté Python) plutôt que arW brut */
function _radFromEntry(arW, arW_norm, hHtml, isForeign) {
  var sm = SQRT_RE.exec(hHtml);
  if (sm) {
    var ar = sm[1].split('').map(function(c) {
      return TRANSLIT_TO_AR[c] || (AR_CHAR_RE.test(c) ? c : '');
    }).join('');
    if (ar) return normHamza(ar);
  }
  return toRad(arW_norm || arW, isForeign);
}
var darkMode = false, cbMode = false;
(function() {
  try {
    var t = localStorage.getItem('disbiac-theme');
    if (t === 'dark')  { darkMode = true;
      document.body.classList.add('dark-mode');
      document.documentElement.classList.add('dark-mode');
    }
    if (t === 'okabe') { cbMode = true;
      document.body.classList.add('cb');
      document.documentElement.classList.add('cb');
    }
  } catch(e) {}
})();
const AR_DIAC = /[\u064B-\u065F\u0610-\u061A\u06D6-\u06DC\u06DF-\u06E4\u06E7\u06E8\u06EA-\u06ED]/g;
const AR_SHADDA = '\u0651';
function stripDiac(s)  { return s.replace(AR_DIAC, ''); }
function normHamza(s)  { return s.split('').map(c => HAMZA_NORM[c] || c).join(''); }
function toRad(w, isForeign, isRoot) {
  var s = w;
  // Gémination : consonne + shadda → double consonne
  var res = [];
  for (var _j = 0; _j < s.length; _j++) {
    res.push(s[_j]);
    if (_j + 1 < s.length && s[_j + 1] === AR_SHADDA) {
      res.push(s[_j]);  // dupliquer
      _j++;              // sauter le shadda
    }
  }
  s = res.join('');
  // Supprimer les diacritiques
  s = stripDiac(s);
  // Ne garder que les caractères arabes + normaliser hamza
  s = s.replace(/[^\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]/g, '');
  s = normHamza(s);
  // Alif en 2e position pour les mots de 4 lettres (ex. \u0643\u0627\u062A\u0628 → \u0643\u062A\u0628)
  if (s.length === 4 && s[1] === '\u0627') {
    s = s[0] + s.slice(2);
  }
  return s;
}
/* Comparaison lettre par lettre selon l'ordre traditionnel arabe */
function radCmp(ra, rb) {
  var len = Math.max(ra.length, rb.length);
  for (var _k = 0; _k < len; _k++) {
    var ia = _k < ra.length ? AR_ALPHA.indexOf(ra[_k]) : -1;
    var ib = _k < rb.length ? AR_ALPHA.indexOf(rb[_k]) : -1;
    if (ia === -1) ia = 999;
    if (ib === -1) ib = 999;
    if (ia !== ib) return ia - ib;
  }
  return 0;
}

/* ── Rubrique ──────────────────────────────────────── */
var _ALL_RUBS = ['q','s','m','n','e','g','j','o','t','c','p','l','d','z','h','a','r','u','v','y'];
var _rubFilters = new Set(_ALL_RUBS);  // conservé pour compatibilité isVis
var _RUB_SPECIFIC = ['u','v','y','l','d','z','h','a','n','e','g','j','o','t','c','p'];
/* Stubs no-op : le groupe RUBRIQUE est supprimé, filtrage assuré par sect-filter */
function _applyRubFilter() {}
function _rubFilterReset()  {}
function _rubFilterEnable() {}
function getRubrique(eid) {
  var parts = eid.split('-');
  var inner = parts.slice(1,-1).map(function(p){ return p.replace(/\d+/g,''); });
  for (var _i=0;_i<_RUB_SPECIFIC.length;_i++){
    if (inner.indexOf(_RUB_SPECIFIC[_i])>=0) return _RUB_SPECIFIC[_i];
  }
  if (inner.indexOf('m')>=0) return 'm';
  if (inner.indexOf('r')>=0) return 'r';
  for (var _j=0;_j<inner.length;_j++){
    if (inner[_j]==='s'||inner[_j]==='ss'||inner[_j]==='sss') return 's';
  }
  return 'q';
}
function highlightRad(rad, pos) {
  return rad.split('').map((c,i) =>
    i+1===pos ? `<span class="target">${c}</span>` : c
  ).join(' ');
}
function highlightBigram(rad, p1, p2) {
  return rad.split('').map((c,i) =>
    i+1===p1 ? `<span class="target">${c}</span>` :
    i+1===p2 ? `<span class="target2">${c}</span>` : c
  ).join(' ');
}
/* Figer la largeur de toutes les colonnes avant tout filtre */
function _lockRadColWidth(areaId) {
  /* Largeurs non verrouillées : le tableau reste adaptatif au viewport */
}
function formatPath(parents) {
  return parents.map(([pid,lbl]) => {
    return lbl.length>80 ? lbl.slice(0,80)+'\u2026' : lbl;
  }).join(' \u203a ');
}
function applySticky() {
  var ph = document.getElementById('ribbon');
  var hH = ph ? ph.getBoundingClientRect().height : 0;
  document.documentElement.style.setProperty('--rib-h', hH + 'px');
  document.querySelectorAll('.pos-section').forEach(function(sec) {
    var h2 = sec.querySelector('h2');
    var tr = sec.querySelector('thead tr');
    if (h2) {
      h2.style.top = '0px';
      if (tr) tr.style.top = h2.offsetHeight + 'px';
    }
  });
}

function seqKey(sid) {
  var m = sid.match(/(\d+)/g);
  return m ? m.map(Number) : [];
}
function seqCmp(a, b, asc) {
  var ka = seqKey(a.dataset.seq || ''), kb = seqKey(b.dataset.seq || '');
  if (!ka.length && !kb.length) return 0;
  if (!ka.length) return 1;
  if (!kb.length) return -1;
  for (var i = 0; i < Math.max(ka.length, kb.length); i++) {
    var d = (ka[i] || 0) - (kb[i] || 0);
    if (d !== 0) return asc ? d : -d;
  }
  return 0;
}
function sortTableBySeq(th) {
  var tbody = th.closest('table').querySelector('tbody');
  if (!tbody) return;
  var rows = Array.from(tbody.querySelectorAll('tr'));
  var asc = th.dataset.dir !== 'asc';
  th.dataset.dir = asc ? 'asc' : 'desc';
  th.textContent = 'Chemin\u00a0/ ID ' + (asc ? '\u25b2' : '\u25bc');
  rows.sort(function(a, b) { return seqCmp(a, b, asc); });
  rows.forEach(function(r) { tbody.appendChild(r); });
}

function filterByPos(pos) {
  _currentPosFilter = pos || 0;
  var secs = document.querySelectorAll('.pos-section');
  var btns = document.querySelectorAll('.summary-item[data-pos]');
  var showAll = document.getElementById('show-all-btn');
  // Mettre à jour le libellé de position dans les h2
  document.querySelectorAll('.pos-lbl-h2').forEach(function(span) {
    if (!pos) {
      span.textContent = ' \u2014 Toutes positions';
    } else {
      var p = Number(span.dataset.pos);
      span.textContent = ' en ' + (ORDINALS[p] || p + '\u1d49') + ' position radicale';
    }
  });
  if (!pos) {
    secs.forEach(function(s) { s.style.display = ''; });
    btns.forEach(function(b) {
      b.classList.remove('active');
      var lbl = b.querySelector('.pos-lbl'); if (lbl) lbl.textContent = 'R' + b.dataset.pos;
    });
    if (showAll) showAll.classList.add('active');
  } else {
    secs.forEach(function(s) { s.style.display = s.id === 'pos-' + pos ? '' : 'none'; });
    btns.forEach(function(b) {
      var isActive = b.dataset.pos == pos;
      b.classList.toggle('active', isActive);
      var lbl = b.querySelector('.pos-lbl');
      if (lbl) lbl.textContent = isActive
        ? ('R' + pos + (_currentLetter ? ' = ' + _currentLetter : ''))
        : ('R' + b.dataset.pos);
    });
    if (showAll) showAll.classList.remove('active');
  }
  if (_racineUniqueRad) { _applyRacineUnique('results-area', true); return; }
  _refreshBadges('results-area');
  applySticky();
}

var _currentLetter = '';    // lettre arabe en cours de filtrage
var _currentPosFilter = 0;  // filtre position actif (0 = tous)
var _currentRadLen   = 0;   // filtre longueur de radicale (0 = toutes)

/* ── Emprunts ──────────────────────────────────────────────── */
var _foreignHidden = false;
function _applyForeignFilter(areaId) {
  var area = document.getElementById(areaId);
  if (!area) return;
  area.querySelectorAll('tbody tr[data-for]').forEach(function(r) {
    r.classList.toggle('foreign-hidden', _foreignHidden && r.dataset.for === '1');
  });
  area.querySelectorAll('.pos-section').forEach(function(s) {
    var hasVisible = Array.from(s.querySelectorAll('tbody tr'))
      .some(function(r) { return r.style.display !== 'none' && !r.classList.contains('rub-hidden') && !r.classList.contains('foreign-hidden'); });
    s.style.display = (hasVisible && (!_currentPosFilter || s.id === 'pos-' + _currentPosFilter)) ? '' : 'none';
  });
  var _ruActive2 = (areaId === 'results-area') ? _racineUniqueRad : _racineUniqueBig;
  if (_ruActive2) { _applyRacineUnique(areaId, true); return; }
  _refreshBadges(areaId);
  applySticky();
}
function _refreshBadges(areaId) {
  var area = document.getElementById(areaId);
  if (!area) return;
  // Principe : le badge d'un groupe X ignore le filtre du groupe X lui-même
  // mais respecte tous les autres filtres actifs (Rubrique compris).
  //
  // isVisForPos  : pour badges POSITION → ignore filtre POSITION (section parente)
  //                respecte RACINE (style.display) + EMPRUNTS + Rubrique
  var isVisForPos = function(r) {
    if (r.style.display === 'none') return false;
    if (r.classList.contains('rub-hidden')) return false;
    if (r.classList.contains('foreign-hidden')) return false;
    return true;
  };
  // isVisForRad  : pour badges RACINE → ignore filtre RACINE (style.display)
  //                respecte POSITION (section parente) + EMPRUNTS + Rubrique
  var isVisForRad = function(r) {
    if (r.classList.contains('rub-hidden')) return false;
    if (r.classList.contains('foreign-hidden')) return false;
    var sec = r.closest('.pos-section');
    if (sec && sec.style.display === 'none') return false;
    return true;
  };
  // isVisForForeign : pour compteur EMPRUNTS → ignore foreign-hidden
  //                   respecte POSITION + RACINE + Rubrique
  var isVisForForeign = function(r) {
    if (r.style.display === 'none') return false;
    if (r.classList.contains('rub-hidden')) return false;
    var sec = r.closest('.pos-section');
    if (sec && sec.style.display === 'none') return false;
    return true;
  };
  // isVis complet (tous filtres) → uniquement pour pos-count h2 (affichage réel)
  var isVis = function(r) {
    if (r.style.display === 'none') return false;
    if (r.classList.contains('rub-hidden')) return false;
    if (r.classList.contains('foreign-hidden')) return false;
    var sec = r.closest('.pos-section');
    if (sec && sec.style.display === 'none') return false;
    return true;
  };
  // 1. Badges RACINE : utilise isVisForRad (ignore son propre filtre style.display)
  var barId = areaId === 'big-results-area' ? 'big-rad-len-bar' : 'rad-len-bar';
  var bar = document.getElementById(barId);
  if (bar) {
    var radCounts = {};
    area.querySelectorAll('tbody tr[data-rad]').forEach(function(r) {
      if (isVisForRad(r)) { var l = r.dataset.rad; radCounts[l] = (radCounts[l]||0)+1; }
    });
    var radTotal = 0;
    bar.querySelectorAll('.rlen-btn[data-len]').forEach(function(btn) {
      if (btn.dataset.len === '0') return;
      var sp = btn.querySelector('.rlen-count');
      var n = radCounts[btn.dataset.len] || 0;
      if (sp) sp.textContent = n;
      radTotal += n;
    });
    var allBtn = bar.querySelector('.rlen-btn[data-len="0"] .rlen-count');
    if (allBtn) allBtn.textContent = radTotal;
  }
  // 2a. Badges POSITION + pos-count h2 + Tout afficher (onglet Radicale)
  if (areaId === 'results-area') {
    var sb = document.getElementById('summary-bar');
    if (sb) {
      var nPosTotal = 0;
      sb.querySelectorAll('.summary-item[data-pos]').forEach(function(btn) {
        var sec = document.getElementById('pos-' + btn.dataset.pos);
        if (!sec) return;
        // Badge POSITION : ignore filtre POSITION (isVisForPos)
        var nPos = Array.from(sec.querySelectorAll('tbody tr')).filter(isVisForPos).length;
        nPosTotal += nPos;
        var badge = btn.querySelector('.badge');
        if (badge) badge.textContent = nPos;
        // pos-count h2 : ce qui est réellement affiché (tous filtres)
        var nVis = Array.from(sec.querySelectorAll('tbody tr')).filter(isVis).length;
        var pc = sec.querySelector('.pos-count');
        if (pc) pc.textContent = '(' + nVis + ' entr\u00e9e' + (nVis > 1 ? 's' : '') + ')';
      });
      // Badge "Tout afficher" = total POSITION (même logique isVisForPos)
      var sa = document.getElementById('show-all-btn');
      if (sa) { var saBadge = sa.querySelector('.badge'); if (saBadge) saBadge.textContent = nPosTotal; }
    }
    // Compteur EMPRUNTS : ignore son propre filtre (isVisForForeign)
    var fCnt = document.getElementById('foreign-count-rad');
    if (fCnt) {
      var nFor = Array.from(area.querySelectorAll('tbody tr[data-for="1"]')).filter(isVisForForeign).length;
      fCnt.textContent = nFor > 0 ? nFor + ' emprunt' + (nFor > 1 ? 's' : '') : '';
    }
  }
  // 2b. Badges MODE (onglet Digramme) + pos-count h2 + compteur EMPRUNTS
  if (areaId === 'big-results-area') {
    document.querySelectorAll('.mode-btn[data-mode]').forEach(function(btn) {
      var m = Number(btn.dataset.mode);
      var mc = btn.querySelector('.mode-count');
      if (!mc) return;
      var sec = document.getElementById('big-mode-' + m);
      if (sec) {
        var n = Array.from(sec.querySelectorAll('tbody tr')).filter(isVis).length;
        mc.textContent = n;
        var pc = sec.querySelector('.pos-count');
        if (pc) pc.textContent = '(' + n + ' entr\u00e9e' + (n > 1 ? 's' : '') + ')';
      } else if (_bigModeCounts[m] !== undefined) {
        var c = _bigModeCounts[m];
        mc.textContent = _foreignHidden ? c.total - c.foreign : c.total;
      }
    });
    var fCntBig = document.getElementById('foreign-count-big');
    if (fCntBig) {
      var nForBig = Array.from(area.querySelectorAll('tbody tr[data-for="1"]')).filter(isVisForForeign).length;
      fCntBig.textContent = nForBig > 0 ? nForBig + ' emprunt' + (nForBig > 1 ? 's' : '') : '';
    }
  }
}
function toggleForeign(tab) {
  _foreignHidden = !_foreignHidden;
  ['rad','big'].forEach(function(t) {
    var btn = document.getElementById('btn-toggle-foreign-'+t);
    if (!btn) return;
    btn.classList.toggle('active', _foreignHidden);
    btn.textContent = _foreignHidden ? '🌍 Afficher les emprunts' : '🌍 Masquer les emprunts';
  });
  _applyForeignFilter('results-area');
  _applyForeignFilter('big-results-area');
}
function _updateForeignGroup(tab, nForeign) {
  var grpId = tab === 'big' ? 'grp-big-foreign' : 'grp-rad-foreign';
  var cntId = tab === 'big' ? 'foreign-count-big' : 'foreign-count-rad';
  var grp = document.getElementById(grpId);
  var cnt = document.getElementById(cntId);
  if (!grp) return;
  grp.style.display = nForeign > 0 ? 'flex' : 'none';
  if (cnt) cnt.textContent = nForeign > 0 ? nForeign + ' emprunt' + (nForeign > 1 ? 's' : '') : '';
  // Réinitialise l'état global et les DEUX boutons (state partagé)
  _foreignHidden = false;
  ['rad','big'].forEach(function(t) {
    var btn = document.getElementById('btn-toggle-foreign-'+t);
    if (!btn) return;
    btn.classList.remove('active');
    btn.textContent = '🌍 Masquer les emprunts';
  });
}

function doFilter(letter) {
  letter = (letter||'').trim();
  const m = letter.match(/[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]/);
  if (!m) { document.getElementById('status').textContent='\u26a0 Entrez une lettre arabe.'; return; }
  const ch = normHamza(m[0]);
  _currentLetter = ch;
  _currentPosFilter = 0;
  _currentRadLen = 0;
  document.getElementById('status').textContent='\u23f3 Filtrage\u2026';
  setTimeout(function() {
    const byPos = {};
    for (const [arW, arW_norm, hHtml, sid, slbl, eid, parents, isForeign] of ENTRIES) {
      const r = _radFromEntry(arW, arW_norm, hHtml, isForeign);
      const idx = r.indexOf(ch);
      if (idx<0) continue;
      const pos = idx+1;
      if (!byPos[pos]) byPos[pos]=[];
      byPos[pos].push({arW, r, hHtml, sid, slbl, eid, parents, isForeign});
    }
    const positions = Object.keys(byPos).map(Number).sort((a,b)=>a-b);
    const nTotal = positions.reduce((s,p) => s + byPos[p].length, 0);
    let sumHtml='', tabHtml='';
    for (const pos of positions) {
      byPos[pos].sort((a,b) => radCmp(a.r, b.r));
      const ents = byPos[pos], n=ents.length;
      const ord = ORDINALS[pos]||pos+'\u1d49';
      sumHtml += `<button class="summary-item" data-pos="${pos}" onclick="filterByPos(${pos})"><span class="pos-lbl">R${pos}</span><span class="badge">${n}</span></button>`;
      let rows='';
      for (const e of ents) {
        const forCls = e.isForeign ? ' foreign-row' : '';
        rows += `<tr data-seq="${e.sid}" data-rad="${e.r.length}" data-rub="${getRubrique(e.eid)}" data-for="${e.isForeign||0}" class="${forCls.trim()}">`
          +`<td class="sel-col"><input type="checkbox" class="entry-chk"/></td>`
          +`<td><span class="ar">${e.arW}</span></td>`
          +`<td><span class="rad">${highlightRad(e.r,pos)}</span></td>`
          +`<td class="desc">${e.hHtml||'\u2014'}</td>`
          +`<td class="path">${formatPath(e.parents)}<br/><a class="id-badge" href="${CORPUS}#${e.eid}" target="disbiac_window">Atteindre\u2026</a></td>`
          +`</tr>`;
      }
      tabHtml += `<div class="pos-section" id="pos-${pos}">`
        +`<h2><span class="ar">${ch}</span><span class="pos-lbl-h2" data-pos="${pos}"> en ${ord} position radicale</span><span class="rad-len-info"></span> `
        +`<span class="pos-count">(${n} entr\u00e9es)</span></h2>`
        +`<table><thead><tr>`
        +`<th class="sel-col"><button class="sel-all-btn" onclick="toggleSelAll(this)" title="Tout s\u00e9lectionner">\u2261</button></th><th>Mot arabe</th><th>Radicales</th><th>Description</th><th class="sortable" onclick="sortTableBySeq(this)">Chemin\u00a0/ ID \u21c5</th>`
        +`</tr></thead><tbody>${rows}</tbody></table></div>`;
    }
    sumHtml += `<button class="show-all-btn active" id="show-all-btn" onclick="filterByPos(0)">Tout afficher<span class="badge">${nTotal}</span></button>`;
    const sab = document.getElementById('sel-action-bar');
    sab.innerHTML = `<button class="btn-show-sel" id="btn-show-sel" onclick="showSel('results-area')" disabled>\u2611 Afficher la s\u00e9lection</button>`
      +`<button class="btn-export-doc" id="btn-export-doc" onclick="exportSelDoc('results-area')" disabled title="Export tableau Word">&#x229e; Tableau .doc</button>`
      +`<button class="btn-export-lst" id="btn-export-lst" onclick="exportSelLst('results-area')" disabled title="Export liste Word">\u2261 Liste .doc</button>`;
    sab.style.display = 'flex';
    const tr2 = LETTER_NAMES[ch]||ch;
    document.getElementById('main-title').innerHTML = `Filtrage par radicale \u2014 <span class="ar">${ch}</span> (${tr2}) \u2014 DiSBIAC`;
    document.title = `Radical ${ch} (${tr2}) \u2014 DiSBIAC`;
    const sb = document.getElementById('summary-bar');
    sb.innerHTML = sumHtml; sb.style.display = sumHtml ? 'flex' : 'none';
    document.getElementById('results-area').innerHTML = tabHtml||'<p class="no-result">Aucun r\u00e9sultat.</p>';
    _lockRadColWidth('results-area');
    _buildRadLenBar('results-area', 'rad-len-bar');
    _applyRubFilter('results-area');
    _applyForeignFilter('results-area');
    var nFor = Array.from(document.querySelectorAll('#results-area tbody tr[data-for="1"]')).length;
    _updateForeignGroup('rad', nFor);
    _rubFilterEnable();
    document.querySelectorAll('.kb-btn').forEach(b=>b.classList.toggle('active', b.dataset.letter===ch));
    _kbUpdateToggle(ch);
    document.getElementById('status').textContent='';
    history.replaceState(null,'','?letter='+encodeURIComponent(ch));
    _syncGroups();
    applySticky();
  }, 10);
}

function doClear() {
  _rubFilterReset();
  document.getElementById('status').textContent='';
  var sb = document.getElementById('summary-bar');
  sb.style.display='none'; sb.innerHTML='';
  var rlb = document.getElementById('rad-len-bar');
  rlb.style.display='none'; rlb.innerHTML='';
  var sab = document.getElementById('sel-action-bar');
  sab.style.display='none'; sab.innerHTML='';
  document.getElementById('results-area').innerHTML='<div class="empty-state">\u2190 Cliquez une lettre ou tapez dans le champ</div>';
  document.getElementById('main-title').innerHTML='Filtrage par radicale \u2014 DiSBIAC';
  document.title='Filtrage par radicale \u2014 DiSBIAC';
  document.querySelectorAll('.kb-btn').forEach(function(b){ b.classList.remove('active','active2'); });
  _kbUpdateToggle(null);
  history.replaceState(null,'',window.location.pathname);
  _syncGroups();
  applySticky();
}

// ── Onglets ───────────────────────────────────────────────────────────────────────────────
var currentTab = 'rad';
function switchTab(tab) {
  currentTab = tab;
  var isEditor = tab === 'help' || tab === 'about';
  // Panes de filtre (ribbon-tools)
  document.getElementById('pane-rad').style.display   = tab==='rad'   ? '' : 'none';
  document.getElementById('pane-big').style.display   = tab==='big'   ? '' : 'none';
  document.getElementById('pane-help').style.display  = tab==='help'  ? '' : 'none';
  document.getElementById('pane-about').style.display = tab==='about' ? '' : 'none';
  // Zones de résultats
  document.getElementById('results-area').style.display     = tab==='rad'   ? '' : 'none';
  document.getElementById('big-results-area').style.display = tab==='big'   ? '' : 'none';
  document.getElementById('help-area').style.display        = tab==='help'  ? '' : 'none';
  document.getElementById('about-area').style.display       = tab==='about' ? '' : 'none';
  // Masquer le groupe clavier pour les onglets éditeur
  var _gl = document.getElementById('grp-lettres');
  if (_gl) _gl.style.display = isEditor ? 'none' : '';
  document.getElementById('btn-clear').style.display = tab==='rad' ? '' : 'none';
  document.getElementById('status').style.display    = tab==='rad' ? '' : 'none';
  // Onglets actifs
  ['rad','big','help','about'].forEach(function(t) {
    var el = document.getElementById('tab-'+t);
    if (el) el.classList.toggle('active', t===tab);
  });
  if (isEditor) { applySticky(); return; }
  // Resynchroniser les couleurs du clavier selon l'onglet actif
  var curToggleAr = kbToggle.querySelector('.kb-tog-ar');
  var curLetter = curToggleAr ? curToggleAr.textContent.trim() : '';
  document.querySelectorAll('.kb-btn').forEach(function(b) {
    if (tab === 'rad') {
      b.classList.toggle('active',  b.dataset.letter === curLetter);
      b.classList.remove('active2');
    } else {
      b.classList.toggle('active',  b.dataset.letter === bigL1);
      b.classList.toggle('active2', b.dataset.letter === bigL2);
    }
  });
  applySticky();
  // Sync état du filtre rubrique selon l'onglet
  if (tab === 'rad') {
    var _hasRad = !!document.querySelector('#results-area .pos-section');
    if (!_hasRad) _rubFilterReset(); else _rubFilterEnable();
  } else {
    var _hasBig = !!(bigL1 && bigL2 && document.querySelector('#big-results-area .pos-section'));
    if (!_hasBig) _rubFilterReset(); else _rubFilterEnable();
  }
}

// ── Onglet 2 : Digramme ─────────────────────────────────────────────────────────────────────────────
var bigL1=null, bigL2=null, bigActiveSlot='l1';
var bigModes=new Set([1]);
var _bigModeCounts={};  // {mode: {total, foreign}} peuplé à chaque doFilterBigram
const MODE_LABELS={1:'Cons\u00e9cutif direct',2:'Paire directe',3:'Cons\u00e9cutif inverse',4:'Paire inverse'};

function _updateSlotUI() {
  var b1=document.getElementById('big-l1'), b2=document.getElementById('big-l2');
  b1.textContent=bigL1||'\u25a1'; b2.textContent=bigL2||'\u25a1';
  b1.classList.toggle('filled',!!bigL1); b1.classList.toggle('empty',!bigL1);
  b2.classList.toggle('filled',!!bigL2); b2.classList.toggle('empty',!bigL2);
  b1.classList.toggle('active-slot', bigActiveSlot==='l1');
  b2.classList.toggle('active-slot', bigActiveSlot==='l2');
}
function setBigLetter(letter) {
  const ch=normHamza(letter);
  if (bigActiveSlot==='l1') { bigL1=ch; bigActiveSlot='l2'; }
  else                      { bigL2=ch; bigActiveSlot='l1'; }
  document.querySelectorAll('.kb-btn').forEach(b=>{
    b.classList.toggle('active',  b.dataset.letter===bigL1);
    b.classList.toggle('active2', b.dataset.letter===bigL2);
  });
  _updateSlotUI();
  if (bigL1&&bigL2) doFilterBigram();
}
function swapBig() {
  [bigL1,bigL2]=[bigL2,bigL1];
  _updateSlotUI();
  document.querySelectorAll('.kb-btn').forEach(b=>{
    b.classList.toggle('active',  b.dataset.letter===bigL1);
    b.classList.toggle('active2', b.dataset.letter===bigL2);
  });
  if (bigL1&&bigL2) doFilterBigram();
}
function clearBig() {
  bigL1=bigL2=null; bigActiveSlot='l1';
  _rubFilterReset();
  _updateSlotUI();
  document.querySelectorAll('.kb-btn').forEach(b=>b.classList.remove('active','active2'));
  document.querySelectorAll('.mode-btn').forEach(function(b){
    b.querySelector('.mode-count')?.remove();
    b.classList.remove('viewing');
  });
  document.getElementById('big-status').textContent='';
  var brlb = document.getElementById('big-rad-len-bar');
  brlb.innerHTML='';
  var bsab = document.getElementById('big-sel-action-bar');
  bsab.style.display='none'; bsab.innerHTML='';
  document.getElementById('big-results-area').innerHTML='<div class=\"empty-state\">\u2190 S\u00e9lectionnez deux lettres et un mode</div>';
  document.getElementById('main-title').textContent='Filtrage par digramme \u2014 DiSBIAC';
  document.title='Filtrage par digramme \u2014 DiSBIAC';
  history.replaceState(null,'',window.location.pathname+'?tab=big');
  _syncGroups();
  applySticky();
}
function matchBigram(rad, l1, l2, mode) {
  var a=(mode<=2)?l1:l2, b=(mode<=2)?l2:l1;
  var consec=(mode===1||mode===3), positions=[];
  for (var i=0;i<rad.length;i++) {
    if (rad[i]!==a) continue;
    for (var j=i+1;j<rad.length;j++) {
      if (consec&&j!==i+1) break;
      if (rad[j]===b) {
        var pL1=(mode<=2)?i+1:j+1, pL2=(mode<=2)?j+1:i+1;
        positions.push([pL1,pL2]);
      }
    }
  }
  return positions;
}
function bigFilterByMode(mode) {
  document.querySelectorAll('[id^="big-mode-"]').forEach(s=>{
    s.style.display=(mode===0||(s.id==='big-mode-'+mode))?'':'none';
  });
  document.querySelectorAll('.mode-btn').forEach(function(b){
    b.classList.toggle('viewing', mode!==0 && Number(b.dataset.mode)===mode);
  });
  const sa=document.getElementById('big-show-all');
  if (sa) sa.style.display=mode===0?'none':'';
  applySticky();
}
function doFilterBigram() {
  if (!bigL1||!bigL2) return;
  document.getElementById('big-status').textContent='\u23f3 Filtrage\u2026';
  setTimeout(function(){
    const allModes=[1,2,3,4];
    const activeModes=Array.from(bigModes).sort((a,b)=>a-b);
    const byMode={};
    allModes.forEach(m=>byMode[m]=[]);
    for (const [arW,arW_norm,hHtml,sid,slbl,eid,parents,isForeign] of ENTRIES) {
      const r=_radFromEntry(arW, arW_norm, hHtml, isForeign);
      for (const mode of allModes) {
        const pos=matchBigram(r,bigL1,bigL2,mode);
        if (pos.length) byMode[mode].push({arW,r,hHtml,sid,slbl,eid,parents,isForeign,pos});
      }
    }
    const tr1=LETTER_NAMES[bigL1]||bigL1, tr2=LETTER_NAMES[bigL2]||bigL2;
    // Stocker les compteurs par mode pour _refreshBadges (modes inactifs sans section DOM)
    allModes.forEach(function(m){
      _bigModeCounts[m] = {
        total:   byMode[m].length,
        foreign: byMode[m].filter(function(e){ return e.isForeign; }).length
      };
    });
    // Tri par radical lettre à lettre (alphabet arabe traditionnel)
    activeModes.forEach(function(m){
      byMode[m].sort(function(a,b){ return radCmp(a.r, b.r); });
    });
    const pairLbl=`<span class="ar">${bigL1}</span>\u202f+\u202f<span class="ar">${bigL2}</span>`;
    // Injecter les badges de résultat dans chaque .mode-btn
    document.querySelectorAll('.mode-btn').forEach(function(b){
      var m=Number(b.dataset.mode);
      b.querySelector('.mode-count')?.remove();
      if (byMode[m]!==undefined) {
        var sp=document.createElement('span');
        sp.className='mode-count'; sp.textContent=byMode[m].length;
        b.appendChild(sp);
      }
    });
    let tabHtml='';
    for (const mode of activeModes) {
      const ents=byMode[mode], n=ents.length;
      const mLabel=MODE_LABELS[mode]||'Mode '+mode;
      let rows='';
      for (const e of ents) {
        const p=e.pos[0];
        const forCls=e.isForeign ? 'foreign-row' : '';
        rows+=`<tr data-seq="${e.sid}" data-rad="${e.r.length}" data-rub="${getRubrique(e.eid)}" data-for="${e.isForeign||0}" class="${forCls}">`
          +`<td class="sel-col"><input type="checkbox" class="entry-chk"/></td>`
          +`<td><span class="ar">${e.arW}</span></td>`
          +`<td><span class="rad">${highlightBigram(e.r,p[0],p[1])}</span>`
          +`<span style="display:block;font-size:.78em;color:#888">R${p[0]}\u2013R${p[1]}</span></td>`
          +`<td class=\"desc\">${e.hHtml||'\u2014'}</td>`
          +`<td class="path">${formatPath(e.parents)}<br/><a class="id-badge" href="${CORPUS}#${e.eid}" target="disbiac_window">Atteindre\u2026</a></td>`
          +`</tr>`;
      }
      tabHtml+=`<div class="pos-section" id="big-mode-${mode}">`
        +`<h2><span class="mode-label">${mLabel}</span>\u00a0${pairLbl} (${tr1}+${tr2})`
        +` <span class="pos-count">(${n} entr\u00e9es)</span></h2>`
        +`<table><thead><tr>`
        +`<th class="sel-col"><button class="sel-all-btn" onclick="toggleSelAll(this)" title="Tout s\u00e9lectionner">\u2261</button></th><th>Mot arabe</th><th>Radicales\u00a0/ Pos.</th><th>Description</th>`
        +`<th class="sortable" onclick="sortTableBySeq(this)">Chemin\u00a0/ ID \u21c5</th>`
        +`</tr></thead><tbody>${rows}</tbody></table></div>`;
    }
    const sabB = document.getElementById('big-sel-action-bar');
    sabB.innerHTML = `<button class="btn-show-sel" id="btn-show-sel-big" onclick="showSel('big-results-area')" disabled>\u2611 Afficher la s\u00e9lection</button>`
      +`<button class="btn-export-doc" id="btn-export-doc-big" onclick="exportSelDoc('big-results-area')" disabled title="Export tableau Word">&#x229e; Tableau .doc</button>`
      +`<button class="btn-export-lst" id="btn-export-lst-big" onclick="exportSelLst('big-results-area')" disabled title="Export liste Word">\u2261 Liste .doc</button>`;
    sabB.style.display = 'flex';
    document.getElementById('main-title').innerHTML=`Digramme ${pairLbl} (${tr1}+${tr2}) \u2014 DiSBIAC`;
    document.title=`Digramme ${bigL1}+${bigL2} \u2014 DiSBIAC`;
    document.getElementById('big-results-area').innerHTML=tabHtml||'<p class=\"no-result\">Aucun r\u00e9sultat.</p>';
    _buildRadLenBar('big-results-area', 'big-rad-len-bar');
    _applyRubFilter('big-results-area');
    _applyForeignFilter('big-results-area');
    var nForBig = Array.from(document.querySelectorAll('#big-results-area tbody tr[data-for="1"]')).length;
    _updateForeignGroup('big', nForBig);
    _rubFilterEnable();
    document.getElementById('big-status').textContent='';
    const mStr=Array.from(bigModes).sort().join(',');
    history.replaceState(null,'','?tab=big&l1='+encodeURIComponent(bigL1)+'&l2='+encodeURIComponent(bigL2)+'&modes='+mStr);
    _syncGroups();
    applySticky();
  },10);
}

function _syncGroups() {
  var map = [
    ['grp-rad-pos',    'summary-bar'],
    ['grp-rad-racine', 'rad-len-bar'],
    ['grp-rad-sel',    'sel-action-bar'],
    ['grp-big-racine', 'big-rad-len-bar'],
    ['grp-big-sel',    'big-sel-action-bar'],
  ];
  map.forEach(function(pair) {
    var grp   = document.getElementById(pair[0]);
    var inner = document.getElementById(pair[1]);
    if (grp && inner) grp.style.display = inner.innerHTML.trim() ? 'flex' : 'none';
  });
  // Les groupes EMPRUNTS sont gérés par _updateForeignGroup, ne pas les toucher ici
}
function _buildRadLenBar(areaId, barId) {
  var area = document.getElementById(areaId);
  var bar  = document.getElementById(barId);
  if (!area || !bar) return;
  // Compter les entrées par longueur de radicale
  var counts = {};
  area.querySelectorAll('tbody tr[data-rad]').forEach(function(r){
    var l = Number(r.dataset.rad);
    counts[l] = (counts[l]||0)+1;
  });
  var lens = Object.keys(counts).map(Number).sort(function(a,b){return a-b;});
  if (lens.length <= 1) { bar.innerHTML=''; return; }
  var html = '';
  lens.forEach(function(l){
    var lbl = l === 1 ? '1 lettre' : l + ' lettres';
    html += '<button class="rlen-btn" data-len="'+l+'" onclick="_filterByRadLen(\''+areaId+'\','+l+',this)">'
      +lbl+'<span class="rlen-count">'+counts[l]+'</span></button>';
  });
  var total = lens.reduce(function(s,l){ return s+counts[l]; }, 0);
  html += '<button class="rlen-btn active" data-len="0" onclick="_filterByRadLen(\''+areaId+'\',0,this)">Toutes<span class="rlen-count">'+total+'</span></button>';
  bar.innerHTML = html;
}
function _filterByRadLen(areaId, len, btn) {
  var area = document.getElementById(areaId);
  _currentRadLen = len || 0;
  // Mettre à jour bouton actif
  var bar = btn.closest('.rad-len-bar');
  bar.querySelectorAll('.rlen-btn').forEach(function(b){ b.classList.toggle('active', b===btn); });
  // Afficher/masquer les lignes selon data-rad
  area.querySelectorAll('tbody tr[data-rad]').forEach(function(r){
    r.style.display = (!len || Number(r.dataset.rad)===len) ? '' : 'none';
  });
  // Mettre à jour le libellé dans les titres h2
  var lenLbl = len ? (' \u2014 ' + (len === 1 ? '1\u00a0lettre' : len + '\u00a0lettres')) : '';
  area.querySelectorAll('.pos-section h2 .rad-len-info').forEach(function(s){ s.textContent = lenLbl; });
  // Masquer les pos-section vides (respect filtre position + rubrique + emprunts)
  area.querySelectorAll('.pos-section').forEach(function(s){
    var hasVisible = Array.from(s.querySelectorAll('tbody tr')).some(function(r){
      return r.style.display !== 'none'
        && !r.classList.contains('rub-hidden')
        && !r.classList.contains('foreign-hidden');
    });
    s.style.display = (hasVisible && (!_currentPosFilter || s.id === 'pos-' + _currentPosFilter)) ? '' : 'none';
  });
  var _ruActive3 = (areaId === 'results-area') ? _racineUniqueRad : _racineUniqueBig;
  if (_ruActive3) { _applyRacineUnique(areaId, true); return; }
  _refreshBadges(areaId);
  applySticky();
}

// ── Clavier widget ──────────────────────────────────────────────────────────────────────────────
var kbToggle = document.getElementById('kb-toggle');
var kbPopup  = document.getElementById('kb-popup');
kbToggle.addEventListener('click', function(e){
  e.stopPropagation();
  kbPopup.classList.toggle('open');
  if (kbPopup.classList.contains('open')) {
    var rt = document.getElementById('ribbon-tools').getBoundingClientRect();
    var kr = kbToggle.getBoundingClientRect();
    kbPopup.style.left = Math.max(0, kr.left - rt.left) + 'px';
  }
});
document.addEventListener('click', function(){
  kbPopup.classList.remove('open');
});
kbPopup.addEventListener('click', function(e){ e.stopPropagation(); });
function _kbUpdateToggle(letter) {
  if (letter) {
    var tr = LETTER_NAMES[letter] || letter;
    kbToggle.innerHTML = '&#x1F524; <span class="kb-tog-ar">'+letter+'</span> ('+tr+') &#x25BE;';
    kbToggle.classList.add('has-active');
  } else {
    kbToggle.innerHTML = '&#x1F524; Clavier &#x25BE;';
    kbToggle.classList.remove('has-active');
  }
}
document.querySelectorAll('.kb-btn').forEach(function(b){
  b.addEventListener('click',function(){
    if (currentTab==='rad') {
      kbPopup.classList.remove('open');
      doFilter(this.dataset.letter);
    } else {
      var wasL1 = (bigActiveSlot === 'l1');
      setBigLetter(this.dataset.letter);
      // Ferme seulement après la 2ᵉ lettre (quand on vient de remplir l1,
      // bigActiveSlot a basculé sur 'l2' → on était sur l1 avant)
      if (!wasL1) kbPopup.classList.remove('open');
    }
  });
});
// ── Handlers onglet 1 ────────────────────────────────────────────────────────────────────────────
document.getElementById('btn-clear').addEventListener('click',doClear);
// ── Handlers onglet 2 ────────────────────────────────────────────────────────────────────────────
document.getElementById('big-swap').addEventListener('click',swapBig);
document.getElementById('big-clear').addEventListener('click',clearBig);
document.getElementById('big-l1').addEventListener('click',function(){ bigActiveSlot='l1'; _updateSlotUI(); });
document.getElementById('big-l2').addEventListener('click',function(){ bigActiveSlot='l2'; _updateSlotUI(); });
document.querySelectorAll('.mode-btn').forEach(function(btn){
  btn.addEventListener('click',function(){
    const m=Number(this.dataset.mode);
    if (bigModes.has(m)) { if (bigModes.size>1) bigModes.delete(m); }
    else bigModes.add(m);
    document.querySelectorAll('.mode-btn').forEach(b=>{
      b.classList.toggle('active',bigModes.has(Number(b.dataset.mode)));
      b.classList.remove('viewing');
    });
    if (bigL1&&bigL2) doFilterBigram();
  });
});
// ── Sélection ─────────────────────────────────────────────────────────────────────────────────
function toggleSelAll(btn) {
  var table = btn.closest('table');
  var chks = Array.from(table.querySelectorAll('tbody .entry-chk')).filter(function(c) {
    var tr = c.closest('tr');
    if (!tr) return false;
    if (tr.style.display === 'none') return false;
    var hidden = ['rad-unique-hidden','rub-hidden','sect-hidden','foreign-hidden'];
    for (var i=0; i<hidden.length; ++i) {
      if (tr.classList.contains(hidden[i])) return false;
    }
    return true;
  });
  var allChecked = chks.length > 0 && chks.every(function(c){ return c.checked; });
  chks.forEach(function(c){ c.checked = !allChecked; });
  btn.textContent = '\u2261';
  _refreshSelBtn(table.closest('#results-area, #big-results-area'));
}
function _refreshSelBtn(area) {
  if (!area) return;
  var count = area.querySelectorAll('.entry-chk:checked').length;
  var btnId = area.id === 'results-area' ? 'btn-show-sel' : 'btn-show-sel-big';
  var expId = area.id === 'results-area' ? 'btn-export-doc' : 'btn-export-doc-big';
  var lstId = area.id === 'results-area' ? 'btn-export-lst' : 'btn-export-lst-big';
  var btn = document.getElementById(btnId);
  var exp = document.getElementById(expId);
  var lst = document.getElementById(lstId);
  if (!btn || btn.dataset.mode === 'sel') return;
  btn.disabled = count === 0;
  if (exp) exp.disabled = count === 0;
  if (lst) lst.disabled = count === 0;
  btn.textContent = count > 0
    ? '\u2611 Afficher la s\u00e9lection ('+count+')'
    : '\u2611 Afficher la s\u00e9lection';
}
function showSel(areaId) {
  var area = document.getElementById(areaId);
  var btnId = areaId === 'results-area' ? 'btn-show-sel' : 'btn-show-sel-big';
  var btn = document.getElementById(btnId);
  if (!btn) return;
  if (btn.dataset.mode === 'sel') {
    area.querySelectorAll('tbody tr').forEach(function(r){ r.style.display = ''; });
    area.querySelectorAll('.pos-section').forEach(function(s){
      var hasVisible = Array.from(s.querySelectorAll('tbody tr'))
        .some(function(r){ return !r.classList.contains('rub-hidden'); });
      s.style.display = hasVisible ? '' : 'none';
    });
    btn.dataset.mode = '';
    _refreshSelBtn(area);
    applySticky();
    return;
  }
  var count = area.querySelectorAll('.entry-chk:checked').length;
  if (!count) return;
  area.querySelectorAll('tbody tr').forEach(function(r) {
    var chk = r.querySelector('.entry-chk');
    if (chk) r.style.display = chk.checked ? '' : 'none';
  });
  area.querySelectorAll('.pos-section').forEach(function(s) {
    var hasVisible = Array.from(s.querySelectorAll('tbody tr'))
                         .some(function(r){ return r.style.display !== 'none'; });
    s.style.display = hasVisible ? '' : 'none';
  });
  btn.dataset.mode = 'sel';
  btn.disabled = false;
  btn.textContent = '\u21a9 Tout r\u00e9afficher';
  applySticky();
}
function _prepForWord(cell) {
  // Clone le contenu et injecte les styles inline nécessaires pour Word
  var clone = cell.cloneNode(true);
  // 1. Spans .ar : police Arabic + direction RTL explicite
  clone.querySelectorAll('.ar').forEach(function(s) {
    s.removeAttribute('class');
    s.setAttribute('dir', 'rtl');
    s.style.cssText = 'font-family:"Traditional Arabic","Arabic Typesetting",serif;'
      +'font-size:14pt;direction:rtl;unicode-bidi:bidi-override;color:#1a1a8c;font-style:normal;';
  });
  // 2. <em> → <span> italic Times New Roman (évite l'italique synthétique de Word)
  clone.querySelectorAll('em, i').forEach(function(e) {
    var sp = document.createElement('span');
    sp.style.cssText = 'font-style:italic;font-family:"Times New Roman",Times,serif;';
    while (e.firstChild) sp.appendChild(e.firstChild);
    e.parentNode.replaceChild(sp, e);
  });
  // 3. <strong> → <span> gras explicite
  clone.querySelectorAll('strong, b').forEach(function(e) {
    var sp = document.createElement('span');
    sp.style.cssText = e.style.cssText + 'font-weight:bold;font-family:"Times New Roman",Times,serif;';
    while (e.firstChild) sp.appendChild(e.firstChild);
    e.parentNode.replaceChild(sp, e);
  });
  // 4. <u> → conserver avec style explicite
  clone.querySelectorAll('u').forEach(function(e) {
    e.style.textDecoration = 'underline';
  });
  // 5. Nettoyer les nœuds texte : supprimer RLM/LRM (U+200F/U+200E) et normaliser NBSP → espace
  var walker = document.createTreeWalker(clone, NodeFilter.SHOW_TEXT, null, false);
  var textNodes = [];
  while (walker.nextNode()) textNodes.push(walker.currentNode);
  textNodes.forEach(function(t) {
    t.nodeValue = t.nodeValue
      .replace(/[\u200F\u200E\u200B\u202A\u202B\u202C\u202D\u202E]/g, '')
      .replace(/\u00A0/g, ' ');
  });
  return clone.innerHTML;
}
function exportSelDoc(areaId) {
  var area = document.getElementById(areaId);
  var barId = areaId==='results-area' ? 'rad-len-bar' : 'big-rad-len-bar';
  var bar = document.getElementById(barId);
  var activeRlenBtn = bar ? bar.querySelector('.rlen-btn.active') : null;
  var rlenLabel = '';
  if (activeRlenBtn && activeRlenBtn.dataset.len!=='0') {
    var len = Number(activeRlenBtn.dataset.len);
    if (len === 2) rlenLabel = 'racines bilitères';
    else if (len === 3) rlenLabel = 'racines trilitères';
    else if (len === 4) rlenLabel = 'racines quadrilitères';
    else rlenLabel = activeRlenBtn.innerText.replace(/\d+/g,'').trim();
  }
  var rows = Array.from(area.querySelectorAll('tbody tr')).filter(function(r){
    var chk = r.querySelector('.entry-chk');
    return chk && chk.checked;
  });
  if (!rows.length) return;
  // Grouper par section .pos-section pour insérer les titres h2
  var sections = Array.from(area.querySelectorAll('.pos-section'));
  var bodyHtml = '';
  sections.forEach(function(sec) {
    var secRows = Array.from(sec.querySelectorAll('tbody tr')).filter(function(r){
      var chk = r.querySelector('.entry-chk');
      return chk && chk.checked;
    });
    if (!secRows.length) return;
    // Titre de section (innerText du h2, sans le compteur entre parenthèses)
    var h2 = sec.querySelector('h2');
    var secTitle = h2 ? h2.innerText.replace(/\s*\(\d+\s*entr[^\)]*\)/i,'').trim() : '';
    if (secTitle) {
      bodyHtml += '<p style="font-size:13pt;font-weight:bold;margin:12pt 0 4pt;'
        +'font-family:Times New Roman,serif;border-bottom:1px solid #aaa;padding-bottom:2pt;">'
        +secTitle+'</p>';
    }
    bodyHtml += '<table><thead><tr>'
      +'<th style="width:30%" dir="ltr">Chemin\u00a0/ ID</th>'
      +'<th dir="ltr">Entr\u00e9e lexicale</th>'
      +'</tr></thead><tbody>';
    secRows.forEach(function(r) {
      var dCell = r.querySelector('td.desc');
      var pCell = r.querySelector('td.path');
      var dHtml = dCell ? _prepForWord(dCell) : '\u2014';
      var pClone = pCell ? pCell.cloneNode(true) : null;
      if (pClone) { var badge = pClone.querySelector('.id-badge'); if (badge) badge.remove(); }
      var pText = pClone ? pClone.innerText.replace(/\s+/g,' ').trim() : '';
      bodyHtml += '<tr>'
        +'<td style="width:30%;vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;'
        +'font-family:Times New Roman,serif;font-size:10pt;color:#333;" dir="ltr">'
        +'<p style="margin:0">'+pText+'</p></td>'
        +'<td style="vertical-align:top;border:1px solid #ccc;padding:4pt 6pt;" dir="ltr">'
        +'<p style="margin:0;font-family:Times New Roman,serif;font-size:12pt;">'+dHtml+'</p></td>'
        +'</tr>';
    });
    bodyHtml += '</tbody></table>';
  });
  var n = rows.length;
  var docHtml = '<!DOCTYPE html>'
    +'<html xmlns:o="urn:schemas-microsoft-com:office:office"'
    +' xmlns:w="urn:schemas-microsoft-com:office:word"'
    +' xmlns="http://www.w3.org/TR/REC-html40">'
    +'<head><meta charset="utf-8">'
    +'<!--[if gte mso 9]><xml><w:WordDocument>'
    +'<w:View>Normal</w:View><w:Zoom>100</w:Zoom>'
    +'</w:WordDocument></xml><![endif]-->'
    +'<style>'
    +'body{font-family:"Times New Roman",serif;font-size:12pt;margin:2cm;}'
    +'table{border-collapse:collapse;width:100%;}'
    +'th{background:#e8e8e8;border:1px solid #888;padding:4pt 6pt;'
    +'font-family:"Times New Roman",serif;text-align:left;}'
    +'</style>'
    +'</head><body>'
    +'<p style="font-size:14pt;font-weight:bold;margin-bottom:8pt">'
  +'DiSBIAC \u2014 S\u00e9lection export\u00e9e ('+n+' entr\u00e9e'+(n>1?'s':'')
  +(rlenLabel ? ' \u2014 '+rlenLabel : '')+')</p>'
    +bodyHtml
    +'</body></html>';
  var blob = new Blob(['\uFEFF'+docHtml], {type:'application/msword'});
  var url = URL.createObjectURL(blob);
  var a = document.createElement('a');
  a.href = url; a.download = 'disbiac_selection.doc';
  document.body.appendChild(a); a.click();
  setTimeout(function(){ document.body.removeChild(a); URL.revokeObjectURL(url); }, 200);
}
function exportSelLst(areaId) {
  var area = document.getElementById(areaId);
  var barId = areaId==='results-area' ? 'rad-len-bar' : 'big-rad-len-bar';
  var bar = document.getElementById(barId);
  var activeRlenBtn = bar ? bar.querySelector('.rlen-btn.active') : null;
  var rlenLabel = (activeRlenBtn && activeRlenBtn.dataset.len!=='0')
    ? activeRlenBtn.innerText.replace(/\d+/g,'').trim() : '';
  var rows = Array.from(area.querySelectorAll('tbody tr')).filter(function(r){
    var chk = r.querySelector('.entry-chk');
    return chk && chk.checked;
  });
  if (!rows.length) return;
  var sections = Array.from(area.querySelectorAll('.pos-section'));
  var bodyHtml = '';
  sections.forEach(function(sec) {
    var secRows = Array.from(sec.querySelectorAll('tbody tr')).filter(function(r){
      var chk = r.querySelector('.entry-chk');
      return chk && chk.checked;
    });
    if (!secRows.length) return;
    var h2 = sec.querySelector('h2');
    var secTitle = h2 ? h2.innerText.replace(/\s*\(\d+\s*entr[^\)]*\)/i,'').trim() : '';
    if (secTitle) {
      bodyHtml += '<p style="font-size:13pt;font-weight:bold;margin:12pt 0 4pt;'
        +'font-family:Times New Roman,serif;border-bottom:1px solid #aaa;padding-bottom:2pt;">'
        +secTitle+'</p>';
    }
    secRows.forEach(function(r) {
      var dCell = r.querySelector('td.desc');
      var pCell = r.querySelector('td.path');
      var dHtml = dCell ? _prepForWord(dCell) : '\u2014';
      var pClone = pCell ? pCell.cloneNode(true) : null;
      if (pClone) { var badge = pClone.querySelector('.id-badge'); if (badge) badge.remove(); }
      var pText = pClone ? pClone.innerText.replace(/\s+/g,' ').trim() : '';
      bodyHtml += '<p style="margin:4pt 0 0;font-family:Times New Roman,serif;'
        +'font-size:9pt;color:#555;font-style:italic;">'
        +pText+'</p>'
        +'<p style="margin:1pt 0 6pt;margin-left:2em;font-family:Times New Roman,serif;font-size:12pt;">'
        +dHtml+'</p>';
    });
  });
  var n = rows.length;
  var docHtml = '<!DOCTYPE html>'
    +'<html xmlns:o="urn:schemas-microsoft-com:office:office"'
    +' xmlns:w="urn:schemas-microsoft-com:office:word"'
    +' xmlns="http://www.w3.org/TR/REC-html40">'
    +'<head><meta charset="utf-8">'
    +'<!--[if gte mso 9]><xml><w:WordDocument>'
    +'<w:View>Normal</w:View><w:Zoom>100</w:Zoom>'
    +'</w:WordDocument></xml><![endif]-->'
    +'<style>body{font-family:"Times New Roman",serif;font-size:12pt;margin:2cm;}</style>'
    +'</head><body>'
    +'<p style="font-size:14pt;font-weight:bold;margin-bottom:8pt">'
    +'DiSBIAC \u2014 S\u00e9lection export\u00e9e ('+n+' entr\u00e9e'+(n>1?'s':'')
    +(rlenLabel ? ' \u2014 racines '+rlenLabel+'s' : '')+')</p>'
    +bodyHtml
    +'</body></html>';
  var blob = new Blob(['\uFEFF'+docHtml], {type:'application/msword'});
  var url = URL.createObjectURL(blob);
  var a = document.createElement('a');
  a.href = url; a.download = 'disbiac_selection_liste.doc';
  document.body.appendChild(a); a.click();
  setTimeout(function(){ document.body.removeChild(a); URL.revokeObjectURL(url); }, 200);
}
// ── Thème Dark / Okabe-Ito ─────────────────────────────────────────────────────────────────────────
function _applyTheme() {
  document.body.classList.toggle('dark-mode', darkMode);
  document.body.classList.toggle('cb', cbMode);
  document.documentElement.classList.toggle('dark-mode', darkMode);
  document.documentElement.classList.toggle('cb', cbMode);
}
function toggleDarkMode() {
  darkMode = !darkMode; cbMode = false;
  _applyTheme();
  var btn = document.getElementById('btn-dark');
  if (darkMode) { btn.textContent = '\u2600\ufe0f Light'; btn.classList.add('active'); }
  else          { btn.textContent = '\ud83c\udf19 Dark'; btn.classList.remove('active'); }
  var btnCb = document.getElementById('btn-cb');
  if (btnCb) btnCb.classList.remove('active');
  try { localStorage.setItem('disbiac-theme', darkMode ? 'dark' : 'light'); } catch(e) {}
}
function toggleCB() {
  cbMode = !cbMode; darkMode = false;
  _applyTheme();
  var btn = document.getElementById('btn-cb');
  if (cbMode) btn.classList.add('active'); else btn.classList.remove('active');
  var btnD = document.getElementById('btn-dark');
  if (btnD) { btnD.classList.remove('active'); btnD.textContent = '\ud83c\udf19 Dark'; }
  try { localStorage.setItem('disbiac-theme', cbMode ? 'okabe' : 'light'); } catch(e) {}
}
document.getElementById('results-area').addEventListener('change', function(e) {
  if (e.target.classList.contains('entry-chk')) _refreshSelBtn(this);
});
document.getElementById('big-results-area').addEventListener('change', function(e) {
  if (e.target.classList.contains('entry-chk')) _refreshSelBtn(this);
});
// ── Initialisation ─────────────────────────────────────────────────────────────────────────────────────
// ── Éditeurs Help / About ─────────────────────────────────────────────────
function edCmd(pane, cmd, val) {
  var el = document.getElementById(pane+'-content');
  el.focus();
  document.execCommand(cmd, false, val || null);
  _edUpdateToolbar(pane);
  edSave(pane);
}
function edSetFontSize(pane, pt) {
  /* execCommand fontSize n'accepte que 1-7 ; on injecte un marqueur size="7"
     puis on le remplace par un <span style="font-size:Xpt">. */
  var el = document.getElementById(pane+'-content');
  el.focus();
  document.execCommand('fontSize', false, '7');
  el.querySelectorAll('font[size="7"]').forEach(function(f) {
    var sp = document.createElement('span');
    sp.style.fontSize = pt + 'pt';
    while (f.firstChild) sp.appendChild(f.firstChild);
    f.parentNode.replaceChild(sp, f);
  });
  edSave(pane);
}
var _fmtPaint = null;
function _edGetFormatAtCursor() {
  /* Lit les propriétés réelles du texte au point d'insertion (computed style) */
  var bold      = document.queryCommandState('bold');
  var italic    = document.queryCommandState('italic');
  var underline = document.queryCommandState('underline');
  var fontName  = '';
  var fontSizePt = 12;
  var sel = window.getSelection();
  if (sel && sel.rangeCount > 0) {
    var node = sel.anchorNode;
    if (node && node.nodeType === 3) node = node.parentElement;
    if (node && node.nodeType === 1) {
      var cs = window.getComputedStyle(node);
      fontName = cs.fontFamily.replace(/["']/g, '').split(',')[0].trim();
      var px = parseFloat(cs.fontSize);
      if (!isNaN(px)) fontSizePt = Math.round(px * 0.75);
    }
  }
  return {bold: bold, italic: italic, underline: underline, fontName: fontName, fontSizePt: fontSizePt};
}
function _edUpdateToolbar(pane) {
  var tb = document.getElementById('pane-'+pane);
  if (!tb) return;
  var fmt = _edGetFormatAtCursor();
  ['bold','italic','underline'].forEach(function(cmd) {
    var btn = tb.querySelector('[data-cmd="'+cmd+'"]');
    if (btn) btn.classList.toggle('active', fmt[cmd]);
  });
  /* Sync sélecteur police */
  var selFont = document.getElementById('sel-font-'+pane);
  if (selFont && fmt.fontName) {
    var fLow = fmt.fontName.toLowerCase();
    Array.from(selFont.options).forEach(function(o) {
      if (o.value.toLowerCase() === fLow) selFont.value = o.value;
    });
  }
  /* Sync sélecteur taille : option la plus proche */
  var selSize = document.getElementById('sel-size-'+pane);
  if (selSize && fmt.fontSizePt) {
    var sizes = Array.from(selSize.options).map(function(o){ return Number(o.value); });
    var nearest = sizes.reduce(function(a, b) {
      return Math.abs(b - fmt.fontSizePt) < Math.abs(a - fmt.fontSizePt) ? b : a;
    });
    selSize.value = String(nearest);
  }
}
function edFormatPainter(pane, btn) {
  if (_fmtPaint && _fmtPaint.pane === pane) {
    _fmtPaint = null; btn.classList.remove('active'); return;
  }
  var fmt = _edGetFormatAtCursor();
  _fmtPaint = {pane: pane, bold: fmt.bold, italic: fmt.italic, underline: fmt.underline,
               fontName: fmt.fontName, fontSizePt: fmt.fontSizePt};
  btn.classList.add('active');
}
function _edApplyFormatPainter(pane) {
  if (!_fmtPaint || _fmtPaint.pane !== pane) return;
  var fp = _fmtPaint;
  _fmtPaint = null;
  var btn = document.getElementById('fmt-paint-'+pane);
  if (btn) btn.classList.remove('active');
  var el = document.getElementById(pane+'-content');
  el.focus();
  if (fp.bold      !== document.queryCommandState('bold'))      document.execCommand('bold');
  if (fp.italic    !== document.queryCommandState('italic'))    document.execCommand('italic');
  if (fp.underline !== document.queryCommandState('underline')) document.execCommand('underline');
  if (fp.fontName)   document.execCommand('fontName', false, fp.fontName);
  if (fp.fontSizePt) edSetFontSize(pane, fp.fontSizePt);
  edSave(pane);
}
function edInsertImage(pane) {
  var inp = document.createElement('input');
  inp.type = 'file'; inp.accept = 'image/*';
  inp.onchange = function() {
    if (!inp.files || !inp.files[0]) return;
    var reader = new FileReader();
    reader.onload = function(e) {
      var el = document.getElementById(pane+'-content');
      el.focus();
      document.execCommand('insertHTML', false, '<img src="'+e.target.result+'" style="max-width:100%;height:auto">');
      edSave(pane);
    };
    reader.readAsDataURL(inp.files[0]);
  };
  inp.click();
}
function edClear(pane) {
  if (!confirm('Vider le contenu de cet onglet ?')) return;
  document.getElementById(pane+'-content').innerHTML = '';
  edSave(pane);
}
function edSave(pane) {
  try { localStorage.setItem('disbiac-editor-'+pane, document.getElementById(pane+'-content').innerHTML); } catch(e) {}
}
function edLoad(pane) {
  try {
    var saved = localStorage.getItem('disbiac-editor-'+pane);
    if (saved) document.getElementById(pane+'-content').innerHTML = saved;
  } catch(e) {}
}
function edKeydown(e, pane) {
  if (e.key === 'Tab') { e.preventDefault(); edCmd(pane, e.shiftKey ? 'outdent' : 'indent'); }
}
// Mettre à jour l'état de la toolbar à chaque sélection dans l'éditeur
['help','about'].forEach(function(pane) {
  document.addEventListener('selectionchange', function() {
    if (document.activeElement && document.activeElement.id === pane+'-content') {
      _edUpdateToolbar(pane);
    }
  });
  document.addEventListener('mouseup', function() {
    var el = document.getElementById(pane+'-content');
    if (el && el.contains(window.getSelection().anchorNode)) {
      _edApplyFormatPainter(pane);
    }
  });
});
// ── Initialisation ─────────────────────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
  const p=new URLSearchParams(window.location.search);
  const tab=p.get('tab');
  if (tab==='big') {
    switchTab('big');
    const modes=p.get('modes');
    if (modes) {
      bigModes=new Set(modes.split(',').map(Number).filter(n=>n>=1&&n<=4));
      document.querySelectorAll('.mode-btn').forEach(b=>b.classList.toggle('active',bigModes.has(Number(b.dataset.mode))));
    }
    const l1=p.get('l1'), l2=p.get('l2');
    if (l1) { bigL1=normHamza(l1); bigActiveSlot='l2'; }
    if (l2) { bigL2=normHamza(l2); bigActiveSlot='l1'; }
    _updateSlotUI();
    document.querySelectorAll('.kb-btn').forEach(b=>{
      b.classList.toggle('active',  b.dataset.letter===bigL1);
      b.classList.toggle('active2', b.dataset.letter===bigL2);
    });
    if (bigL1&&bigL2) doFilterBigram(); else applySticky();
  } else {
    const l=p.get('letter');
    if (l) { doFilter(l); }
    else applySticky();
  }
  // Sync boutons th\u00e8me
  if (darkMode) { var bd=document.getElementById('btn-dark'); if(bd){bd.classList.add('active');bd.textContent='\u2600\ufe0f Light';} }
  if (cbMode)   { var bc=document.getElementById('btn-cb');   if(bc) bc.classList.add('active'); }
});
</script>
</body>
</html>"""


# ── Widget ──────────────────────────────────────────────────────────────
_WIDGET_MARKER = "<!-- FILTER-WIDGET-INJECTED -->"

_WIDGET_SCRIPT = (
    "<!-- FILTER-WIDGET-INJECTED -->\n"
    "<style>\n"
    "#fw-btn {\n"
    "  position:fixed; bottom:20px; right:20px; z-index:9000;\n"
    "  background:#1a1a8c; color:#fff; border:none; border-radius:24px;\n"
    "  padding:8px 16px; font-size:14px; cursor:pointer;\n"
    "  box-shadow:0 3px 10px rgba(0,0,0,.25);\n"
    "  display:flex; align-items:center; gap:6px;\n"
    "}\n"
    "#fw-btn:hover { background:#2b2b6b; }\n"
    "#fw-popup {\n"
    "  position:fixed; bottom:64px; right:20px; z-index:9001;\n"
    "  background:#fff; border:1px solid #c0c8ef; border-radius:8px;\n"
    "  padding:10px 14px; box-shadow:0 4px 16px rgba(0,0,0,.18);\n"
    "  display:none; flex-direction:column; gap:8px; min-width:200px;\n"
    "}\n"
    "#fw-popup.open { display:flex; }\n"
    "#fw-sel-info { font-size:.88em; color:#555; min-height:1.3em; }\n"
    "#fw-sel-btn {\n"
    "  display:none; background:#c06080; color:#fff;\n"
    "  border:none; border-radius:5px; padding:5px 10px; cursor:pointer; font-size:.93em;\n"
    "}\n"
    "#fw-sel-btn:hover { background:#a0406a; }\n"
    "#fw-open-btn {\n"
    "  background:#1a1a8c; color:#fff;\n"
    "  border:none; border-radius:5px; padding:5px 10px; cursor:pointer; font-size:.93em;\n"
    "}\n"
    "#fw-open-btn:hover { background:#2b2b6b; }\n"
    "[id] { scroll-margin-top: 5px; }\n"
    "</style>\n"
    '<button id="fw-btn" title="Filtrage par radicale">\U0001f50d Radicale</button>\n'
    '<div id="fw-popup">\n'
    '  <div id="fw-sel-info">S\u00e9lectionnez du texte arabe dans la page\u2026</div>\n'
    '  <button id="fw-sel-btn">Filtrer par cette lettre</button>\n'
    '  <button id="fw-open-btn">Ouvrir le filtre</button>\n'
    "</div>\n"
    "<script>\n"
    "(function(){\n"
    "  var FILTER_URL = '08_filter_by_radical.html';\n"
    "  var btn=document.getElementById('fw-btn'),\n"
    "      popup=document.getElementById('fw-popup'),\n"
    "      selInfo=document.getElementById('fw-sel-info'),\n"
    "      selBtn=document.getElementById('fw-sel-btn'),\n"
    "      openBtn=document.getElementById('fw-open-btn'),\n"
    "      curLetter=null;\n"
    r"  var AR=/[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]/;" + "\n"
    r"  var DIAC=/[\u064B-\u065F\u0610-\u061A\u06D6-\u06DC\u06DF-\u06E4\u06E7\u06E8\u06EA-\u06ED]/g;" + "\n"
    r"  var HM={'\u0623':'\u0621','\u0625':'\u0621','\u0622':'\u0621','\u0624':'\u0621','\u0626':'\u0621','\u0671':'\u0627'};" + "\n"
    "  function norm(c){return HM[c]||c;}\n"
    "  function firstAr(s){\n"
    "    s=s.replace(DIAC,'');\n"
    "    for(var i=0;i<s.length;i++){var c=norm(s[i]);if(AR.test(c))return c;}\n"
    "    return null;\n"
    "  }\n"
    "  /* Ouvre le filtre sans passer par window.open() (bloqué sur file:// dans\n"
    "     Chrome/Windows) : un clic programmatique sur un <a> n'est jamais bloqué. */\n"
    "  function _fwOpen(url){\n"
    "    window.name='disbiac_window';\n"
    "    var a=document.createElement('a');\n"
    "    a.href=url; a.target='disbiac_filter';\n"
    "    document.body.appendChild(a); a.click(); document.body.removeChild(a);\n"
    "  }\n"
    "  btn.addEventListener('click',function(e){\n"
    "    e.stopPropagation();\n"
    "    var url=curLetter?FILTER_URL+'?letter='+encodeURIComponent(curLetter):FILTER_URL;\n"
    "    _fwOpen(url);\n"
    "  });\n"
    "  document.addEventListener('click',function(e){if(!popup.contains(e.target)&&e.target!==btn)popup.classList.remove('open');});\n"
    "  document.addEventListener('mouseup',function(){\n"
    "    var sel=window.getSelection();\n"
    "    if(!sel||sel.isCollapsed)return;\n"
    "    var ch=firstAr(sel.toString());\n"
    "    if(ch){\n"
    "      curLetter=ch;\n"
    "      selInfo.innerHTML='Lettre d\u00e9tect\u00e9e\u00a0: <strong style=\"font-family:serif;font-size:1.4em;color:#1a1a8c\">'+ch+'</strong>';\n"
    "      selBtn.style.display='inline-block';\n"
    "      popup.classList.add('open');\n"
    "    }\n"
    "  });\n"
    "  selBtn.addEventListener('click',function(){\n"
    "    if(curLetter){_fwOpen(FILTER_URL+'?letter='+encodeURIComponent(curLetter));}\n"
    "    popup.classList.remove('open');\n"
    "  });\n"
    "  openBtn.addEventListener('click',function(){\n"
    "    _fwOpen(FILTER_URL);\n"
    "    popup.classList.remove('open');\n"
    "  });\n"
    "})();\n"
    "</script>\n"
)



