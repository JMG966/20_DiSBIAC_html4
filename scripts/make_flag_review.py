#!/usr/bin/env python3
"""
make_flag_review.py — Revue interactive de flag.csv

Génère docs/flag_review.html avec les entrées à traiter manuellement,
démarre un serveur HTTP, ouvre le navigateur, attend les décisions via POST,
puis les écrit dans corrections.csv.

Peut être appelé depuis 00_pipeline_A.py ou lancé seul.
"""
from __future__ import annotations
import csv, json, re, sys, threading, webbrowser
import http.server, socketserver, socket, subprocess
from pathlib import Path

ROOT       = Path(__file__).resolve().parent.parent
FLAG_CSV   = ROOT / 'travail' / 'manuels' / 'flag.csv'
CORR_CSV   = ROOT / 'travail' / 'manuels' / 'corrections.csv'
OUT_HTML   = ROOT / 'docs' / 'flag_review.html'
PORT       = 7655   # port distinct de la réconciliation (7654)

FIELDNAMES = [
    'id', 'mot_ar', 'mot_ar_norm', 'quad_struct', 'racine_ar', 'alif_pos',
    'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
    'racine_decidee', 'type_forme', 'notes',
]


def _latest_04() -> Path:
    candidates = sorted((ROOT / 'docs').glob('*_04.html'), key=lambda p: p.stat().st_mtime)
    if not candidates:
        raise FileNotFoundError('Aucun fichier *_04.html trouvé dans docs/')
    return candidates[-1]


def load_flag() -> list[dict]:
    if not FLAG_CSV.exists():
        return []
    with open(FLAG_CSV, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def load_corrections() -> dict[str, dict]:
    if not CORR_CSV.exists():
        return {}
    with open(CORR_CSV, encoding='utf-8', newline='') as f:
        return {r['id']: r for r in csv.DictReader(f)}


def _index_html(html04: Path, ids: set[str]) -> dict[str, str]:
    """Extrait le HTML brut des div.lexical_entry pour les IDs demandés."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html04.read_text(encoding='utf-8'), 'html.parser')
    index = {}
    for el in soup.find_all('div', class_='lexical_entry'):
        eid = el.get('id', '')
        if eid in ids:
            index[eid] = str(el)
    return index


def generate_html(entries: list[dict], html_index: dict[str, str]) -> str:
    data = []
    for r in entries:
        eid = r.get('id', '')
        data.append({
            'id':           eid,
            'mot_ar':       r.get('mot_ar', ''),
            'translit':     r.get('translit', ''),
            'translit_norm':r.get('translit_norm', ''),
            'type_forme':   r.get('type_forme', ''),
            'alif_pos':     r.get('alif_pos', ''),
            'lexical_entry':r.get('lexical_entry', ''),
            'html':         html_index.get(eid, ''),
            'racine_decidee': r.get('racine_decidee', ''),
            'notes':        r.get('notes', ''),
        })
    data_json = json.dumps(data, ensure_ascii=False, indent=2)
    return _TEMPLATE.replace('__DATA_JSON__', data_json)


def main() -> None:
    entries = load_flag()
    if not entries:
        print('  flag.csv vide ou absent — rien à faire.')
        return

    print(f'  {len(entries)} entrées dans flag.csv')
    html04 = _latest_04()
    print(f'  Lecture de {html04.name} pour indexer les articles …')
    ids = {r.get('id', '') for r in entries}
    html_index = _index_html(html04, ids)

    html_out = generate_html(entries, html_index)
    OUT_HTML.write_text(html_out, encoding='utf-8')
    print(f'✔ Généré : {OUT_HTML}')

    _serve_and_apply(entries)


def _serve_and_apply(entries: list[dict]) -> None:
    done   = threading.Event()
    result = {}

    # Tuer tout processus occupant ce port
    with socket.socket() as s:
        if s.connect_ex(('localhost', PORT)) == 0:
            subprocess.run(f'lsof -ti tcp:{PORT} | xargs kill -9',
                           shell=True, capture_output=True)

    DOC_DIR = OUT_HTML.parent

    class _Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(DOC_DIR), **kw)

        def log_message(self, *a):
            pass

        def do_POST(self):
            if self.path == '/submit_decisions':
                length = int(self.headers.get('Content-Length', 0))
                body   = self.rfile.read(length)
                try:
                    result['decisions'] = json.loads(body)
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(b'{"ok": true}')
                    done.set()
                except Exception as e:
                    self.send_response(500)
                    self.end_headers()
                    self.wfile.write(str(e).encode())
            else:
                self.send_response(404)
                self.end_headers()

        def do_OPTIONS(self):
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()

    httpd = socketserver.TCPServer(('', PORT), _Handler)
    httpd.allow_reuse_address = True
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()

    url = f'http://localhost:{PORT}/flag_review.html'
    webbrowser.open(url)
    print(f'  Page ouverte : {url}')
    print(f'  Saisissez les racines et cliquez "✔ Envoyer les décisions".')

    try:
        done.wait()
    except KeyboardInterrupt:
        print('\n  Annulé.')
        httpd.shutdown()
        return

    httpd.shutdown()
    _apply(result['decisions'], entries)


def _apply(decisions: dict, entries: list[dict]) -> None:
    """Écrit les décisions validées dans corrections.csv."""
    corrections = load_corrections()
    stats = {'ajout': 0, 'mise_a_jour': 0, 'ignores': 0}

    # Index des entrées flag par id
    flag_by_id = {r['id']: r for r in entries}

    for eid, dec in decisions.items():
        racine = (dec.get('racine_decidee') or '').strip()
        type_f = (dec.get('type_forme') or '').strip()
        notes  = (dec.get('notes') or '').strip()

        if not racine and not type_f:
            stats['ignores'] += 1
            continue

        if eid in corrections:
            corrections[eid]['racine_decidee'] = racine
            corrections[eid]['type_forme']     = type_f
            corrections[eid]['notes']          = notes
            stats['mise_a_jour'] += 1
            print(f'  ✏  mis à jour : {eid}  √{racine}')
        else:
            base = flag_by_id.get(eid, {})
            row  = {k: base.get(k, '') for k in FIELDNAMES}
            row['id']             = eid
            row['racine_decidee'] = racine
            row['type_forme']     = type_f
            row['notes']          = notes
            corrections[eid]      = row
            stats['ajout'] += 1
            print(f'  ➕ ajouté    : {eid}  √{racine}')

    # Déterminer les colonnes
    has_orphelin = any('orphelin' in r for r in corrections.values())
    fieldnames   = FIELDNAMES + (['orphelin'] if has_orphelin else [])

    with open(CORR_CSV, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_ALL, extrasaction='ignore')
        w.writeheader()
        for row in corrections.values():
            w.writerow(row)

    print()
    print('═' * 50)
    print(f'  Ajouts       : {stats["ajout"]}')
    print(f'  Mises à jour : {stats["mise_a_jour"]}')
    print(f'  Ignorés      : {stats["ignores"]}')
    print(f'  corrections.csv final : {len(corrections)} entrées')
    print('═' * 50)
    print('✔ corrections.csv mis à jour.')


# ── Template HTML ─────────────────────────────────────────────────────────────
_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8"/>
<title>Saisie manuelle — flag.csv</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;font-family:'Segoe UI',Arial,sans-serif;font-size:16px;background:#f4f4f8;color:#222}
#topbar{background:#3a4a8a;color:#fff;padding:8px 20px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
#topbar h1{font-size:1.1em;font-weight:600}
#progress-wrap{display:flex;align-items:center;gap:10px;margin-left:auto}
#progress-bar{width:240px;height:12px;background:#ffffff30;border-radius:6px;overflow:hidden}
#progress-fill{height:100%;background:#6aff8a;border-radius:6px;transition:width .3s}
#progress-label{font-size:.92em;white-space:nowrap}
#btn-submit{padding:7px 22px;border:2px solid #4aaa6a;border-radius:5px;background:transparent;
  color:#b0ffcc;font-size:.95em;font-weight:600;cursor:pointer;transition:background .12s}
#btn-submit:hover{background:#1a4a2a}
#btn-submit:disabled{opacity:.4;cursor:default}
#app{display:grid;grid-template-rows:auto 1fr;height:100vh}
#main{display:grid;grid-template-columns:520px 1fr;overflow:hidden}
#panel-list{overflow-y:auto;border-right:2px solid #c8cce8;background:#fff}
#filter-bar{position:sticky;top:0;background:#eef0fa;padding:8px 10px;border-bottom:1px solid #d0d4ee;
  display:flex;gap:8px;flex-wrap:wrap;z-index:10}
#filter-bar input{flex:1;padding:6px 9px;border:1px solid #b8c0e0;border-radius:4px;font-size:.9em;font-family:inherit;background:#fff}
#list-table{width:100%;border-collapse:collapse}
#list-table th{position:sticky;top:44px;background:#e4e8f8;padding:7px 11px;font-size:.85em;
  text-align:left;border-bottom:1px solid #c8cce8;z-index:9}
#list-table td{padding:7px 11px;border-bottom:1px solid #eef0fa;vertical-align:middle;cursor:pointer}
#list-table tr:hover td{background:#f0f2fc}
#list-table tr.selected td{background:#dce4fc;border-left:4px solid #4060cc}
#list-table tr.done td{opacity:.6}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:middle}
.dot-todo{background:#ccc}.dot-done{background:#27ae60}.dot-wip{background:#f5a623}
.ar{font-family:'Scheherazade New','Traditional Arabic',serif;font-size:1.45em;direction:rtl}
#panel-form{overflow-y:auto;padding:20px 28px;background:#fafafa}
#form-empty{color:#888;font-size:1.05em;text-align:center;margin-top:100px}
#form-body{display:none;max-width:780px}
#mot-header{display:flex;align-items:baseline;gap:18px;margin-bottom:14px;
  padding-bottom:14px;border-bottom:2px solid #d0d4ee}
#mot-ar-big{font-family:'Scheherazade New','Traditional Arabic',serif;font-size:3.4em;direction:rtl;color:#1a1a6c}
#mot-translit{font-size:1.4em;color:#444;font-style:italic}
#mot-id{font-size:.85em;color:#888;margin-left:auto;font-family:monospace}
#lex-box{background:#fff;border:1px solid #d4d6e8;border-radius:6px;padding:14px 18px;
  margin-bottom:18px;font-size:.93em;line-height:1.85;max-height:260px;overflow-y:auto;color:#333}
#lex-box .lexical_entry{margin:0}
.field-group{margin-bottom:16px}
.field-group label{display:block;font-size:.84em;color:#555;text-transform:uppercase;
  letter-spacing:.05em;margin-bottom:5px}
.field-group input[type=text]{width:100%;padding:10px 13px;border:2px solid #c8cce8;border-radius:5px;
  font-size:1.1em;font-family:'Courier New',monospace;background:#fff;transition:border-color .15s}
.field-group input[type=text]:focus{outline:none;border-color:#6878cc}
.field-group select{width:100%;padding:10px 11px;border:2px solid #c8cce8;border-radius:5px;
  font-size:.98em;font-family:inherit;background:#fff}
.field-group textarea{width:100%;padding:10px 13px;border:2px solid #c8cce8;border-radius:5px;
  font-size:.95em;font-family:inherit;resize:vertical;min-height:68px}
#vkbd-section label{display:block;font-size:.84em;color:#555;text-transform:uppercase;
  letter-spacing:.05em;margin-bottom:8px}
#vkbd{display:flex;flex-wrap:wrap;gap:5px;margin-bottom:18px}
.vk{padding:6px 12px;border:1px solid #b8c0e0;border-radius:5px;background:#fff;cursor:pointer;
  font-size:1em;font-family:'Courier New',monospace;min-width:40px;text-align:center;transition:background .1s}
.vk:hover{background:#e0e4fc;border-color:#7080cc}
.vk-sep{width:100%;height:0;border-top:1px solid #e0e4ee;margin:3px 0}
#action-row{display:flex;gap:11px;margin-top:6px}
.btn{padding:10px 24px;border:none;border-radius:5px;cursor:pointer;font-size:1em;
  font-family:inherit;font-weight:600;transition:background .15s}
.btn-valid{background:#27ae60;color:#fff}.btn-valid:hover{background:#1e8a4a}
#status-bar{position:sticky;bottom:0;background:#eef0fa;border-top:1px solid #c8cce8;
  padding:8px 20px;font-size:.88em;color:#555;min-height:34px}
</style>
</head>
<body>
<div id="app">
<div id="topbar">
  <h1>✏️ Saisie manuelle — flag.csv</h1>
  <div id="progress-wrap">
    <div id="progress-bar"><div id="progress-fill" style="width:0%"></div></div>
    <span id="progress-label"></span>
  </div>
  <button id="btn-submit" disabled onclick="submitDecisions()">✔ Envoyer les décisions</button>
</div>
<div id="main">
  <div id="panel-list">
    <div id="filter-bar">
      <input id="filter-search" type="text" placeholder="Rechercher…" oninput="applyFilter()"/>
    </div>
    <table id="list-table">
      <thead><tr>
        <th></th><th>Mot arabe</th><th>Translit.</th><th>Racine saisie</th>
      </tr></thead>
      <tbody id="list-body"></tbody>
    </table>
  </div>
  <div id="panel-form">
    <div id="form-empty">← Cliquez sur une ligne pour saisir</div>
    <div id="form-body">
      <div id="mot-header">
        <span id="mot-ar-big"></span>
        <span id="mot-translit"></span>
        <span id="mot-id"></span>
      </div>
      <div id="lex-box"></div>
      <div class="field-group">
        <label>Racine décidée</label>
        <input type="text" id="inp-racine" placeholder="saisir ou cliquer clavier…" autocomplete="off" spellcheck="false"/>
      </div>
      <div id="vkbd-section">
        <label>Clavier translittération</label>
        <div id="vkbd"></div>
      </div>
      <div class="field-group">
        <label>Type de forme</label>
        <select id="inp-type">
          <option value="">— choisir —</option>
          <option value="bilitere">Bilitère</option>
          <option value="trilitere">Trilitère</option>
          <option value="quadrilitere">Quadrilitère</option>
          <option value="quinquilitere">Quinquilitère</option>
          <option value="emprunt">Emprunt</option>
          <option value="onomatopee">Onomatopée</option>
          <option value="a_ignorer">À ignorer</option>
        </select>
      </div>
      <div class="field-group">
        <label>Notes</label>
        <textarea id="inp-notes" placeholder="Observations, doutes, renvois…"></textarea>
      </div>
      <div id="action-row">
        <button class="btn btn-valid" onclick="saveAndNext()">✓ Valider &amp; suivant</button>
      </div>
    </div>
  </div>
</div>
</div>
<div id="status-bar"></div>

<script>
const DATA = __DATA_JSON__;
let STATE = {};
let currentId = null;
let filteredIds = DATA.map(r => r.id);

// Clavier virtuel
const VKEYS = [
  ['ʾ','b','t','ṯ','ǧ','ḥ','ḫ','d','ḏ','r','z','s','š','ṣ','ḍ','ṭ','ẓ','ʿ','ġ','f','q','k','l','m','n','h','w','y'],
  ['ẗ','ā','ī','ū'],
];
(function buildVKbd() {
  const el = document.getElementById('vkbd');
  VKEYS.forEach((row, ri) => {
    if (ri > 0) { const s = document.createElement('div'); s.className='vk-sep'; el.appendChild(s); }
    row.forEach(ch => {
      const b = document.createElement('button'); b.className='vk'; b.textContent=ch;
      b.addEventListener('mousedown', e => { e.preventDefault(); vkInsert(ch); });
      el.appendChild(b);
    });
  });
})();
function vkInsert(ch) {
  const inp = document.getElementById('inp-racine'); inp.focus();
  const s=inp.selectionStart, e=inp.selectionEnd, v=inp.value;
  inp.value = v.slice(0,s)+ch+v.slice(e); inp.selectionStart=inp.selectionEnd=s+ch.length;
}

function getS(id) { return STATE[id] || {racine_decidee:'',type_forme:'',notes:'',done:false}; }

function updateProgress() {
  const total = DATA.length;
  const done  = Object.values(STATE).filter(s => s.done).length;
  const pct   = total ? Math.round(done/total*100) : 0;
  document.getElementById('progress-fill').style.width = pct+'%';
  document.getElementById('progress-label').textContent = done+' / '+total+' validés';
  document.getElementById('btn-submit').disabled = done === 0;
}

function renderList() {
  const tbody = document.getElementById('list-body'); tbody.innerHTML = '';
  filteredIds.forEach(id => {
    const r = DATA.find(x => x.id===id); if (!r) return;
    const s = getS(id);
    const tr = document.createElement('tr');
    if (id === currentId) tr.classList.add('selected');
    if (s.done) tr.classList.add('done');
    const dot = s.done ? 'dot-done' : s.racine_decidee ? 'dot-wip' : 'dot-todo';
    tr.innerHTML = `
      <td><span class="dot ${dot}"></span></td>
      <td class="ar">${r.mot_ar}</td>
      <td style="font-family:monospace;font-size:.88em">${r.translit}</td>
      <td style="font-family:monospace;font-size:.88em;color:#1a7a1a">${s.racine_decidee||''}</td>`;
    tr.addEventListener('click', () => selectRow(id));
    tbody.appendChild(tr);
  });
  updateProgress();
}

function applyFilter() {
  const q = document.getElementById('filter-search').value.toLowerCase();
  filteredIds = DATA
    .filter(r => !q || r.mot_ar.includes(q) || r.translit.toLowerCase().includes(q)
               || r.lexical_entry.toLowerCase().includes(q))
    .map(r => r.id);
  renderList();
}

function selectRow(id) {
  currentId = id;
  const r = DATA.find(x => x.id===id);
  const s = getS(id);
  document.getElementById('form-empty').style.display = 'none';
  document.getElementById('form-body').style.display  = 'block';
  document.getElementById('mot-ar-big').textContent   = r.mot_ar;
  document.getElementById('mot-translit').textContent = r.translit;
  document.getElementById('mot-id').textContent       = r.id;
  const lb = document.getElementById('lex-box');
  lb.innerHTML = r.html || `<span style="color:#999;font-style:italic">${r.lexical_entry}</span>`;
  document.getElementById('inp-racine').value = s.racine_decidee || r.racine_decidee || '';
  document.getElementById('inp-type').value   = s.type_forme || r.type_forme || '';
  document.getElementById('inp-notes').value  = s.notes || r.notes || '';
  renderList();
  document.querySelector('#list-body tr.selected')?.scrollIntoView({block:'nearest'});
  document.getElementById('inp-racine').focus();
}

function readForm() {
  return {
    racine_decidee: document.getElementById('inp-racine').value.trim(),
    type_forme:     document.getElementById('inp-type').value,
    notes:          document.getElementById('inp-notes').value.trim(),
  };
}

function saveCurrent(markDone=false) {
  if (!currentId) return;
  const f = readForm();
  STATE[currentId] = {...f, done: markDone || !!f.racine_decidee};
  renderList();
}

function saveAndNext() {
  saveCurrent(true);
  const idx = filteredIds.indexOf(currentId);
  const nxt = filteredIds[idx+1];
  if (nxt) selectRow(nxt);
  else setStatus('✓ Dernière entrée atteinte');
}

function setStatus(msg) {
  const el = document.getElementById('status-bar'); el.textContent = msg;
  setTimeout(() => { if (el.textContent===msg) el.textContent=''; }, 3500);
}

document.addEventListener('keydown', e => {
  if ((e.ctrlKey||e.metaKey) && e.key==='Enter') { e.preventDefault(); saveAndNext(); }
});

function submitDecisions() {
  saveCurrent(false);  // sauvegarder la saisie en cours
  const payload = {};
  for (const [id, s] of Object.entries(STATE)) {
    if (s.racine_decidee || s.type_forme) {
      payload[id] = {racine_decidee: s.racine_decidee, type_forme: s.type_forme, notes: s.notes};
    }
  }
  if (!Object.keys(payload).length) { setStatus('⚠ Aucune décision à envoyer'); return; }
  const btn = document.getElementById('btn-submit');
  btn.disabled = true; btn.textContent = '⏳ Envoi…';
  fetch('/submit_decisions', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload)
  })
  .then(r => r.json())
  .then(() => {
    document.body.innerHTML = `
      <div style="text-align:center;padding:4rem;font-family:Georgia,serif;background:#f4f4f8;min-height:100vh">
        <div style="font-size:4rem">✔</div>
        <h1 style="color:#27ae60;margin:.5rem 0">Décisions enregistrées</h1>
        <p style="font-size:1.05rem;color:#555">Le pipeline continue automatiquement.</p>
        <p style="font-size:.9rem;color:#aaa;margin-top:2rem">Vous pouvez fermer cet onglet.</p>
      </div>`;
  })
  .catch(err => {
    btn.disabled=false; btn.textContent='✔ Envoyer les décisions';
    alert('Erreur : '+err);
  });
}

// Init
renderList();
if (DATA.length > 0) selectRow(DATA[0].id);
</script>
</body>
</html>
"""

if __name__ == '__main__':
    main()
