"""
05_00_nav.py — Injecte un panneau de navigation (bookmarks) dans le HTML balisé.
Génère l'HTML de la navigation statiquement en Python.

Usage : python3 scripts/05_00_nav.py docs/fichier_04.html docs/fichier_05.html
        (si input == output, le fichier est modifié sur place)
Dépendances : beautifulsoup4

Port de 19_DiSBIAC_html3/scripts/04_add_nav.py vers 20_DiSBIAC_html4.
Modifications :
  • I/O renommés (*_04.html → *_05.html)
  • Bloc mort `p id="DiSBIAC"` supprimé (inexistant dans le nouveau pipeline)
    → remplacé par un ajout explicite de l'Introduction dans la nav
  • Doublon escape_html() supprimé
"""

import re
import sys
from bs4 import BeautifulSoup

# ── CSS ───────────────────────────────────────────────────────────────────────
CSS_NAV = """
  /* ── Panneau de navigation ───────────────────────────────────────────── */
  /* margin-left en CSS pour éviter le flash au chargement (FOUC).
     Le JS (DOMContentLoaded / toggleNav) le remplace par un style inline
     qui prend toujours le dessus, donc pas de conflit de spécificité. */
  body { max-width: none; margin-left: 310px; }
  #nav-panel {
    position: fixed; top: 0; left: 0; width: 298px; height: 100vh;
    background: #f4f4f4; border-right: 1px solid #bbb;
    overflow-y: auto; z-index: 200;
    font-family: sans-serif; font-size: 0.77em; line-height: 1.35;
    display: flex; flex-direction: column;
    will-change: transform;
    contain: paint;
  }
  #nav-panel.hidden { display: none; }
  /* body.nav-hidden : margin-left géré par JS ; classe conservée pour #nav-toggle */

  #nav-toggle {
    display: none; align-items: center; justify-content: center;
    padding: 0 16px; flex-shrink: 0;
    background: #1a1a8c; color: #fff;
    border: none; border-right: 2px solid #9aabcc;
    cursor: pointer; font-size: 1.2em;
    transition: background 0.15s;
  }
  #nav-toggle:hover { background: #2a2aaa; }
  body.nav-hidden #nav-toggle { display: flex; }
  body.dark-mode #nav-toggle { background: #1a1a2e; color: #8abaff; border-right-color: #4a4a6a; }
  body.dark-mode #nav-toggle:hover { background: #2a2a4e; }

  #nav-head {
    background: #1a1a8c; color: #fff; padding: 5px 8px;
    display: flex; justify-content: space-between; align-items: center;
    font-weight: bold; flex-shrink: 0;
  }
  #nav-head button { background: none; border: none; color: #fff; cursor: pointer; font-size: 1em; }

  #nav-toolbar {
    display: flex; flex-direction: column; gap: 4px; padding: 4px 6px;
    background: #e8eaf6; border-bottom: 1px solid #bbb; flex-shrink: 0;
  }
  #nav-toolbar > div {
    display: flex; gap: 4px;
  }
  #nav-toolbar button {
    flex: 1; font-size: 0.75em; padding: 2px 3px;
    border: 1px solid #aaa; border-radius: 3px;
    background: #b8bcd4; cursor: pointer; white-space: nowrap;
  }
  #nav-toolbar button:hover { background: #a8afc8; }

  #nav-tree-wrap { overflow-y: auto; flex: 1; }
  #nav-tree, #nav-tree ul { list-style: none; margin: 0; padding: 0; }
  #nav-tree ul { display: none; }

  /* Annuler le style global div[class] dans tout le panneau */
  #nav-panel div[class] { border-left: none; margin: 0; padding: 0; }

  #nav-panel .nav-row {
    display: flex; align-items: center; padding: 2px 4px;
    cursor: pointer; overflow: hidden;
  }
  #nav-panel .nav-row:hover { background: #dde8ff; }
  #nav-panel .nav-row.nav-active { background: #b8d0ff; }
  .nav-exp {
    min-width: 14px; text-align: center; flex-shrink: 0;
    color: #888; font-size: 0.85em; user-select: none;
  }
  .nav-lbl { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; }
  .nav-highlight { outline: 2px solid #f90 !important; outline-offset: 2px; }

  /* ── Palette Okabe-Ito (mode daltonien) ─────────────────────────────────
     Distinguishable pour deutéranopie, protanopie et tritanopie.
     Fond : teinte très claire ; bordure = couleur Okabe-Ito de la classe.
     ─────────────────────────────────────────────────────────────────────── */

  /* Hiérarchie principale */
  body.cb .fascicule      { background: #d0e8f8; border-left-color: #0072B2; }
  body.cb .sequence       { background: #ccf0e4; border-left-color: #007a58; }
  body.cb .semantisme     { background: #fdefd0; border-left-color: #c88000; }
  body.cb .sens           { background: #dceef8; border-left-color: #1a8fc8; }
  body.cb .sub_sens       { background: #fae6d4; border-left-color: #b04800; }
  body.cb .sub_sub_sens   { background: #f5e4f0; border-left-color: #a04a82; }
  body.cb .lexical_entry  { background: #f5f5f5; border-left-color: #707070; }

  /* Autres items (conteneur) */
  body.cb .autres_items   { background: #f8f5d0; border-left-color: #b8a000; }

  /* Enfants directs de autres_items — tous la même couleur */
  body.cb .noms_bases, body.cb .form_onomatop, body.cb .termes_scitech,
  body.cb .term_gram, body.cb .emprunts, body.cb .renvois,
  body.cb .autres_renvois, body.cb .inexpliques {
    background: #d8e2f5; border-left-color: #004898;
  }

  /* Sous-rubriques de termes_scitech — tous la même couleur */
  body.cb .bota_zoo, body.cb .habil, body.cb .autres_termes,
  body.cb .diverses, body.cb .le_cas {
    background: #d4ece4; border-left-color: #007060;
  }

  body.cb .nb_note_remarque { background: #ebebeb; border-left-color: #606060; }

  /* ── Dark Mode (thème normal uniquement, pas Okabe-Ito) ──────────────── */
  body.dark-mode { background: #1a1a1a; color: #e8e8e8; }

  /* Document et cadres colorés en dark mode */
  body.dark-mode .document       { background: #242424; border-left-color: #fff; color: #e8e8e8; }
  body.dark-mode .introduction   { background: #2a2a2a; border-left-color: #ccc; }
  body.dark-mode .fascicule      { background: #1a2a3a; border-left-color: #5a9ad9; }
  body.dark-mode .sequence       { background: #1a3a2a; border-left-color: #5abd7a; }
  body.dark-mode .sens           { background: #2a2a1a; border-left-color: #d4a060; }
  body.dark-mode .semantisme     { background: #2a2a1a; border-left-color: #d4a060; }
  body.dark-mode .sub_sens       { background: #3a2a1a; border-left-color: #d4704a; }
  body.dark-mode .sub_sub_sens   { background: #3a1a2a; border-left-color: #d04a6a; }
  body.dark-mode .lexical_entry  { background: #2a2a2a; border-left-color: #888; }
  body.dark-mode .autres_items   { background: #2a1a3a; border-left-color: #a060d0; }
  body.dark-mode .noms_bases, body.dark-mode .form_onomatop, body.dark-mode .termes_scitech,
  body.dark-mode .term_gram, body.dark-mode .emprunts, body.dark-mode .renvois,
  body.dark-mode .renvoi_vers, body.dark-mode .renvoi_seqinv, body.dark-mode .autres_renvois, body.dark-mode .inexpliques {
    background: #1a2a3a; border-left-color: #5a9ad9;
  }
  body.dark-mode .bota_zoo, body.dark-mode .habil, body.dark-mode .autres_termes,
  body.dark-mode .diverses, body.dark-mode .le_cas {
    background: #1a3a2a; border-left-color: #5abd7a;
  }
  body.dark-mode .nb_note_remarque { background: #2a2a2a; border-left-color: #888; }

  /* Panneau de navigation en dark mode */
  body.dark-mode #nav-panel {
    background: #2a2a2a; border-right-color: #444;
  }
  body.dark-mode #nav-panel .nav-row {
    color: #e8e8e8;
  }
  body.dark-mode #nav-panel .nav-row:hover { background: #3a4a6a; }
  body.dark-mode #nav-panel .nav-row.nav-active { background: #4a5a8a; }
  body.dark-mode .nav-exp { color: #999; }
  body.dark-mode .nav-lbl { color: #e8e8e8; }
  body.dark-mode #nav-head { background: #1a1a2e; border-bottom-color: #444; color: #e8e8e8; }
  body.dark-mode #nav-toolbar { background: #2a2a3a; border-bottom-color: #444; }
  body.dark-mode #nav-toolbar button { background: #4a4a5e; color: #e8e8e8; border-color: #666; }
  body.dark-mode #nav-toolbar button:hover { background: #5a5a7a; }

  /* Texte du document en dark mode */
  body.dark-mode p { color: #e8e8e8; }
  body.dark-mode .ref-flottante { color: #d0d0d0; border-left-color: #666; }
  body.dark-mode .ref-variante { border-left-color: #5a9ad9; }
  body.dark-mode .ref-extension { border-left-color: #5abd7a; }
  body.dark-mode .ref-rapprochement { border-left-color: #d4a060; }
  body.dark-mode .ref-croisement { border-left-color: #a060d0; }
  body.dark-mode .ref-derive { border-left-color: #d04a4a; }
  body.dark-mode .ref-voir-aussi { border-left-color: #888; }
  body.dark-mode p.non_attestee { color: #999; }
  body.dark-mode a { color: #7ab8ff; }
  body.dark-mode a:visited { color: #b89aff; }

  p.non_attestee {
    margin-left: 2em;
    font-style: italic;
    color: #888;
  }

  /* ── Breadcrumb fil d'Ariane ─────────────────────────────────────────── */
  #breadcrumb {
    position: sticky;
    top: 0;
    z-index: 150;
    background: #e4e8f4;
    border-bottom: 2px solid #9aabcc;
    display: flex;
    align-items: stretch;
    font-family: sans-serif;
    font-size: 0.84em;
    line-height: 1.6;
    min-height: 1.8em;
    box-shadow: 0 2px 4px rgba(0,0,0,.08);
  }
  #bc-text {
    flex: 1;
    padding: 5px 14px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    align-self: center;
  }
  body.dark-mode #breadcrumb {
    background: #252535;
    border-bottom-color: #4a4a6a;
    box-shadow: 0 2px 4px rgba(0,0,0,.3);
  }
  .bc-sep { color: #aaa; margin: 0 5px; user-select: none; }
  .bc-fascicule   { color: #1a1a8c; font-weight: bold; }
  .bc-sequence    { color: #1a7a1a; font-weight: bold; }
  .bc-sens        { color: #b8860b; }
  .bc-sub_sens    { color: #c06000; }
  .bc-sub_sub_sens { color: #a00000; }
  .bc-semantisme  { color: #7a6000; }
  .bc-autres_items { color: #6a0dad; }
  .bc-noms_bases, .bc-form_onomatop, .bc-termes_scitech,
  .bc-term_gram, .bc-emprunts, .bc-renvois, .bc-interjections,
  .bc-mot_isole, .bc-mots_composes, .bc-formes_composees,
  .bc-renvoi_vers, .bc-renvoi_seqinv, .bc-autres_renvois,
  .bc-inexpliques { color: #1a4878; }
  .bc-bota_zoo, .bc-habil, .bc-autres_termes,
  .bc-diverses, .bc-le_cas { color: #005848; }
  /* Dark mode */
  body.dark-mode .bc-fascicule  { color: #5a9ad9; }
  body.dark-mode .bc-sequence   { color: #5abd7a; }
  body.dark-mode .bc-sens, body.dark-mode .bc-semantisme { color: #d4a060; }
  body.dark-mode .bc-sub_sens   { color: #d4704a; }
  body.dark-mode .bc-sub_sub_sens { color: #d04a6a; }
  body.dark-mode .bc-autres_items { color: #a060d0; }
  body.dark-mode .bc-noms_bases, body.dark-mode .bc-form_onomatop,
  body.dark-mode .bc-termes_scitech, body.dark-mode .bc-term_gram,
  body.dark-mode .bc-emprunts, body.dark-mode .bc-renvois,
  body.dark-mode .bc-renvoi_vers, body.dark-mode .bc-renvoi_seqinv,
  body.dark-mode .bc-autres_renvois, body.dark-mode .bc-inexpliques,
  body.dark-mode .bc-interjections, body.dark-mode .bc-mot_isole,
  body.dark-mode .bc-mots_composes, body.dark-mode .bc-formes_composees { color: #5a9ad9; }
  body.dark-mode .bc-bota_zoo, body.dark-mode .bc-habil,
  body.dark-mode .bc-autres_termes, body.dark-mode .bc-diverses,
  body.dark-mode .bc-le_cas { color: #5abd7a; }
  /* Okabe-Ito */
  body.cb .bc-fascicule   { color: #0072B2; }
  body.cb .bc-sequence    { color: #007a58; }
  body.cb .bc-sens        { color: #1a8fc8; }
  body.cb .bc-sub_sens    { color: #b04800; }
  body.cb .bc-sub_sub_sens { color: #a04a82; }
  body.cb .bc-semantisme  { color: #c88000; }
  body.cb .bc-autres_items { color: #b8a000; }
  body.cb .bc-noms_bases, body.cb .bc-form_onomatop, body.cb .bc-termes_scitech,
  body.cb .bc-term_gram, body.cb .bc-emprunts, body.cb .bc-renvois,
  body.cb .bc-renvoi_vers, body.cb .bc-renvoi_seqinv, body.cb .bc-autres_renvois,
  body.cb .bc-inexpliques, body.cb .bc-interjections, body.cb .bc-mot_isole,
  body.cb .bc-mots_composes, body.cb .bc-formes_composees { color: #004898; }
  body.cb .bc-bota_zoo, body.cb .bc-habil, body.cb .bc-autres_termes,
  body.cb .bc-diverses, body.cb .bc-le_cas { color: #007060; }

  /* ── Page de titre (table de couverture) ────────────────────────────── */
  table td { text-align: center; }
  /* p:nth-child(1) = Auteur */
  table td p:nth-child(1) {
    font-family: 'Times New Roman', serif; font-size: 20pt;
    font-weight: normal; font-style: normal; margin: .4em 0;
  }
  /* p:nth-child(2) + (3) = Titre (deux lignes) */
  table td p:nth-child(2),
  table td p:nth-child(3) {
    font-family: 'Times New Roman', serif; font-size: 26pt;
    font-weight: bold; font-style: italic; margin: .2em 0;
  }
  /* p:nth-child(4) = Collaboration */
  table td p:nth-child(4) {
    font-family: 'Times New Roman', serif; font-size: 18pt;
    font-weight: normal; font-style: normal; margin: .4em 0;
  }
  /* p:nth-child(5) = Image — déjà bloquée par le style inline */
  /* p:nth-child(6) = Année */
  table td p:nth-child(6) {
    font-family: 'Times New Roman', serif; font-size: 16pt;
    font-weight: normal; font-style: normal; margin: .4em 0; color: #555;
  }
"""

# ── JS ────────────────────────────────────────────────────────────────────────
JS_NAV = """<script>
(function () {

  const NAV_SET = new Set([
    'fascicule', 'sequence', 'semantisme',
    'sens', 'sub_sens', 'sub_sub_sens',
    'autres_items',
    'noms_bases', 'form_onomatop', 'termes_scitech',
    'bota_zoo', 'habil', 'autres_termes', 'term_gram',
    'emprunts', 'renvois', 'renvoi_vers', 'autres_renvois',
    'inexpliques', 'diverses', 'le_cas'
  ]);

  const COL = {
    fascicule:     '#1a1a8c', sequence:      '#1a7a1a',
    semantisme:    '#7a6000', sens:          '#b8860b',
    sub_sens:      '#c06000', sub_sub_sens:  '#a00000',
    autres_items:  '#6a0dad',
    /* Enfants de autres_items — même couleur */
    noms_bases:    '#1a4878', form_onomatop: '#1a4878',
    termes_scitech:'#1a4878', term_gram:     '#1a4878',
    emprunts:      '#1a4878', renvois:       '#1a4878',
    renvoi_vers:   '#1a4878', autres_renvois:'#1a4878', inexpliques:   '#1a4878',
    /* Sous-rubriques de termes_scitech — même couleur */
    bota_zoo:      '#005848', habil:         '#005848',
    autres_termes: '#005848', diverses:      '#005848',
    le_cas:        '#005848'
  };
  /* Palette Okabe-Ito — référence scientifique pour daltoniens */
  const COL_CB = {
    /* Hiérarchie principale */
    fascicule:     '#0072B2', sequence:      '#007a58',
    semantisme:    '#c88000', sens:          '#1a8fc8',
    sub_sens:      '#b04800', sub_sub_sens:  '#a04a82',
    autres_items:  '#b8a000',
    /* Enfants de autres_items — même couleur */
    noms_bases:    '#004898', form_onomatop: '#004898',
    termes_scitech:'#004898', term_gram:     '#004898',
    emprunts:      '#004898', renvois:       '#004898',
    renvoi_vers:   '#004898', autres_renvois:'#004898', inexpliques:   '#004898',
    /* Sous-rubriques de termes_scitech — même couleur */
    bota_zoo:      '#007060', habil:         '#007060',
    autres_termes: '#007060', diverses:      '#007060',
    le_cas:        '#007060'
  };
  /* Dark mode — couleurs claires pour contraste sur fond sombre */
  const COL_DARK = {
    fascicule:     '#5a9ad9', sequence:      '#5abd7a',
    semantisme:    '#d4a060', sens:          '#d4a060',
    sub_sens:      '#d4704a', sub_sub_sens:  '#d04a6a',
    autres_items:  '#a060d0',
    noms_bases:    '#5a9ad9', form_onomatop: '#5a9ad9',
    termes_scitech:'#5a9ad9', term_gram:     '#5a9ad9',
    emprunts:      '#5a9ad9', renvois:       '#5a9ad9',
    renvoi_vers:   '#5a9ad9', autres_renvois:'#5a9ad9', inexpliques:   '#5a9ad9',
    bota_zoo:      '#5abd7a', habil:         '#5abd7a',
    autres_termes: '#5abd7a', diverses:      '#5abd7a',
    le_cas:        '#5abd7a'
  };
  let cbMode = false, darkMode = false, activeRow = null;

  function labelColor(cls) {
    if (cbMode) return COL_CB[cls] || '#555';
    if (darkMode) return COL_DARK[cls] || '#aaa';
    return COL[cls] || '#555';
  }

  function toggleDarkMode() {
    darkMode = !darkMode;
    document.body.classList.toggle('dark-mode', darkMode);
    const btn = document.getElementById('nav-dark-btn');
    btn.textContent = darkMode ? '\u2600\ufe0f Light mode' : '\U0001F319 Dark mode';
    document.querySelectorAll('.nav-lbl[data-cls]').forEach(lbl => {
      lbl.style.color = labelColor(lbl.dataset.cls);
    });
    try { localStorage.setItem('disbiac-theme', darkMode ? 'dark' : 'light'); } catch(e) {}
  }

  function toggleNav() {
    const panel = document.getElementById('nav-panel');
    const hidden = panel.classList.toggle('hidden');
    document.body.classList.toggle('nav-hidden', hidden);
    document.body.style.marginLeft = hidden ? '0' : '310px';
  }

  function expandAll() {
    document.querySelectorAll('#nav-tree ul').forEach(ul => {
      ul.style.display = 'block';
      const exp = ul.previousElementSibling &&
                  ul.previousElementSibling.querySelector('.nav-exp');
      if (exp && exp.textContent !== '•') {
        exp.textContent = '▼';
      }
    });
  }

  function collapseAll() {
    document.querySelectorAll('#nav-tree ul').forEach(ul => {
      ul.style.display = 'none';
      const exp = ul.previousElementSibling &&
                  ul.previousElementSibling.querySelector('.nav-exp');
      if (exp && exp.textContent !== '•') {
        exp.textContent = '▶';
      }
    });
    document.getElementById('nav-tree-wrap').scrollTop = 0;
  }

  function toggleCB() {
    cbMode = !cbMode;
    document.body.classList.toggle('cb', cbMode);
    const btn = document.getElementById('cb-btn');
    btn.textContent = cbMode ? '\U0001F441 Standard' : '\U0001F441 Okabe-Ito';
    document.querySelectorAll('.nav-lbl[data-cls]').forEach(lbl => {
      lbl.style.color = labelColor(lbl.dataset.cls);
    });
    try { localStorage.setItem('disbiac-theme', cbMode ? 'okabe' : 'light'); } catch(e) {}
  }

  let initialState = null;

  function saveInitialState() {
    initialState = {};
    document.querySelectorAll('#nav-tree ul').forEach((ul, idx) => {
      initialState[idx] = ul.style.display === 'block';
    });
  }

  function restoreInitialState() {
    if (!initialState) return;
    document.querySelectorAll('#nav-tree ul').forEach((ul, idx) => {
      ul.style.display = initialState[idx] ? 'block' : 'none';
      const exp = ul.previousElementSibling &&
                  ul.previousElementSibling.querySelector('.nav-exp');
      if (exp && exp.textContent !== '•') {
        exp.textContent = initialState[idx] ? '▼' : '▶';
      }
    });
    document.getElementById('nav-tree-wrap').scrollTop = 0;
  }

  function setupTreeInteractions() {
    // Apply initial colors
    document.querySelectorAll('.nav-lbl[data-cls]').forEach(lbl => {
      lbl.style.color = labelColor(lbl.dataset.cls);
    });

    // Attach expand/collapse handlers to expanders
    document.querySelectorAll('.nav-exp').forEach(exp => {
      if (exp.textContent !== '•') {
        exp.style.cursor = 'pointer';
        exp.addEventListener('click', e => {
          e.stopPropagation();
          const ul = exp.parentElement && exp.parentElement.nextElementSibling;
          if (ul && ul.tagName === 'UL') {
            const isOpen = ul.style.display === 'block';
            ul.style.display = isOpen ? 'none' : 'block';
            exp.textContent = isOpen ? '▶' : '▼';
          }
        });
      }
    });

    // Attach click handlers to rows
    document.querySelectorAll('.nav-row').forEach(row => {
      row.addEventListener('click', () => {
        const targetId = row.dataset.targetId;
        if (!targetId) return;

        const target = document.getElementById(targetId);
        if (!target) return;

        if (activeRow) activeRow.classList.remove('nav-active');
        row.classList.add('nav-active');
        activeRow = row;

        target.scrollIntoView({ behavior: 'auto', block: 'start' });
        target.classList.add('nav-highlight');
        setTimeout(() => target.classList.remove('nav-highlight'), 1500);
        // Positionner la ligne d'en-tête à 2px sous le bas du breadcrumb
        requestAnimationFrame(() => {
          const bcEl2 = document.getElementById('breadcrumb');
          const cls2 = bcGetCls(target);
          const probe2 = cls2 ? (target.querySelector(':scope > p.' + cls2 + '_header') || target) : target;
          if (bcEl2 && probe2) {
            const pTop = probe2.getBoundingClientRect().top;
            const bcBot = bcEl2.getBoundingClientRect().bottom;
            window.scrollBy(0, pTop - bcBot - 2);
          }
          updateBreadcrumb(targetId);
        });
      });
    });

    saveInitialState();
  }

  // Restaurer le thème sauvegardé (avant DOMContentLoaded pour éviter le flash)
  (function() {
    try {
      var t = localStorage.getItem('disbiac-theme');
      if (t === 'dark') {
        darkMode = true;
        document.body.classList.add('dark-mode');
        var btn = document.getElementById('nav-dark-btn');
        if (btn) btn.textContent = '\u2600\ufe0f Light mode';
      } else if (t === 'okabe') {
        cbMode = true;
        document.body.classList.add('cb');
        var btn2 = document.getElementById('cb-btn');
        if (btn2) btn2.textContent = '\U0001F441 Standard';
      }
    } catch(e) {}
  })();

  document.addEventListener('DOMContentLoaded', () => {
    /* Inline style bat tout sélecteur CSS de feuille de style : fiable pour le
       margin-left quelque soit l'ordre d'injection des <style>. */
    document.body.style.margin = '0 0 0 310px';
    setupTreeInteractions();
    buildBcIndex();
    bcOnScroll();
  });

  // Button handlers
  document.getElementById('cb-btn').addEventListener('click', toggleCB);
  document.getElementById('nav-dark-btn').addEventListener('click', toggleDarkMode);
  document.getElementById('nav-toggle').addEventListener('click', toggleNav);
  document.getElementById('nav-expand-btn').addEventListener('click', expandAll);
  document.getElementById('nav-collapse-btn').addEventListener('click', collapseAll);
  document.getElementById('nav-reset-btn').addEventListener('click', restoreInitialState);
  document.getElementById('nav-close').addEventListener('click', toggleNav);

  // ── Breadcrumb fil d'Ariane ──────────────────────────────────────────────
  const BC_CLASSES = new Set([
    'fascicule', 'sequence', 'semantisme', 'sens', 'sub_sens', 'sub_sub_sens',
    'autres_items', 'noms_bases', 'form_onomatop', 'termes_scitech',
    'bota_zoo', 'habil', 'autres_termes', 'term_gram',
    'emprunts', 'renvois', 'renvoi_vers', 'renvoi_seqinv', 'autres_renvois',
    'inexpliques', 'diverses', 'le_cas',
    'interjections', 'mot_isole', 'mots_composes', 'formes_composees'
  ]);

  let bcIndex = [];
  const bcCache = {};

  function bcGetCls(el) {
    return [...el.classList].find(c => BC_CLASSES.has(c)) || null;
  }

  function buildBcIndex() {
    bcIndex = [];
    document.querySelectorAll('div[id]').forEach(div => {
      const cls = bcGetCls(div);
      if (!cls) return;
      const probe = div.querySelector(':scope > p.' + cls + '_header') || div;
      bcIndex.push({ div, probe });
    });
    const bcEl = document.getElementById('breadcrumb');
    if (bcEl) {
      const h = Math.ceil(bcEl.getBoundingClientRect().height);
      document.documentElement.style.scrollPaddingTop = h + 'px';
    }
  }

  function bcHeader(id, cls) {
    if (bcCache[id] !== undefined) return bcCache[id];
    const el = document.getElementById(id);
    if (!el) return (bcCache[id] = id);
    const hdr = el.querySelector(':scope > p.' + cls + '_header');
    if (!hdr) return (bcCache[id] = id);
    let t = hdr.textContent.trim().replace(/\\s+/g, ' ');
    if (t.length > 55) t = t.slice(0, 54) + '\\u2026';
    return (bcCache[id] = t);
  }

  function updateBreadcrumb(leafId) {
    const bcEl = document.getElementById('bc-text');
    if (!bcEl) return;
    const parts = leafId.split('-');
    let html = '';
    for (let i = 1; i <= parts.length; i++) {
      const aid = parts.slice(0, i).join('-');
      const ael = document.getElementById(aid);
      if (!ael) continue;
      const acls = bcGetCls(ael);
      if (!acls) continue;
      const txt = bcHeader(aid, acls)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      if (html) html += '<span class="bc-sep">\\u203a</span>';
      html += '<span class="bc-item bc-' + acls + '">' + txt + '</span>';
    }
    bcEl.innerHTML = html;
  }

  let bcTimer = null;
  function bcOnScroll() {
    if (bcTimer) return;
    bcTimer = setTimeout(() => {
      bcTimer = null;
      const bcEl = document.getElementById('breadcrumb');
      const bcBottom = bcEl ? Math.ceil(bcEl.getBoundingClientRect().bottom) : 0;
      let best = null;
      for (const { div, probe } of bcIndex) {
        const probeTop = probe.getBoundingClientRect().top;
        if (probeTop < bcBottom + probe.offsetHeight) best = div;
        else break;
      }
      if (best) {
        updateBreadcrumb(best.id);
        syncNavHighlight(best.id);
      }
    }, 40);
  }

  function syncNavHighlight(targetId) {
    const row = document.querySelector('.nav-row[data-target-id="' + CSS.escape(targetId) + '"]');
    if (!row || row === activeRow) return;
    if (activeRow) activeRow.classList.remove('nav-active');
    row.classList.add('nav-active');
    activeRow = row;

    // Ouvrir les parents repliés pour que la ligne soit visible
    let parent = row.parentElement;
    while (parent) {
      if (parent.tagName === 'UL' && parent.id !== 'nav-tree') {
        parent.style.display = 'block';
        // Mettre à jour l'expandeur ▶ → ▼
        const exp = parent.previousElementSibling &&
                    parent.previousElementSibling.querySelector('.nav-exp');
        if (exp && exp.textContent === '▶') {
          exp.textContent = '▼';
        }
      }
      parent = parent.parentElement;
    }

  row.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}
  
  window.addEventListener('scroll', bcOnScroll, { passive: true });

  let resizeTimer = null;
  window.addEventListener('resize', () => {
    if (resizeTimer) return;
    resizeTimer = setTimeout(() => {
      resizeTimer = null;
      const bcEl = document.getElementById('breadcrumb');
      if (bcEl) {
        const h = Math.ceil(bcEl.getBoundingClientRect().height);
        document.documentElement.style.scrollPaddingTop = h + 'px';
      }
    }, 150);
  }, { passive: true });

})();
</script>"""


def escape_html(text):
    """Échappe le HTML."""
    return (text
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;'))


# Palette de couleurs pour la navigation (mode normal)
COL_DEFAULT = {
    'fascicule':     '#1a1a8c', 'sequence':      '#1a7a1a',
    'semantisme':    '#7a6000', 'sens':          '#b8860b',
    'sub_sens':      '#c06000', 'sub_sub_sens':  '#a00000',
    'autres_items':  '#6a0dad',
    'noms_bases':    '#1a4878', 'form_onomatop': '#1a4878',
    'termes_scitech':'#1a4878', 'term_gram':     '#1a4878',
    'emprunts':      '#1a4878', 'renvois':       '#1a4878',
    'renvoi_vers':   '#1a4878', 'autres_renvois':'#1a4878', 'inexpliques': '#1a4878',
    'bota_zoo':      '#005848', 'habil':         '#005848',
    'autres_termes': '#005848', 'diverses':      '#005848',
    'le_cas':        '#005848',
}


def get_header_text(div):
    """Extrait le texte du header d'une div."""
    p = div.find(class_=lambda x: x and x.endswith('_header'))
    if not p:
        return '(?)'
    text = p.get_text(' ', strip=True)
    text = re.sub(r'\s+', ' ', text)
    return text[:56] + '…' if len(text) > 56 else text


def nav_class(div):
    """Récupère la classe de navigation d'une div (None si hors NAV_SET)."""
    NAV_SET = {
        'fascicule', 'sequence', 'semantisme',
        'sens', 'sub_sens', 'sub_sub_sens',
        'autres_items',
        'noms_bases', 'form_onomatop', 'termes_scitech',
        'bota_zoo', 'habil', 'autres_termes', 'term_gram',
        'emprunts', 'renvois', 'renvoi_vers', 'autres_renvois',
        'inexpliques', 'diverses', 'le_cas',
    }
    for cls in div.get('class', []):
        if cls in NAV_SET:
            return cls
    return None


def build_tree_html(soup):
    """Génère l'HTML de l'arborescence de navigation."""
    html_parts = ['<ul id="nav-tree">']
    id_seq = [0]

    def build(parent, level):
        """Construit récursivement l'arborescence."""

        # Niveau 0 : ajouter l'Introduction en premier si elle existe
        if level == 0:
            intro_div = parent.find('div', class_='introduction')
            if intro_div:
                if not intro_div.get('id'):
                    intro_div['id'] = 'introduction'
                pad = 4
                html_parts.append('<li>')
                html_parts.append(
                    f'<div class="nav-row" data-target-id="introduction" style="padding-left: {pad}px;">'
                    f'<span class="nav-exp" style="min-width: 14px;">•</span>'
                    f'<span class="nav-lbl" style="font-style: italic; color: #555;">Introduction</span>'
                    f'</div>'
                )
                html_parts.append('</li>')

        for child in parent.children:
            if not hasattr(child, 'name'):
                continue

            # Sauter la div.introduction au niveau 0 (déjà ajoutée ci-dessus)
            if level == 0 and child.name == 'div':
                cls_list = child.get('class', [])
                if 'introduction' in cls_list or 'cover-info' in cls_list:
                    continue

            if child.name == 'p' and child.get('id'):
                text = child.get_text(' ', strip=True)[:56]
                pad = 4 + level * 14
                html_parts.append(
                    f'<li><div class="nav-row" data-target-id="{child.get("id")}" '
                    f'style="padding-left: {pad}px;">'
                    f'<span class="nav-exp" style="min-width: 14px;">•</span>'
                    f'<span class="nav-lbl">{escape_html(text)}</span>'
                    f'</div></li>'
                )

            elif child.name == 'div':
                cls = nav_class(child)
                if not cls:
                    build(child, level)
                    continue

                if not child.get('id'):
                    id_seq[0] += 1
                    child['id'] = f'nv{id_seq[0]}'

                text = get_header_text(child)
                target_id = child.get('id')
                pad = 4 + level * 14

                def count_nav_children(d):
                    return sum(
                        1 for c in d.children
                        if hasattr(c, 'name') and c.name == 'div' and nav_class(c)
                    )

                has_kids = count_nav_children(child) > 0
                is_expanded = level <= 1
                exp_text = ('▼' if is_expanded else '▶') if has_kids else '•'
                color = COL_DEFAULT.get(cls, '#555')
                bold = 'bold' if cls in ('fascicule', 'sequence') else 'normal'

                html_parts.append(
                    f'<li><div class="nav-row" data-target-id="{target_id}" '
                    f'style="padding-left: {pad}px;">'
                    f'<span class="nav-exp" style="min-width: 14px;">{exp_text}</span>'
                    f'<span class="nav-lbl" data-cls="{cls}" '
                    f'style="color: {color}; font-weight: {bold};">{escape_html(text)}</span>'
                    f'</div>'
                )
                if has_kids:
                    display = 'block' if is_expanded else 'none'
                    html_parts.append(f'<ul style="display: {display};">')
                    build(child, level + 1)
                    html_parts.append('</ul>')
                html_parts.append('</li>')

    doc_div = soup.find('div', class_='document')
    if doc_div:
        build(doc_div, 0)

    html_parts.append('</ul>')
    return '\n'.join(html_parts)


def inject(input_path, output_path):
    """Injecte le panneau de navigation dans le HTML."""
    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()

    soup = BeautifulSoup(content, 'html.parser')

    tree_html = build_tree_html(soup)

    nav_panel_html = f'''
<div id="nav-panel">
  <div id="nav-head">
    <span>Navigation</span>
    <button id="nav-close" style="background: none; border: none; color: #fff; cursor: pointer; font-size: 1em;">✕</button>
  </div>
  <div id="nav-toolbar">
    <div><button id="cb-btn">👁 Okabe-Ito</button><button id="nav-dark-btn">🌙 Dark mode</button></div>
    <div>
      <button id="nav-expand-btn">▼ Tout ouvrir</button>
      <button id="nav-collapse-btn">▶ Tout fermer</button>
      <button id="nav-reset-btn">🆗 Vue initiale</button>
    </div>
  </div>
  <div id="nav-tree-wrap">
    {tree_html}
  </div>
</div>
<div id="breadcrumb"><button id="nav-toggle" title="Afficher la navigation">☰</button><span id="bc-text"></span></div>
'''

    # Injecter le CSS dans le <head>
    head = soup.find('head')
    if head:
        style_tag = soup.new_tag('style')
        style_tag.string = CSS_NAV
        head.append(style_tag)

    # Injecter le panel au début du <body>
    body = soup.find('body')
    if body:
        nav_soup = BeautifulSoup(nav_panel_html, 'html.parser')
        body.insert(0, nav_soup)

    # Injecter le JavaScript à la fin du <body>
    if body:
        script_soup = BeautifulSoup(JS_NAV, 'html.parser')
        body.append(script_soup)

    # str() préserve les nœuds texte inline (contrairement à prettify() qui casse
    # le mécanisme fn-word-wrap des tooltips de notes)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(str(soup))

    print(f'✓ Panneau de navigation injecté → {output_path}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print('Usage : python3 scripts/05_00_nav.py <input_04.html> <output_05.html>')
        sys.exit(1)
    inject(sys.argv[1], sys.argv[2])
