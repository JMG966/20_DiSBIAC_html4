#!/usr/bin/env python3
"""
10_merge.py — Corpus DiSBIAC + filtre fusionnés en un seul HTML autonome.

Le filtre (08_filter_by_radical.html) est embarqué dans un panneau latéral
via une iframe (blob URL).  Aucun fichier externe, aucun window.open() :
fonctionne sur Chrome/Windows en double-cliquant depuis le Bureau (file://).

Architecture
────────────
  corpus (*_05.html)
    └─ widget injecté par 09_postpipeline.py  →  retiré
    └─ nouveau panneau (10_merge.py)
         • <script> var _dfpB64 = "...";  (filtre encodé base64)
         • panneau CSS + HTML (div#dfp-panel, iframe#dfp-iframe)
         • JS : décode b64 → Blob → URL → iframe.src
                corpus → iframe : postMessage({action:'filter', letter:'ع'})
                iframe → corpus : liens target="_parent" href="#id"

Usage  : python scripts/10_merge.py
Sortie : docs/20260325_DiSBIAC_merged.html
"""
from __future__ import annotations

import base64
import mimetypes
import re
import subprocess
import sys
from pathlib import Path

# ── Import du patch "Racine unique" ───────────────────────────────────────────
# On l'importe ici pour l'appliquer dans le pipeline, directement sur le HTML
# du filtre iframe avant encodage base64. Ainsi un seul script suffit.
sys.path.insert(0, str(Path(__file__).parent))
from _patch_racine_unique import patch as _patch_racine_unique

_SCRIPT_DIR = Path(__file__).parent
_ROOT       = _SCRIPT_DIR.parent
_DOCS       = _ROOT / "docs"

_OLD_MARKER   = "<!-- FILTER-WIDGET-INJECTED -->"   # widget de 08/09
_RIBBON_START = "<!-- FILTER-RIBBON-START -->"       # ruban (injecté après <body>)
_RIBBON_END   = "<!-- FILTER-RIBBON-END -->"
_PANEL_START  = "<!-- FILTER-PANEL-START -->"        # JS/b64 (injecté avant </body>)
_PANEL_END    = "<!-- FILTER-PANEL-END -->"


# ── Sources ────────────────────────────────────────────────────────────────────

def _find_corpus() -> Path:
    candidates = sorted(_DOCS.glob("*_05.html"), key=lambda p: p.stat().st_mtime)
    if not candidates:
        sys.exit("Erreur : aucun *_05.html dans docs/")
    return candidates[-1]


def _build_filter_if_needed(corpus_path: Path) -> Path:
    """
    Génère docs/08_filter_by_radical.html si absent ou plus ancien que le corpus.
    Appelle directement scripts/08_filter_by_radical.py --build-index.
    """
    out = _DOCS / "08_filter_by_radical.html"
    script = _SCRIPT_DIR / "08_filter_by_radical.py"
    if (out.exists()
            and out.stat().st_mtime >= corpus_path.stat().st_mtime
            and out.stat().st_mtime >= script.stat().st_mtime):
        print("[INFO] Filtre à jour, réutilisation.", file=sys.stderr)
        return out
    action = "Génération" if not out.exists() else "Filtre périmé — régénération"
    print(f"[INFO] {action} du filtre (08_filter_by_radical.py)…", file=sys.stderr)
    cmd = [
        sys.executable,
        str(_SCRIPT_DIR / "08_filter_by_radical.py"),
        "--build-index",
        str(corpus_path),
    ]
    proc = subprocess.run(cmd)   # sortie en direct dans le terminal
    if proc.returncode != 0:
        sys.exit("Erreur lors de la génération du filtre.")
    if not out.exists():
        sys.exit("Erreur : 08_filter_by_radical.html non produit.")
    return out


# ── Adapter le filtre pour l'iframe ────────────────────────────────────────────

def _prep_filter(html: str) -> str:
    """
    Modifications minimales du filtre pour fonctionner dans l'iframe embarquée.

    1. Vider le <title> pour éviter qu'il n'écrase le titre de la page parente.
    2. CORPUS = ""  →  les liens deviennent href="#id" (même document parent).
    3. target="disbiac_window"  →  target="_parent".
    4. Supprimer les assignations directes à document.title.
    5. Bloquer history.replaceState et rendre document.title non modifiable.
    6. Injecter un listener postMessage (reçoit les commandes du corpus parent).
    7. Supprimer les tentatives d'accès au titre via parent/top.
    """
    # 1. Vider le <title> pour qu'il n'écrase pas le titre de la page parente
    html = re.sub(r'<title>[^<]*</title>', '<title></title>', html)

    # 2. Corpus
    html = re.sub(r'const CORPUS\s*=\s*"[^"]*";', 'const CORPUS = "";', html)

    # 3. Target
    html = html.replace('target="disbiac_window"', 'target="_parent"')

    # 4. Supprimer toutes les assignations document.title (l'iframe ne doit
    #    pas toucher au titre de la page parente)
    html = re.sub(r'document\.title\s*=\s*[^;]+;', '/* document.title supprimé */', html)

    # 5. Bloquer history.replaceState et rendre le titre de l'iframe non modifiable
    title_block = (
        '<script>'
        'if(typeof history!=="undefined")history.replaceState=function(){};\n'
        'Object.defineProperty(document,"title",{set:function(){},get:function(){return""}});\n'
        '/* Patch insertAdjacentHTML pour bloquer la création d\'une balise <title> */\n'
        'var _origInsertAdjacentHTML=Element.prototype.insertAdjacentHTML;\n'
        'Element.prototype.insertAdjacentHTML=function(pos,text){\n'
        '  if(text.indexOf("<title")!==-1)return;\n'
        '  _origInsertAdjacentHTML.call(this,pos,text);\n'
        '};\n'
        '</script>'
    )
    html = html.replace('<head>', '<head>\n' + title_block, 1)

    # 6. Listener postMessage injecté juste avant const ENTRIES
    overrides = (
        '\n/* ── 10_merge.py : overrides mode embarqué ────────────────────── */\n'
        '/* Commandes postMessage depuis le corpus parent */\n'
        'window.addEventListener("message",function(ev){\n'
        '  if(!ev||!ev.data)return;\n'
        '  var d=ev.data;\n'
        '  if(d.action==="filter"&&d.letter){\n'
        '    doFilter(d.letter);\n'
        '  }else if(d.action==="filterBig"&&d.l1&&d.l2){\n'
        '    bigL1=normHamza(d.l1);bigL2=normHamza(d.l2);\n'
        '    bigActiveSlot="l1";_updateSlotUI();\n'
        '    document.querySelectorAll(".kb-btn").forEach(function(b){\n'
        '      b.classList.toggle("active", b.dataset.letter===bigL1);\n'
        '      b.classList.toggle("active2",b.dataset.letter===bigL2);\n'
        '    });\n'
        '    doFilterBigram();\n'
        '  }else if(d.action==="setContent"){\n'
        '    var hc=document.getElementById("help-content");\n'
        '    if(hc&&d.help!==undefined)hc.innerHTML=d.help;\n'
        '    var ac=document.getElementById("about-content");\n'
        '    if(ac&&d.about!==undefined)ac.innerHTML=d.about;\n'
        '    var mt=document.getElementById("main-title");\n'
        '    if(mt&&d.title)mt.textContent=d.title;\n'
        '  }else if(d.action==="getContent"){\n'
        '    var hc=document.getElementById("help-content");\n'
        '    var ac=document.getElementById("about-content");\n'
        '    window.parent.postMessage({action:"saveContent",help:hc?hc.innerHTML:"",about:ac?ac.innerHTML:""},"*");\n'
        '  }else if(d.action==="switchTab"){\n'
        '    var _ti={rad:0,filter:0,bigram:1,big:1,help:2,about:3};\n'
        '    var tabs=document.querySelectorAll("#rib-tabbar .rib-tab, #rib-tabbar button");\n'
        '    var idx=(_ti[d.tab]!==undefined)?_ti[d.tab]:0;\n'
        '    if(tabs[idx])tabs[idx].click();\n'
        '  }\n'
        '});\n'
        '/* ── fin overrides ─────────────────────────────────────────────── */\n'
    )
    html = html.replace('\nconst ENTRIES', overrides + '\nconst ENTRIES', 1)

    # 7. Supprimer aussi les tentatives d'accès au titre du parent
    html = re.sub(r'(?:parent|top)\.document\.title\s*=\s*[^;]+;', '/* title parent bloqué */', html)

    # 8. Supprimer la barre de titre interne (id="main-title") et neutraliser
    #    les appels JS qui la manipulent pour éviter des erreurs.
    html = re.sub(
        r'<span[^>]*id="main-title"[^>]*>[^<]*</span>',
        '<!-- main-title retiré -->',
        html
    )
    # Neutralise les mises à jour de main-title pour éviter des erreurs JS
    html = re.sub(
        r"document\.getElementById\('main-title'\)\.innerHTML\s*=\s*[^;]+;",
        "/* main-title neutralisé */",
        html
    )
    return html


# ── Panneau latéral (CSS + HTML + JS) ─────────────────────────────────────────

_RIBBON_HTML = """\
<!-- FILTER-RIBBON-START -->
<style>
/* ══ Menubar macOS ══════════════════════════════════════════════════════════ */
#corpus-ribbon {
  position:fixed; top:0; left:0; right:0; height:28px;
  background:rgba(230,230,235,.93);
  backdrop-filter:saturate(180%) blur(20px);
  -webkit-backdrop-filter:saturate(180%) blur(20px);
  display:flex; align-items:center;
  z-index:9200;
  border-bottom:1px solid rgba(0,0,0,.13);
  font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Helvetica Neue',Arial,sans-serif;
  font-size:13px; user-select:none; gap:0;
}
/* ── Icône app ──────────────────────────────────────────────────────────── */
#rib-icon { display:flex; align-items:center; padding:0 6px 0 8px; flex-shrink:0; cursor:default; }
#rib-icon svg { width:15px; height:15px; display:block; }
/* ── Titre et items de menu ─────────────────────────────────────────────── */
#rib-title {
  font-size:13px; font-weight:700; letter-spacing:-.2px;
  color:#1d1d1f; padding:0 10px; cursor:pointer; flex-shrink:0;
}
#corpus-ribbon .rtab {
  height:100%; padding:0 10px;
  display:flex; align-items:center;
  cursor:pointer; white-space:nowrap;
  font-size:13px; color:#1d1d1f; font-weight:400;
  transition:background .08s;
}
#corpus-ribbon .rtab:hover  { background:rgba(0,0,0,.08); }
#corpus-ribbon .rtab.active { background:rgba(0,0,140,.12); font-weight:500; }

/* ── Neutraliser les styles div[class] du corpus sur nos éléments ────────── */
#corpus-ribbon .rtab {
  margin:0 !important; border-left:none !important;
}
#corpus-ribbon #rib-icon {
  margin:0 !important; border-left:none !important; padding:0 6px 0 8px !important;
}

/* ── Dark mode ──────────────────────────────────────────────────────────── */
@media (prefers-color-scheme: dark) {
  #corpus-ribbon {
    background:rgba(30,30,32,.93);
    border-bottom-color:rgba(255,255,255,.1);
  }
  #rib-title { color:#f5f5f7; }
  #corpus-ribbon .rtab { color:#f5f5f7; }
  #corpus-ribbon .rtab:hover  { background:rgba(255,255,255,.1); }
  #corpus-ribbon .rtab.active { background:rgba(100,100,255,.18); }
  #rib-save { color:#f5f5f7; }
}

/* ── Éléments existants du corpus décalés sous la menubar ───────────────── */
body        { padding-top:34px !important; }
[id]        { scroll-margin-top:44px; }
#nav-panel  { top:28px !important; height:calc(100vh - 28px) !important; }
#breadcrumb { top:28px !important; }

/* ══ Popup sélection ════════════════════════════════════════════════════════ */
#dfp-sel-popup {
  position:fixed; z-index:9250;
  background:rgba(30,30,32,.88);
  backdrop-filter:blur(12px); -webkit-backdrop-filter:blur(12px);
  color:#f5f5f7; border-radius:18px; padding:5px 14px;
  font-size:12.5px; font-weight:500; display:none; cursor:pointer;
  font-family:-apple-system,BlinkMacSystemFont,'Helvetica Neue',Arial,sans-serif;
  box-shadow:0 4px 18px rgba(0,0,0,.22), 0 0 0 .5px rgba(255,255,255,.06);
}
#dfp-sel-popup:hover { background:rgba(44,44,46,.9); }

/* ══ Frames indépendantes ═══════════════════════════════════════════════════ */
.dfp-frm {
  position:fixed; top:28px; left:0; right:0; bottom:0;
  width:100%; height:calc(100vh - 28px);
  background:#fff; z-index:9100;
  display:none; flex-direction:column;
  margin:0 !important; padding:0 !important; border:none !important;
}
.dfp-frm.dfp-open { display:flex; }
.dfp-frm iframe   { flex:1; border:none; width:100%; display:block; }
</style>

<div id="corpus-ribbon">
  <div id="rib-icon"><svg viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="2" y="1" width="9" height="12" rx="1.2" fill="#4a90d9"/>
    <rect x="3.5" y="3" width="6" height="1" rx=".4" fill="white"/>
    <rect x="3.5" y="5.2" width="6" height="1" rx=".4" fill="white"/>
    <rect x="3.5" y="7.4" width="4" height="1" rx=".4" fill="white"/>
    <rect x="7" y="10" width="7" height="4" rx="1" fill="#e8e8ed" stroke="#bbb" stroke-width=".5"/>
    <path d="M9 11.5 L12 13 L9 14.5" fill="#aaa"/>
  </svg></div>
  <span id="rib-title" onclick="_cRib('corpus')">DiSBIAC</span>
  <div class="rtab" id="rtab-filter"  onclick="_cRib('filter')">Radicale</div>
  <div class="rtab" id="rtab-bigram"  onclick="_cRib('bigram')">Digramme</div>
  <div class="rtab" id="rtab-aide"    onclick="_cRib('aide')">Aide</div>
  <div class="rtab" id="rtab-apropos" onclick="_cRib('apropos')">\u00c0 propos</div>
</div>

<div id="dfp-frm-filter"  class="dfp-frm"><iframe id="dfp-ifr-filter"></iframe></div>
<div id="dfp-frm-bigram"  class="dfp-frm"><iframe id="dfp-ifr-bigram"></iframe></div>
<div id="dfp-frm-aide"    class="dfp-frm"><iframe id="dfp-ifr-aide"></iframe></div>
<div id="dfp-frm-apropos" class="dfp-frm"><iframe id="dfp-ifr-apropos"></iframe></div>

<div id="dfp-sel-popup"></div>
<!-- FILTER-RIBBON-END -->"""

_PANEL_JS = """\
<!-- FILTER-PANEL-START -->
<script>
(function(){
  /* ── Helpers unicode ─────────────────────────────────────────────────── */
  var AR  =/[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]/;
  var DIAC=/[\u064B-\u065F\u0610-\u061A\u06D6-\u06DC\u06DF-\u06E4\u06E7\u06E8\u06EA-\u06ED]/g;
  var HM={'\u0623':'\u0621','\u0625':'\u0621','\u0622':'\u0621',
          '\u0624':'\u0621','\u0626':'\u0621','\u0671':'\u0627'};
  function _norm(c){return HM[c]||c;}
  function _firstAr(s){s=s.replace(DIAC,'');for(var i=0;i<s.length;i++){var c=_norm(s[i]);if(AR.test(c))return c;}return null;}
  function _decode(b64){var bin=atob(b64),arr=new Uint8Array(bin.length);for(var i=0;i<bin.length;i++)arr[i]=bin.charCodeAt(i);return new TextDecoder('utf-8').decode(arr);}
  function _encode(str){var bytes=new TextEncoder().encode(str),bin='';bytes.forEach(function(b){bin+=String.fromCharCode(b);});return btoa(bin);}

  /* ── Registre des 4 frames ──────────────────────────────────────────── */
  var DEFS={
    filter: {frmId:'dfp-frm-filter',  ifrId:'dfp-ifr-filter',  rtabId:'rtab-filter',  tab:'filter'},
    bigram: {frmId:'dfp-frm-bigram',  ifrId:'dfp-ifr-bigram',  rtabId:'rtab-bigram',  tab:'bigram'},
    aide:   {frmId:'dfp-frm-aide',    ifrId:'dfp-ifr-aide',    rtabId:'rtab-aide',    tab:'help'  },
    apropos:{frmId:'dfp-frm-apropos', ifrId:'dfp-ifr-apropos', rtabId:'rtab-apropos', tab:'about' }
  };
  var _state={};
  Object.keys(DEFS).forEach(function(k){
    var d=DEFS[k];
    _state[k]={
      frm:document.getElementById(d.frmId),
      ifr:document.getElementById(d.ifrId),
      rtab:document.getElementById(d.rtabId),
      tab:d.tab,
      loaded:false, ready:false,
      _pendingFilter:null, _pendingCb:null
    };
  });
  var _current=null;   /* clé de la frame active, ou null = corpus */

  /* ── Chargement lazy d'une frame ────────────────────────────────────── */
  function _loadFrame(k,cb){
    console.log('_loadFrame appelé pour', k);
    var s=_state[k];
    if(s.loaded){if(cb&&s.ready)cb();else if(cb)s._pendingCb=cb;return;}
    s.loaded=true;
    s.ifr.addEventListener('load',function(){
    s.ready=true;
    s.ifr.contentWindow.postMessage({
      action:'setContent',
      help:_decode(_helpData),
      about:_decode(_aboutData),
      title: _TITLES[k]  // ← titre approprié pour l'onglet
    },'*');
    s.ifr.contentWindow.postMessage({action:'switchTab',tab:s.tab},'*');
    if(s._pendingFilter){s.ifr.contentWindow.postMessage({action:'filter',letter:s._pendingFilter},'*');s._pendingFilter=null;}
    if(s._pendingCb){s._pendingCb();s._pendingCb=null;}
    if(cb)cb();
    },{once:true});
    s.ifr.srcdoc=_decode(_dfpB64);
  }

  /* ── Affichage / masquage ───────────────────────────────────────────── */
  var _TITLES={
    corpus: 'DiSBIAC',
    filter: 'Filtrage par radicale \u2014 DiSBIAC',
    bigram: 'Filtrage par digramme \u2014 DiSBIAC',
    aide:   'Aide \u2014 DiSBIAC',
    apropos:'\u00c0 propos de... \u2014 DiSBIAC'
  };

  function _showFrame(k){
    Object.keys(_state).forEach(function(j){
      _state[j].frm.classList.remove('dfp-open');
      _state[j].rtab.classList.remove('active');
    });
    _current=k||null;
    document.title=_TITLES[k||'corpus']||'DiSBIAC';
    if(!k)return;
    var s=_state[k];
    s.frm.classList.add('dfp-open');
    s.rtab.classList.add('active');
    _loadFrame(k);
  }

  /* ── API publique ───────────────────────────────────────────────────── */
  window._cRib=function(tab){
    if(tab==='corpus'){
      _showFrame(null);
      window.scrollTo({top:0,behavior:'smooth'});
    }else if(_state[tab]){
      _showFrame(_current===tab?null:tab);   /* toggle */
    }
  };

  /* ── Popup sélection arabique ───────────────────────────────────────── */
  var selPop=document.getElementById('dfp-sel-popup');
  document.addEventListener('mouseup',function(){
    if(_current){selPop.style.display='none';return;}
    var sel=window.getSelection();
    if(!sel||sel.isCollapsed){selPop.style.display='none';return;}
    var ch=_firstAr(sel.toString());
    if(!ch){selPop.style.display='none';return;}
    selPop.textContent='\U0001f50d\u00a0'+ch;
    selPop.dataset.letter=ch;
    var r=sel.getRangeAt(0).getBoundingClientRect();
    selPop.style.left=Math.min(r.left,window.innerWidth-140)+'px';
    selPop.style.top=(r.bottom+window.scrollY+6)+'px';
    selPop.style.display='block';
  });
  selPop.addEventListener('click',function(){
    var ch=selPop.dataset.letter;selPop.style.display='none';
    var s=_state['filter'];
    if(_current!=='filter')_showFrame('filter');
    if(s.ready){s.ifr.contentWindow.postMessage({action:'filter',letter:ch},'*');}
    else{s._pendingFilter=ch;}
  });
  document.addEventListener('mousedown',function(e){if(e.target!==selPop)selPop.style.display='none';});
  window.addEventListener('hashchange',function(){_showFrame(null);});
  var titleEl = document.getElementById('rib-title');
  if (titleEl) titleEl.textContent = _TITLES['corpus'];

  /* ── Sauvegarde ─────────────────────────────────────────────────────── */
  window._ribSave=function(){
    var k=_current;
    if(!k||!_state[k].ready){alert("Ouvrez d\u2019abord Aide ou \u00c0 propos.");return;}
    _state[k].ifr.contentWindow.postMessage({action:'getContent'},'*');
  };
  function _saveToFile(helpHTML,aboutHTML){
    var nh=_encode(helpHTML),na=_encode(aboutHTML);
    var html=document.documentElement.outerHTML;
    html=html.replace(/var _helpData="[A-Za-z0-9+\\/=]*"/,'var _helpData="'+nh+'"');
    html=html.replace(/var _aboutData="[A-Za-z0-9+\\/=]*"/,'var _aboutData="'+na+'"');
    var blob=new Blob([html],{type:'text/html;charset=utf-8'});
    var url=URL.createObjectURL(blob);
    var a=document.createElement('a');a.href=url;a.download='20260325_DiSBIAC_merged.html';
    document.body.appendChild(a);a.click();
    setTimeout(function(){document.body.removeChild(a);URL.revokeObjectURL(url);},1000);
  }
  window.addEventListener('message',function(ev){
    if(!ev||!ev.data)return;
    if(ev.data.action==='close')_showFrame(null);
    else if(ev.data.action==='saveContent')_saveToFile(ev.data.help||'',ev.data.about||'');
  });
})();
</script>
<!-- FILTER-PANEL-END -->
"""


# ── Embarquement des images ──────────────────────────────────────────────────────

def _embed_images(html: str) -> str:
    """
    Remplace src="Pictures/xxx.ext" par des data URI base64 inline.
    Les images sont cherchées dans docs/Pictures/ (relatif à _DOCS).
    """
    def _repl(m: re.Match) -> str:
        rel  = m.group(1)          # ex. "Pictures/foo.png"
        path = _DOCS / rel
        if not path.exists():
            # Repli : chercher un fichier de même extension dans le même dossier
            folder = (_DOCS / rel).parent
            ext = path.suffix.lower()
            candidates = sorted(folder.glob(f"*{ext}")) if folder.exists() else []
            if not candidates:
                candidates = sorted(folder.iterdir()) if folder.exists() else []
            if candidates:
                path = candidates[0]
                print(f"[INFO] '{Path(rel).name}' renommé → utilisation de '{path.name}'",
                      file=sys.stderr)
            else:
                print(f"[WARN] Image introuvable : {path}", file=sys.stderr)
                return m.group(0)
        mime, _ = mimetypes.guess_type(path.name)
        mime = mime or "image/png"
        b64  = base64.b64encode(path.read_bytes()).decode("ascii")
        ko_in  = path.stat().st_size // 1024
        ko_out = len(b64) // 1024
        print(f"[INFO] Image embarquée : {rel} ({ko_in} Ko → {ko_out} Ko b64)",
              file=sys.stderr)
        return f'src="data:{mime};base64,{b64}"'

    return re.sub(r'src="(Pictures/[^"]+)"', _repl, html)


# ── Assemblage ─────────────────────────────────────────────────────────────────

def _inject(corpus_html: str, filter_b64: str, help_b64: str, about_b64: str, out_name: str = '20260427_DiSBIAC_merged.html') -> str:
    # 1. Retirer l'ancien widget (09_postpipeline.py)
    old_pat = re.compile(
        re.escape(_OLD_MARKER) + r".*?</script>",
        re.DOTALL,
    )
    corpus_html = old_pat.sub("", corpus_html)

    # 2. Retirer le ruban précédent (idempotent)
    rib_pat = re.compile(
        re.escape(_RIBBON_START) + r".*?" + re.escape(_RIBBON_END),
        re.DOTALL,
    )
    corpus_html = rib_pat.sub("", corpus_html)

    # 3. Retirer le JS/b64 précédent (idempotent)
    pan_pat = re.compile(
        re.escape(_PANEL_START) + r".*?" + re.escape(_PANEL_END),
        re.DOTALL,
    )
    corpus_html = pan_pat.sub("", corpus_html)

    # 4. Injecter le ruban (CSS + HTML) immédiatement après <body>
    #    → visible dès les premiers octets parsés
    m = re.search(r'<body[^>]*>', corpus_html)
    if not m:
        sys.exit("Erreur : balise <body> introuvable dans le corpus.")
    pos = m.end()
    corpus_html = corpus_html[:pos] + "\n" + _RIBBON_HTML + "\n" + corpus_html[pos:]

    # 5. Construire et injecter le JS + base64 avant </body>
    b64_block = (
        "<script>\n"
        "/* DiSBIAC filter — base64 UTF-8 — DO NOT EDIT (generated by 10_merge.py) */\n"
        f'var _dfpB64="{filter_b64}";\n'
        f'var _helpData="{help_b64}";\n'
        f'var _aboutData="{about_b64}";\n'
        "</script>\n"
    )
    panel_js = _PANEL_JS.replace("'20260325_DiSBIAC_merged.html'", f"'{out_name}'")
    js_injection = b64_block + panel_js + "\n"

    if "</body>" not in corpus_html:
        sys.exit("Erreur : balise </body> introuvable dans le corpus.")

    return corpus_html.replace("</body>", js_injection + "</body>", 1)


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    # ── 1. Corpus ────────────────────────────────────────────────────────────
    corpus_path = _find_corpus()
    print(f"[INFO] Corpus  : {corpus_path.relative_to(_ROOT)}", file=sys.stderr)

    # ── 2. Filtre (généré automatiquement si absent ou périmé) ───────────────
    filter_path = _build_filter_if_needed(corpus_path)
    print(f"[INFO] Filtre  : {filter_path.relative_to(_ROOT)}", file=sys.stderr)

    corpus_html = corpus_path.read_text(encoding="utf-8")
    filter_html = filter_path.read_text(encoding="utf-8")

    # ── 3. Embarquer les images ──────────────────────────────────────────────
    print("[INFO] Embarquement des images…", file=sys.stderr)
    corpus_html = _embed_images(corpus_html)

    # ── 4. Préparer et encoder le filtre ────────────────────────────────────
    print("[INFO] Préparation du filtre pour l'iframe…", file=sys.stderr)
    filter_prepped = _prep_filter(filter_html)

    print("[INFO] Application du patch 'Racine unique'…", file=sys.stderr)
    filter_prepped = _patch_racine_unique(filter_prepped)

    print("[INFO] Encodage base64…", file=sys.stderr)
    filter_b64 = base64.b64encode(filter_prepped.encode("utf-8")).decode("ascii")
    print(
        f"       filtre : {len(filter_html)/1024/1024:.1f} Mo  →  "
        f"b64 : {len(filter_b64)/1024/1024:.1f} Mo",
        file=sys.stderr,
    )

    # ── 5. Assembler et écrire ───────────────────────────────────────────────
    # Dériver le nom depuis le fichier *_05.html le plus récent (cohérence avec le pipeline)
    _candidates = sorted(_DOCS.glob('*_05.html'), key=lambda p: p.stat().st_mtime)
    if _candidates:
        _stem = _candidates[-1].name.replace('_05.html', '')
        out_path = _DOCS / f"{_stem}_merged.html"
    else:
        out_path = _DOCS / "20260325_DiSBIAC_merged.html"

    # Si merged.html existe déjà, on récupère _helpData/_aboutData qu'il contient :
    # c'est le contenu exporté depuis aide.html via le bouton "Exporter".
    # On ne touche pas à ce contenu lors d'un rebuild — merged.html doit rester
    # autonome et indépendant de aide.html une fois exporté.
    help_b64  = None
    about_b64 = None
    if out_path.exists():
        _prev = out_path.read_text(encoding="utf-8")
        _mh = re.search(r'var _helpData="([A-Za-z0-9+/=]*)"', _prev)
        _ma = re.search(r'var _aboutData="([A-Za-z0-9+/=]*)"', _prev)
        if _mh:
            help_b64  = _mh.group(1)
            print("[INFO] _helpData  : préservé depuis merged.html", file=sys.stderr)
        if _ma:
            about_b64 = _ma.group(1)
            print("[INFO] _aboutData : préservé depuis merged.html", file=sys.stderr)

    # Première fois (pas encore de merged.html) : on lit aide.html sur le disque.
    if help_b64 is None or about_b64 is None:
        _aide_path = _ROOT / "les_refs" / "aide.html"
        if _aide_path.exists():
            _raw = _aide_path.read_text(encoding="utf-8")
            if help_b64 is None:
                _mh = re.search(r'<!--\s*BEGIN-CONTENT\s*-->(.*?)<!--\s*END-CONTENT\s*-->', _raw, re.DOTALL)
                help_b64 = base64.b64encode((_mh.group(1).strip() if _mh else "").encode("utf-8")).decode("ascii")
            if about_b64 is None:
                _ma = re.search(r'<!--\s*BEGIN-ABOUT-CONTENT\s*-->(.*?)<!--\s*END-ABOUT-CONTENT\s*-->', _raw, re.DOTALL)
                about_b64 = base64.b64encode((_ma.group(1).strip() if _ma else "").encode("utf-8")).decode("ascii")
        else:
            if help_b64  is None: help_b64  = ""
            if about_b64 is None: about_b64 = ""

    print("[INFO] Injection dans le corpus\u2026", file=sys.stderr)
    merged = _inject(corpus_html, filter_b64, help_b64, about_b64, out_name=out_path.name)

    out_path.write_text(merged, encoding="utf-8")
    size_mb = out_path.stat().st_size / 1024 / 1024
    print(f"[OK]   {out_path.relative_to(_ROOT)}  ({size_mb:.1f} Mo)", file=sys.stderr)
    print(str(out_path))


if __name__ == "__main__":
    main()
