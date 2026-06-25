#!/usr/bin/env python3
"""
make_reconciliation_review.py
Génère docs/reconciliation_review.html à partir de :
  - travail/reconciliation_a_confirmer.csv   (29 cas ambigus)
  - travail/manuels/corrections.csv          (5 orphelins, colonne orphelin=true)
  - docs/20260427_DiSBIAC_04.html            (texte des articles)

Utilisation : python scripts/make_reconciliation_review.py
"""
from __future__ import annotations
import csv
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT        = Path(__file__).resolve().parent.parent
DOCS        = ROOT / 'docs'
TRAVAIL     = ROOT / 'travail'
CONFIRMER   = TRAVAIL / 'reconciliation_a_confirmer.csv'
CORRECTIONS = TRAVAIL / 'manuels' / 'corrections.csv'
OUT_HTML    = DOCS / 'reconciliation_review.html'

# ── Trouver le _04.html le plus récent ───────────────────────────────────────
def latest_04() -> Path:
    candidates = sorted(DOCS.glob('*_04.html'), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        print('✗ Aucun *_04.html trouvé dans docs/'); sys.exit(1)
    return candidates[0]

# ── Extraire le texte d'un article depuis le soup ────────────────────────────
def _get_element(soup: BeautifulSoup, eid: str):
    return soup.find(id=eid)


def get_article_html(el) -> str:
    """Retourne l'HTML nettoyé d'un élément déjà trouvé."""
    if el is None:
        return '<span class="absent">⚠ ID absent du HTML</span>'
    clone = BeautifulSoup(str(el), 'html.parser')
    for tip in clone.find_all(class_='fn-tip'):
        tip.decompose()
    return str(clone)


def get_definition_text(el) -> str:
    """Texte de définition (après le premier </strong>) d'un élément déjà trouvé."""
    if el is None:
        return ''
    header = el.find('p', class_='lexical_entry_header')
    if not header:
        return ''
    clone = BeautifulSoup(str(header), 'html.parser')
    for tip in clone.find_all(class_='fn-tip'):
        tip.decompose()
    for sup in clone.find_all('sup'):
        sup.decompose()
    first_strong = clone.find('strong')
    if first_strong:
        first_strong.decompose()
    return re.sub(r'\s+', ' ', clone.get_text(' ', strip=True)).strip()


def get_article_html_by_id(soup: BeautifulSoup, eid: str) -> str:
    """Compatibilité : cherche par id puis retourne l'HTML."""
    return get_article_html(_get_element(soup, eid))


def similarity(a: str, b: str) -> float:
    """Score de similarité Jaccard sur les mots (0.0 – 1.0)."""
    if not a or not b:
        return 0.0
    wa = set(re.findall(r'\w+', a.lower()))
    wb = set(re.findall(r'\w+', b.lower()))
    if not wa and not wb:
        return 1.0
    return len(wa & wb) / len(wa | wb)


# Patterns indiquant un renvoi (l'entrée pointe vers une autre)
_RENVOI_RE = re.compile(
    r'\b(voir\s+s[eé]q\b|voir\s+√|voir\s+r[a-z]|v\.\s+s[eé]q\b'
    r'|→|cf\b|cfr\b|idem\b|vide\b)',
    re.IGNORECASE
)

# Plage Unicode des harakat (voyelles brèves, sukun, shadda, tanwin…)
_HARAKAT = re.compile(r'[\u064B-\u065F\u0670\u0640]')

def strip_harakat(s: str) -> str:
    """Supprime les diacritiques arabes pour obtenir le squelette consonantique."""
    return _HARAKAT.sub('', s)

def is_renvoi(def_text: str) -> bool:
    return bool(_RENVOI_RE.search(def_text))


SIM_THRESHOLD   = 0.35   # en dessous → ignore automatique

# ── Lire les corrections (dict id → row) ─────────────────────────────────────
def load_corrections() -> dict[str, dict]:
    result = {}
    with open(CORRECTIONS, encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            result[row['id']] = row
    return result

# ── Lire les cas ambigus ──────────────────────────────────────────────────────
def load_ambigus() -> list[dict]:
    rows = []
    with open(CONFIRMER, encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            row['candidats'] = json.loads(row['candidats'])
            rows.append(row)
    return rows

# ── Main ──────────────────────────────────────────────────────────────────────
def main() -> None:
    html04 = latest_04()
    print(f'Lecture de {html04.name} …')
    soup = BeautifulSoup(html04.read_text(encoding='utf-8'), 'html.parser')

    corrections = load_corrections()
    ambigus     = load_ambigus()
    orphelins   = [r for r in corrections.values()
                   if r.get('orphelin', '').strip().lower() in ('true', 'oui', '1')]

    print(f'  {len(ambigus)} cas ambigus, {len(orphelins)} orphelins')

    # ── Construire les blocs de données JSON pour l'HTML ─────────────────────
    # Pré-indexer tous les éléments nécessaires en une seule passe
    needed_ids: set[str] = set()
    for row in ambigus:
        needed_ids.add(row['id_nouveau'])
        for cid in json.loads(row.get('candidats_raw', '[]')) if 'candidats_raw' in row else row['candidats']:
            needed_ids.add(cid)
    for row in orphelins:
        needed_ids.add(row['id'])

    print(f'  Indexation de {len(needed_ids)} articles …')
    el_index: dict = {}
    for el in soup.find_all(id=True):
        eid_attr = el.get('id')
        if eid_attr in needed_ids:
            el_index[str(eid_attr)] = el

    cases_ambigus = []
    for row in ambigus:
        id_nouveau = row['id_nouveau']
        candidats  = row['candidats']
        mot        = row['mot_ar_norm']

        el_nouveau   = el_index.get(id_nouveau)
        html_nouveau = get_article_html(el_nouveau)
        def_nouveau  = get_definition_text(el_nouveau)

        candidats_data = []
        best_sim = -1.0
        for cid in candidats:
            corr    = corrections.get(cid, {})
            el_cid  = el_index.get(cid)
            def_cid = get_definition_text(el_cid)
            sim     = similarity(def_nouveau, def_cid)
            if sim > best_sim:
                best_sim = sim
            candidats_data.append({
                'id':             cid,
                'racine_decidee': corr.get('racine_decidee', ''),
                'type_forme':     corr.get('type_forme', ''),
                'notes':          corr.get('notes', ''),
                'html':           get_article_html(el_cid),
                'def_text':       def_cid,
                'sim':            round(sim, 2),
            })

        suggestion = 'transfer' if best_sim >= SIM_THRESHOLD else 'ignore'
        renvoi_detected = is_renvoi(def_nouveau) or any(is_renvoi(c['def_text']) for c in candidats_data)
        if renvoi_detected and best_sim >= SIM_THRESHOLD:
            suggestion = 'ignore'
            renvoi_detected = True
        else:
            renvoi_detected = False

        cases_ambigus.append({
            'id_nouveau':      id_nouveau,
            'mot':             mot,
            'html_nouveau':    html_nouveau,
            'def_nouveau':     def_nouveau,
            'candidats':       candidats_data,
            'best_sim':        round(best_sim, 2),
            'suggestion':      suggestion,
            'renvoi_detected': renvoi_detected,
            'auto':            suggestion == 'ignore',   # True = pas besoin de montrer
        })

    # IDs déjà couverts par les cas ambigus
    ambigu_ids: set[str] = set()
    for c in cases_ambigus:
        ambigu_ids.add(c['id_nouveau'])
        for cand in c['candidats']:
            ambigu_ids.add(cand['id'])

    # fusion_map : id_nouveau → liste des anciens IDs de corrections.csv
    # qui partagent le même mot_ar_norm (détection des fusions N→1)
    # Construire un index mot_ar_norm → liste d'IDs dans corrections.csv (hors orphelins)
    idx_corr_by_mot: dict[str, list[str]] = {}
    for cid, crow in corrections.items():
        if crow.get('orphelin', '').strip().lower() in ('true', 'oui', '1'):
            continue
        m_norm = crow.get('mot_ar_norm', '').strip()
        if m_norm:
            # Indexer plusieurs formes pour gérer shadda développée (سننمار) vs supprimée (سنمار)
            m_stripped = strip_harakat(m_norm)
            m_degeminated = re.sub(r'(.)\1', r'\1', m_stripped)  # nn→n, tt→t…
            for key in {m_norm, m_stripped, m_degeminated}:
                idx_corr_by_mot.setdefault(key, []).append(cid)
    # Pour chaque cas ambigu, annoter aussi
    fusion_map: dict[str, list[str]] = {}
    for c in cases_ambigus:
        nid = c['id_nouveau']
        for cand in c['candidats']:
            fusion_map.setdefault(nid, []).append(cand['id'])

    cases_orphelins = []
    for row in orphelins:
        eid         = row['id']

        # Si cet orphelin est déjà entièrement géré via un cas ambigu, l'ignorer
        if eid in ambigu_ids:
            print(f'  Orphelin {eid} ({row.get("mot_ar","")}) : déjà couvert par un cas ambigu → ignoré')
            continue

        mot_norm     = row.get('mot_ar_norm', '')
        # Variante : mot_ar vocalisé dépouillé des harakat (ex. صَيْقَبَانِيّ → صيقباني)
        mot_ar_stripped = strip_harakat(row.get('mot_ar', ''))
        def_orphelin = row.get('lexical_entry', '')   # texte brut de l'entrée dans corrections

        # Chercher des candidats dans le _04.html :
        # 1) même mot_ar_norm exact
        # 2) similarité de définition élevée
        # Exclure les IDs déjà traités dans les cas ambigus
        orphelin_candidats = []

        # Recherche 1 : entrées autonomes (div.lexical_entry)
        for entry_el in soup.find_all('div', class_='lexical_entry'):
            cid = entry_el.get('id', '')
            if not cid or cid == eid:
                continue
            hdr = entry_el.find('p', class_='lexical_entry_header')
            if not hdr:
                continue
            hdr_clone = BeautifulSoup(str(hdr), 'html.parser')
            for t in hdr_clone.find_all(class_='fn-tip'): t.decompose()
            for s in hdr_clone.find_all('sup'): s.decompose()
            strong = hdr_clone.find('strong')
            if not strong:
                continue
            strong_text = strong.get_text()
            ar_words = [strip_harakat(w) for w in re.findall(r'[\u0600-\u06FF][\u0600-\u06FF\u064B-\u065F]*', strong_text)]
            if not ar_words:
                continue
            cand_mot_norm = ar_words[0]  # représentant principal
            mot_match = bool(
                any(w == mot_norm for w in ar_words if mot_norm) or
                any(w == mot_ar_stripped for w in ar_words if mot_ar_stripped)
            )
            cand_def  = get_definition_text(entry_el)
            sim       = similarity(def_orphelin or mot_norm, cand_def) if (def_orphelin or mot_norm) else 0.0
            if mot_match or sim >= SIM_THRESHOLD:
                merger = [x for x in idx_corr_by_mot.get(cand_mot_norm, []) if x != eid and x != cid]
                orphelin_candidats.append({
                    'id': cid, 'mot_norm': cand_mot_norm,
                    'def_text': cand_def, 'html': get_article_html(entry_el),
                    'sim': round(sim, 2), 'mot_match': mot_match,
                    'sub_entry': False,
                    'merger_with': fusion_map.get(cid, []) + merger,
                })

        # Recherche 2 : sous-entrées (ref-flottante / ref-extension contenant un <strong>)
        for p_el in soup.find_all('p', class_=re.compile(r'ref-flottante|ref-extension')):
            parent_div = p_el.find_parent('div', class_='lexical_entry')
            if not parent_div:
                continue
            cid = parent_div.get('id', '')
            if not cid or cid == eid:
                continue
            # déjà ajouté via Recherche 1 ?
            if any(c['id'] == cid and not c['sub_entry'] for c in orphelin_candidats):
                pass  # on peut quand même vérifier le strong spécifique
            p_clone = BeautifulSoup(str(p_el), 'html.parser')
            for t in p_clone.find_all(class_='fn-tip'): t.decompose()
            for s in p_clone.find_all('sup'): s.decompose()
            for strong in p_clone.find_all('strong'):
                ar_words = [strip_harakat(w) for w in re.findall(r'[\u0600-\u06FF][\u0600-\u06FF\u064B-\u065F]*', strong.get_text())]
                if not ar_words:
                    continue
                cand_mot_norm = ar_words[0]
                mot_match = bool(
                    any(w == mot_norm for w in ar_words if mot_norm) or
                    any(w == mot_ar_stripped for w in ar_words if mot_ar_stripped)
                )
                if not mot_match:
                    continue
                # Construire un aperçu centré sur la sous-entrée
                sub_html = (
                    f'<div class="lexical_entry" style="border-left:3px solid #8e44ad;padding-left:.5rem">'
                    f'<p style="font-size:.75rem;color:#8e44ad">Sous-entrée de <strong>{cid}</strong></p>'
                    f'{str(p_el)}'
                    f'</div>'
                )
                cand_def = re.sub(r'\s+', ' ', p_clone.get_text(' ', strip=True)).strip()
                sim = similarity(def_orphelin or mot_norm, cand_def) if (def_orphelin or mot_norm) else 0.5
                orphelin_candidats.append({
                    'id': cid, 'mot_norm': cand_mot_norm,
                    'def_text': cand_def, 'html': sub_html,
                    'sim': round(sim, 2), 'mot_match': True,
                    'sub_entry': True,
                    'merger_with': fusion_map.get(cid, []),
                })
                break  # un seul strong par p_el

        # Trier : d'abord les mot_match, puis par sim décroissante, garder top 5
        orphelin_candidats.sort(key=lambda x: (not x['mot_match'], -x['sim']))
        orphelin_candidats = orphelin_candidats[:5]

        # Cas absorbé : le mot figure comme sous-entrée d'une entrée parente → rien à décider
        absorbed = next((c for c in orphelin_candidats if c.get('sub_entry')), None)
        if absorbed:
            print(f'  Orphelin {eid} ({row.get("mot_ar","")}) : absorbé dans {absorbed["id"]} → suppression automatique')
            cases_orphelins.append({
                'id':             eid,
                'mot_ar':         row.get('mot_ar', ''),
                'mot_ar_norm':    mot_norm,
                'racine_decidee': row.get('racine_decidee', ''),
                'type_forme':     row.get('type_forme', ''),
                'notes':          row.get('notes', ''),
                'lexical_entry':  def_orphelin or '',
                'html':           absorbed['html'],
                'candidats':      [],
                'auto_delete':    True,
                'auto_absorbed':  absorbed['id'],
            })
            continue

        # Décision auto si aucun candidat
        auto_delete = len(orphelin_candidats) == 0

        # Construire un affichage HTML
        # (l'ID n'existe plus dans le nouveau HTML — c'est précisément pourquoi c'est un orphelin)
        rac  = row.get('racine_decidee', '')
        typ  = row.get('type_forme', '')
        nts  = row.get('notes', '')
        mot  = row.get('mot_ar', '')
        tr   = row.get('translit', '')
        le   = def_orphelin or ''
        orphelin_html = (
            f'<div class="lexical_entry" style="opacity:.85;border-left:3px solid #e67e22;padding-left:.5rem">'
            f'<p class="lexical_entry_header"><strong>{mot} {tr}</strong> {le}</p>'
            + (f'<p style="font-size:.8rem;color:#888">√ {rac}' + (f' · {typ}' if typ else '') + (f' · {nts}' if nts else '') + '</p>' if rac or typ else '')
            + f'<p style="font-size:.72rem;color:#aaa;font-style:italic">ID précédent : {eid}</p>'
            f'</div>'
        )

        cases_orphelins.append({
            'id':             eid,
            'mot_ar':         mot,
            'mot_ar_norm':    mot_norm,
            'racine_decidee': rac,
            'type_forme':     typ,
            'notes':          nts,
            'lexical_entry':  le,
            'html':           orphelin_html,
            'candidats':      orphelin_candidats,
            'auto_delete':    auto_delete,
        })
        if orphelin_candidats:
            print(f'  Orphelin {eid} ({row.get("mot_ar","")}) : {len(orphelin_candidats)} candidat(s) trouvé(s)')
        else:
            print(f'  Orphelin {eid} ({row.get("mot_ar","")}) : aucun candidat → suppression suggérée')

    data_json = json.dumps({
        'ambigus':   cases_ambigus,
        'orphelins': cases_orphelins,
    }, ensure_ascii=False, indent=2)

    html_out = TEMPLATE.replace('__DATA_JSON__', data_json).replace('${SIM_THRESHOLD_JS}', str(SIM_THRESHOLD))
    OUT_HTML.write_text(html_out, encoding='utf-8')
    print(f'✔ Généré : {OUT_HTML}')

    _serve_and_watch(corrections)


# ── Serveur HTTP + watcher intégrés ─────────────────────────────────────────
def _serve_and_watch(corrections: dict[str, dict]) -> None:
    import threading, webbrowser
    import http.server, socketserver, json as _json

    PORT    = 7654
    DOC_DIR = OUT_HTML.parent
    done    = threading.Event()
    result  = {}

    # Tuer un éventuel processus qui occupe ce port
    import socket, signal, subprocess
    with socket.socket() as s:
        if s.connect_ex(('localhost', PORT)) == 0:
            subprocess.run(f'lsof -ti tcp:{PORT} | xargs kill -9',
                           shell=True, capture_output=True)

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
                    result['decisions'] = _json.loads(body)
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
    print(f'  Serveur démarré sur http://localhost:{PORT}/')

    url = f'http://localhost:{PORT}/reconciliation_review.html'
    webbrowser.open(url)
    print(f'  Page ouverte : {url}')
    print(f'  Prenez vos décisions et cliquez "✔ Envoyer les décisions".')

    try:
        done.wait()
    except KeyboardInterrupt:
        print('\n  Annulé.')
        httpd.shutdown()
        return

    httpd.shutdown()
    _apply_decisions(result['decisions'], corrections)


def _apply_decisions(decisions: dict, corrections: dict[str, dict]) -> None:
    """Applique les décisions (dict id → {type, candidat_choisi}) à corrections.csv."""
    FIELDNAMES_13 = [
        'id', 'mot_ar', 'mot_ar_norm', 'quad_struct', 'racine_ar', 'alif_pos',
        'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
        'racine_decidee', 'type_forme', 'notes',
    ]
    FIELDNAMES_14 = FIELDNAMES_13 + ['orphelin']

    stats = {'transfer': 0, 'ignore': 0, 'keep': 0, 'delete': 0, 'erreur': 0}

    for id_cible, dec in decisions.items():
        dtype    = dec.get('type', '') if isinstance(dec, dict) else ''
        candidat = (dec.get('candidat_choisi', '') if isinstance(dec, dict) else '').strip()

        if dtype == 'transfer':
            if not candidat:
                print(f'  ⚠ transfer sans candidat_choisi pour {id_cible} → ignoré')
                stats['erreur'] += 1; continue

            # Détecter le sens du transfer :
            # — Ambigu   : id_cible = nouvel ID HTML (absent corrections), candidat = ancien ID corrections
            # — Orphelin : id_cible = ancien ID orphelin (dans corrections), candidat = nouvel ID HTML
            orphelin_mode = (
                id_cible in corrections
                and corrections[id_cible].get('orphelin', '').strip().lower() in ('true', 'oui', '1')
            )

            if orphelin_mode:
                # pop l'orphelin, le reloger sous le nouvel ID HTML
                row = corrections.pop(id_cible)
                row['id'] = candidat
                row.pop('orphelin', None)
                if candidat in corrections:
                    existing = corrections[candidat]
                    print(f'  🔀 fusion  : {id_cible} + {candidat} → {candidat}  ({row.get("mot_ar","")})')
                    for field in ('lexical_entry', 'notes'):
                        a = (existing.get(field) or '').strip()
                        b = (row.get(field) or '').strip()
                        if b and b not in a:
                            existing[field] = (a + ' | ' + b).strip(' |')
                    for field in ('racine_decidee', 'type_forme', 'racine_ar', 'quad_struct'):
                        if not existing.get(field) and row.get(field):
                            existing[field] = row[field]
                else:
                    corrections[candidat] = row
                    print(f'  ✅ transfer orphelin : {id_cible} → {candidat}  ({row.get("mot_ar","")})')
            else:
                # Ambigu : candidat = ancien ID dans corrections
                if candidat not in corrections:
                    print(f'  ⚠ candidat {candidat} introuvable → ignoré')
                    stats['erreur'] += 1; continue
                row = corrections.pop(candidat)
                row['id'] = id_cible
                row.pop('orphelin', None)
                if id_cible in corrections:
                    existing = corrections[id_cible]
                    print(f'  🔀 fusion  : {candidat} + {id_cible} → {id_cible}  ({row.get("mot_ar","")})')
                    for field in ('lexical_entry', 'notes'):
                        a = (existing.get(field) or '').strip()
                        b = (row.get(field) or '').strip()
                        if b and b not in a:
                            existing[field] = (a + ' | ' + b).strip(' |')
                    for field in ('racine_decidee', 'type_forme', 'racine_ar', 'quad_struct'):
                        if not existing.get(field) and row.get(field):
                            existing[field] = row[field]
                else:
                    corrections[id_cible] = row
                    print(f'  ✅ transfer ambigu : {candidat} → {id_cible}  ({row.get("mot_ar","")})')
            stats['transfer'] += 1

        elif dtype == 'ignore':
            stats['ignore'] += 1

        elif dtype == 'keep':
            if id_cible in corrections:
                corrections[id_cible]['orphelin'] = 'true'
            stats['keep'] += 1

        elif dtype == 'delete':
            if id_cible in corrections:
                mot = corrections[id_cible].get('mot_ar', '')
                del corrections[id_cible]
                print(f'  🗑 supprimé : {id_cible}  ({mot})')
            stats['delete'] += 1

    # Sauvegarder
    has_orphelin = any('orphelin' in r for r in corrections.values())
    fieldnames   = FIELDNAMES_14 if has_orphelin else FIELDNAMES_13
    with open(CORRECTIONS, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_ALL, extrasaction='ignore')
        w.writeheader()
        for row in corrections.values():
            w.writerow(row)

    print()
    print('═' * 50)
    print(f'  Transferts : {stats["transfer"]}')
    print(f'  Ignorés    : {stats["ignore"]}')
    print(f'  Gardés     : {stats["keep"]}')
    print(f'  Supprimés  : {stats["delete"]}')
    if stats['erreur']:
        print(f'  Erreurs    : {stats["erreur"]}')
    print(f'  corrections.csv final : {len(corrections)} entrées')
    print('═' * 50)
    print(f'✔ corrections.csv mis à jour.')


# ── Template HTML ─────────────────────────────────────────────────────────────
TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr" dir="ltr">
<head>
<meta charset="UTF-8">
<title>Réconciliation — révision</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: 'Georgia', serif; margin: 0; background: #f4f1eb; color: #1a1a1a; }
  header { background: #2c3e50; color: #ecf0f1; padding: 1rem 2rem; }
  header h1 { margin: 0; font-size: 1.4rem; }
  header p  { margin: .25rem 0 0; font-size: .85rem; opacity: .8; }
  .container { max-width: 1200px; margin: 0 auto; padding: 1.5rem; }
  h2 { font-size: 1.1rem; border-bottom: 2px solid #7f8c8d; padding-bottom: .4rem; margin-top: 2rem; color: #2c3e50; }
  .case { background: #fff; border: 1px solid #ddd; border-radius: 6px; margin: 1rem 0; padding: 1rem; }
  .case.decided-transfer { border-left: 5px solid #27ae60; }
  .case.decided-ignore   { border-left: 5px solid #e74c3c; }
  .case.decided-keep     { border-left: 5px solid #2980b9; }
  .case.decided-delete   { border-left: 5px solid #e67e22; }
  .case-header { display: flex; align-items: center; gap: 1rem; margin-bottom: .75rem; flex-wrap: wrap; }
  .mot-ar { font-size: 1.5rem; font-family: 'Amiri', serif; direction: rtl; }
  .ids { font-size: .75rem; color: #7f8c8d; font-family: monospace; }
  .cols { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
  .col { background: #f8f7f3; border-radius: 4px; padding: .75rem; font-size: .78rem; overflow: auto; max-height: 260px; }
  .col h4 { margin: 0 0 .5rem; font-size: .8rem; color: #555; }
  .col .id-label { font-family: monospace; background: #e8e8e8; padding: 1px 5px; border-radius: 3px; }
  .corr-meta { font-size: .75rem; background: #fffbe6; border: 1px solid #f0e68c; border-radius: 4px; padding: .4rem .6rem; margin-top: .5rem; }
  .corr-meta span { margin-right: .75rem; }
  .corr-meta .label { color: #888; }
  .actions { display: flex; gap: .5rem; margin-top: .75rem; flex-wrap: wrap; }
  button { padding: .4rem .9rem; border: none; border-radius: 4px; cursor: pointer; font-size: .82rem; font-weight: bold; }
  .btn-transfer { background: #27ae60; color: #fff; }
  .btn-ignore   { background: #e74c3c; color: #fff; }
  .btn-keep     { background: #2980b9; color: #fff; }
  .btn-delete   { background: #e67e22; color: #fff; }
  .btn-reset    { background: #ecf0f1; color: #555; border: 1px solid #bbb; }
  .decision-badge { font-size: .75rem; padding: 2px 8px; border-radius: 10px; font-weight: bold; }
  .badge-transfer { background: #d5f5e3; color: #1e8449; }
  .badge-ignore   { background: #fde8e8; color: #c0392b; }
  .badge-keep     { background: #d6eaf8; color: #1a5276; }
  .badge-delete   { background: #fde8d8; color: #a04000; }
  .candidat-block { margin-bottom: .75rem; border-bottom: 1px dashed #ddd; padding-bottom: .75rem; }
  .candidat-block:last-child { border-bottom: none; margin-bottom: 0; }
  .multi-hint { font-size: .75rem; color: #e67e22; font-style: italic; margin-bottom: .5rem; }
  select.cand-select { font-size: .8rem; border: 1px solid #bbb; border-radius: 4px; padding: 2px 6px; max-width: 260px; }
  #export-bar { position: sticky; bottom: 0; background: #2c3e50; color: #ecf0f1; padding: .75rem 2rem; display: flex; align-items: center; gap: 1.5rem; }
  #export-bar .progress { flex: 1; font-size: .85rem; }
  #export-bar button { background: #27ae60; color: #fff; font-size: .9rem; padding: .5rem 1.5rem; }
  #export-bar button:disabled { background: #7f8c8d; cursor: not-allowed; }
  .sim-bar { height: 8px; border-radius: 4px; background: #e0e0e0; margin: 4px 0 2px; overflow: hidden; }
  .sim-fill { height: 100%; border-radius: 4px; transition: width .4s; }
  .sim-high   .sim-fill { background: #27ae60; }
  .sim-medium .sim-fill { background: #f39c12; }
  .sim-low    .sim-fill { background: #e74c3c; }
  .sim-label { font-size: .72rem; color: #555; }
  .suggestion-badge { font-size: .75rem; padding: 2px 8px; border-radius: 10px; font-weight: bold; margin-left: .5rem; }
  .sug-transfer { background: #d5f5e3; color: #1e8449; }
  .sug-ignore   { background: #fde8e8; color: #c0392b; }
  .def-compare { display: grid; grid-template-columns: 1fr 1fr; gap: .5rem; margin: .5rem 0; font-size: .75rem; background: #f0f4f8; border-radius: 4px; padding: .5rem; }
  .def-compare .def-box { }
  .def-compare .def-label { font-weight: bold; color: #555; margin-bottom: 2px; font-size: .7rem; }
  .def-compare .def-text  { color: #222; line-height: 1.4; }
  /* masquer les éléments non essentiels de l'article importé */
  .article-html .lexical_entry { border: none !important; padding: 0 !important; margin: 0 !important; }
  .progress-bar { height: 6px; background: #ecf0f1; border-radius: 3px; overflow: hidden; margin-top: 4px; }
  .progress-fill { height: 100%; background: #27ae60; transition: width .3s; }
  abbr { text-decoration: none; border-bottom: 1px dotted #aaa; cursor: help; }
</style>
</head>
<body>

<header>
  <h1>Réconciliation DiSBIAC — révision des cas ambigus &amp; orphelins</h1>
  <p>Prenez vos décisions, puis cliquez <strong>✔ Envoyer les décisions</strong>.</p>
</header>

<div class="container" id="app">
  <div id="section-ambigus"></div>
  <div id="section-orphelins"></div>
</div>

<div id="export-bar">
  <div class="progress">
    <div id="progress-text">0 / 0 décisions prises</div>
    <div class="progress-bar"><div class="progress-fill" id="progress-fill" style="width:0%"></div></div>
  </div>
  <button id="btn-export" disabled onclick="exportDecisions()">✔ Envoyer les décisions</button>
</div>

<script>
const DATA = __DATA_JSON__;

// decisions[id] = { type: 'transfer'|'ignore'|'keep'|'delete', candidat_choisi?: id }
const decisions = {};

function totalCases() {
  return DATA.ambigus.length + DATA.orphelins.length;
}

function updateProgress() {
  const done  = Object.keys(decisions).length;
  const total = totalCases();
  document.getElementById('progress-text').textContent = `${done} / ${total} décisions prises`;
  document.getElementById('progress-fill').style.width = total ? `${(done/total)*100}%` : '0%';
  document.getElementById('btn-export').disabled = (done < total);
}

function setDecision(id, type, candidat_choisi) {
  decisions[id] = { type };
  if (candidat_choisi) decisions[id].candidat_choisi = candidat_choisi;
  const el = document.getElementById('case-' + id);
  if (!el) { updateProgress(); return; }  // cas sans élément DOM (ex. absorbés)
  el.className = 'case decided-' + type;
  const badge = el.querySelector('.decision-badge');
  const labels = { transfer: '✅ Transférer', ignore: '❌ Ignorer', keep: '📌 Garder', delete: '🗑 Supprimer' };
  const classes = { transfer: 'badge-transfer', ignore: 'badge-ignore', keep: 'badge-keep', delete: 'badge-delete' };
  badge.textContent = labels[type];
  badge.className = 'decision-badge ' + classes[type];
  updateProgress();
}

function resetDecision(id) {
  delete decisions[id];
  const el = document.getElementById('case-' + id);
  el.className = 'case';
  el.querySelector('.decision-badge').textContent = '';
  el.querySelector('.decision-badge').className = 'decision-badge';
  updateProgress();
}

function getSelectedCandidatForCase(id) {
  const sel = document.getElementById('sel-' + id);
  return sel ? sel.value : null;
}

function simClass(sim) {
  if (sim >= 0.35) return 'sim-high';
  if (sim >= 0.15) return 'sim-medium';
  return 'sim-low';
}

function renderAmbigus() {
  const sec = document.getElementById('section-ambigus');

  const aRevoir   = DATA.ambigus.filter(c => !c.auto);
  const autoIgn   = DATA.ambigus.filter(c => c.auto && !c.renvoi_detected);
  const autoRenvoi= DATA.ambigus.filter(c => c.auto && c.renvoi_detected);

  // Appliquer immédiatement les décisions automatiques
  DATA.ambigus.filter(c => c.auto).forEach(c => {
    decisions[c.id_nouveau] = { type: 'ignore' };
  });

  let html = `<h2>Cas ambigus (${DATA.ambigus.length})</h2>`;

  // Résumé des cas auto-résolus
  html += `<div style="background:#f0f7f0;border:1px solid #b2dfb2;border-radius:6px;padding:.75rem 1rem;margin-bottom:1rem;font-size:.82rem">
    <strong>✅ Résolus automatiquement (${autoIgn.length + autoRenvoi.length} cas → ignorés) :</strong><br>
    <span style="color:#555">• ${autoIgn.length} cas : similarité &lt; ${Math.round(${SIM_THRESHOLD_JS}*100)} % → définitions clairement différentes</span><br>
    <span style="color:#555">• ${autoRenvoi.length} cas : renvoi détecté (« voir séq. », « → », etc.) → entrée secondaire, pas un déplacement</span>
    ${autoRenvoi.length > 0 ? '<details style="margin-top:.4rem"><summary style="cursor:pointer;color:#2980b9">Voir les renvois détectés</summary><ul style="margin:.4rem 0 0 1rem">' + autoRenvoi.map(c => `<li><strong>${c.mot}</strong> — ${c.id_nouveau} ↔ ${c.candidats.map(x=>x.id).join(', ')} (sim. ${Math.round(c.best_sim*100)} %)</li>`).join('') + '</ul></details>' : ''}
  </div>`;

  if (aRevoir.length === 0) {
    html += `<div style="background:#fff;border:1px solid #ddd;border-radius:6px;padding:1rem;color:#555;font-style:italic">
      Aucun cas ne nécessite votre attention. Tous les cas ambigus ont été résolus automatiquement.
    </div>`;
    sec.innerHTML = html;
    updateProgress();
    return;
  }

  html += `<p style="font-size:.82rem;color:#555">${aRevoir.length} cas nécessitent votre attention : similarité élevée sans renvoi détecté. Vérifiez si c'est le même article déplacé.</p>`;
  sec.innerHTML = html;

  aRevoir.forEach(c => {
    const id = c.id_nouveau;
    const multiCandidats = c.candidats.length > 1;
    const sim = c.best_sim;
    const sc  = simClass(sim);
    const pct = Math.round(sim * 100);
    const sugLabel = c.suggestion === 'transfer'
      ? '<span class="suggestion-badge sug-transfer">→ suggestion : Transférer</span>'
      : '<span class="suggestion-badge sug-ignore">→ suggestion : Ignorer</span>';

    const simBlock = `<div class="${sc}" style="margin:.5rem 0">
      <div style="display:flex;align-items:center;gap:.5rem">
        <span class="sim-label">Similarité définitions : <strong>${pct} %</strong></span>
        ${sugLabel}
      </div>
      <div class="sim-bar"><div class="sim-fill" style="width:${pct}%"></div></div>
    </div>
    <div class="def-compare">
      <div class="def-box"><div class="def-label">Définition nouvelle entrée</div><div class="def-text">${c.def_nouveau || '<em>vide</em>'}</div></div>
      <div class="def-box">` +
      c.candidats.map(cand =>
        `<div class="def-label">Candidat ${cand.id} (sim. ${Math.round(cand.sim*100)} %)</div>
         <div class="def-text">${cand.def_text || '<em>vide / absent</em>'}</div>`
      ).join('') +
      `</div></div>`;

    let candidatsHtml = '';
    if (multiCandidats) {
      candidatsHtml += `<div class="multi-hint">⚠ Plusieurs candidats — choisissez le bon :</div>`;
      candidatsHtml += `<select class="cand-select" id="sel-${id}">`;
      c.candidats.forEach(cand => {
        candidatsHtml += `<option value="${cand.id}">${cand.id} — sim. ${Math.round(cand.sim*100)} % — ${cand.racine_decidee || '(sans racine)'}</option>`;
      });
      candidatsHtml += `</select><br><br>`;
    }

    c.candidats.forEach(cand => {
      const meta = (cand.racine_decidee || cand.type_forme || cand.notes)
        ? `<div class="corr-meta">
            <span><span class="label">√ </span>${cand.racine_decidee || '—'}</span>
            <span><span class="label">type </span>${cand.type_forme || '—'}</span>
            ${cand.notes ? `<span><span class="label">notes </span>${cand.notes.substring(0,80)}…</span>` : ''}
           </div>` : '';
      candidatsHtml += `<div class="candidat-block">
        <h4>Candidat <span class="id-label">${cand.id}</span></h4>
        ${meta}
        <div class="article-html">${cand.html}</div>
      </div>`;
    });

    const block = `<div class="case" id="case-${id}">
      <div class="case-header">
        <span class="mot-ar">${c.mot}</span>
        <div class="ids"><div>Nouvel ID : <strong>${id}</strong></div></div>
        <span class="decision-badge"></span>
      </div>
      ${simBlock}
      <div class="cols">
        <div class="col">
          <h4>Nouvelle entrée <span class="id-label">${id}</span></h4>
          <div class="article-html">${c.html_nouveau}</div>
        </div>
        <div class="col">${candidatsHtml}</div>
      </div>
      <div class="actions">
        <button class="btn-transfer" onclick="setDecision('${id}','transfer',${multiCandidats ? `document.getElementById('sel-${id}').value` : `'${c.candidats[0]?.id}'`})">
          ✅ Même article → transférer correction
        </button>
        <button class="btn-ignore" onclick="setDecision('${id}','ignore',null)">
          ❌ Articles différents → ignorer
        </button>
        <button class="btn-reset" onclick="resetDecision('${id}')">↩ Réinitialiser</button>
      </div>
    </div>`;
    sec.insertAdjacentHTML('beforeend', block);

    // Pré-cocher la suggestion
    if (c.suggestion === 'transfer') {
      setDecision(id, 'transfer', c.candidats[0]?.id || '');
    } else {
      setDecision(id, 'ignore', null);
    }
  });
  updateProgress();
}

// ── Helpers orphelins ─────────────────────────────────────────────────────────
function orphelinCandId(orphelinId) {
  const sel = document.getElementById('sel-' + orphelinId);
  if (!sel) return '';
  const cands = JSON.parse(sel.dataset.cands);
  return cands[parseInt(sel.value)]?.id || '';
}

function updateOrphelinPreview(orphelinId, sel) {
  const cands = JSON.parse(sel.dataset.cands);
  const cand  = cands[parseInt(sel.value)];
  if (!cand) return;
  const preview = document.getElementById('preview-' + orphelinId);
  if (!preview) return;
  const pct = Math.round(cand.sim * 100);
  preview.innerHTML = `<div class="def-compare" style="margin:0">
    <div class="def-box"><div class="def-label">Entrée orpheline (conservée)</div>
      <div class="article-html">${preview.dataset.orphelinHtml || ''}</div></div>
    <div class="def-box"><div class="def-label">Candidat ${cand.id} (sim. ${pct} %)</div>
      <div class="article-html">${cand.html || '<em>vide</em>'}</div></div>
  </div>
  <div class="sim-bar ${simClass(cand.sim)}" style="margin-top:4px">
    <div class="sim-fill" style="width:${pct}%"></div></div>`;
}

// ── Rendu des orphelins ──────────────────────────────────────────────────────
function renderOrphelins() {
  const sec = document.getElementById('section-orphelins');

  const absorbed  = DATA.orphelins.filter(o => o.auto_absorbed);
  const toDecide  = DATA.orphelins.filter(o => !o.auto_absorbed);

  sec.innerHTML = '<h2>Orphelins (' + toDecide.length + ' à décider)</h2>'
    + '<p style="font-size:.82rem;color:#555">Ces entrées étaient dans <code>corrections.csv</code> mais sont absentes du nouveau _04.html comme entrée autonome.</p>';

  // Bandeau des cas absorbés (auto-résolus)
  if (absorbed.length > 0) {
    let absHtml = `<div style="background:#f3e5f5;border:1px solid #ce93d8;border-radius:6px;padding:.8rem 1rem;margin-bottom:1.2rem">
      <strong style="color:#6a1b9a">✔ ${absorbed.length} entrée(s) absorbée(s) automatiquement</strong>
      <p style="font-size:.8rem;color:#555;margin:.3rem 0 .5rem">Ces mots ont été intégrés comme extension d'une entrée parente dans le nouveau DiSBIAC — la correction est de fait appliquée. Suppression automatique de corrections.csv.</p>
      <details><summary style="cursor:pointer;font-size:.78rem;color:#6a1b9a">Détail</summary><ul style="font-size:.8rem;margin:.4rem 0 0 1rem">`;
    absorbed.forEach(o => {
      absHtml += `<li><strong dir="rtl">${o.mot_ar}</strong> <span style="color:#888">(${o.id})</span> → intégré dans <strong>${o.auto_absorbed}</strong>
        <div class="article-html" style="margin:.3rem 0 .5rem">${o.html}</div></li>`;
    });
    absHtml += `</ul></details></div>`;
    sec.insertAdjacentHTML('beforeend', absHtml);
    // Enregistrer auto-delete pour export (sans éléments DOM case-*)
    absorbed.forEach(o => { decisions[o.id] = { type: 'delete' }; });
    updateProgress();
  }

  toDecide.forEach(o => {
    const id = o.id;
    const meta = (o.racine_decidee || o.type_forme || o.notes)
      ? `<div class="corr-meta">
          <span><span class="label">√ </span>${o.racine_decidee || '—'}</span>
          <span><span class="label">type </span>${o.type_forme || '—'}</span>
          ${o.notes ? `<span><span class="label">notes </span>${o.notes.substring(0,120)}…</span>` : ''}
         </div>` : '';

    let candidatsBlock = '';
    if (o.candidats && o.candidats.length > 0) {
      candidatsBlock += `<div style="background:#fff8e1;border:1px solid #ffe082;border-radius:4px;padding:.6rem;margin:.5rem 0;font-size:.8rem">
        <strong>⚠ ${o.candidats.length} candidat(s) trouvé(s) dans le nouveau HTML</strong>
        <select class="cand-select" id="sel-${id}" style="display:block;margin:.4rem 0"
          data-cands='${JSON.stringify(o.candidats.map(c=>({id:c.id,sim:c.sim,html:c.html,def_text:c.def_text,sub_entry:c.sub_entry,merger_with:c.merger_with})))}'
          onchange="updateOrphelinPreview('${id}', this)">`;
      o.candidats.forEach((cand, ci) => {
        const mergerNote = (cand.merger_with && cand.merger_with.length > 0)
          ? ` ⚠ FUSION avec ${cand.merger_with.join(', ')}`
          : '';
        const label = cand.mot_match
          ? `✓ même mot — ${cand.id} (sim. déf. ${Math.round(cand.sim*100)} %)${mergerNote}`
          : `~ sim. ${Math.round(cand.sim*100)} % — ${cand.id}${mergerNote}`;
        candidatsBlock += `<option value="${ci}">${label}</option>`;
      });
      candidatsBlock += `</select>`;
      const first = o.candidats[0];
      candidatsBlock += `<div id="preview-${id}" data-orphelin-html="${(o.html||'').replace(/"/g,'&quot;')}" style="margin-top:.4rem">`;
      candidatsBlock += `<div class="def-compare" style="margin:0">
        <div class="def-box"><div class="def-label">Entrée orpheline (corrections.csv)</div>
          <div class="article-html">${o.html || (o.lexical_entry ? o.lexical_entry : '<em>vide</em>')}</div></div>
        <div class="def-box"><div class="def-label">Candidat ${first.id} (sim. ${Math.round(first.sim*100)} %)</div>
          <div class="article-html">${first.html || '<em>vide</em>'}</div></div>
      </div>
      <div class="sim-bar ${simClass(first.sim)}" style="margin-top:4px"><div class="sim-fill" style="width:${Math.round(first.sim*100)}%"></div></div>`;
      candidatsBlock += `</div></div>`;
      if (first.merger_with && first.merger_with.length > 0) {
        candidatsBlock += `<div style="background:#fff3e0;border:1px solid #ffb74d;border-radius:4px;padding:.5rem .7rem;margin:.4rem 0;font-size:.8rem">
          <strong>⚠ Fusion détectée</strong> : le candidat <code>${first.id}</code> est déjà la cible de 
          <strong>${first.merger_with.join(', ')}</strong> dans corrections.csv.<br>
          Cette entrée orpheline et ces anciennes entrées fusionnent en une seule dans le nouveau DiSBIAC.<br>
          <em>Action suggérée : Transférer (les deux anciennes entrées seront remplacées par ${first.id}).</em>
        </div>`;
      }
    } else {
      candidatsBlock = `<div style="font-size:.78rem;color:#888;font-style:italic;margin:.3rem 0">Aucun candidat trouvé dans le nouveau HTML → probablement supprimé.</div>`;
      if (o.auto_delete) setTimeout(() => setDecision(id, 'delete', null), 0);
    }

    const hasCandidat = o.candidats && o.candidats.length > 0;
    const absentNote = hasCandidat
      ? `<em>(absent comme entrée autonome)</em>`
      : `<em>(absent du HTML)</em>`;
    const block = `<div class="case" id="case-${id}">
      <div class="case-header">
        <span class="mot-ar">${o.mot_ar}</span>
        <div class="ids"><div>ID : <strong>${id}</strong> ${absentNote}</div></div>
        <span class="decision-badge"></span>
      </div>
      ${meta}
      ${candidatsBlock}
      <details style="margin:.4rem 0"><summary style="cursor:pointer;font-size:.78rem;color:#2980b9">Voir l'entrée complète (corrections.csv)</summary>
        <div class="col" style="margin-top:.4rem"><div class="article-html">${o.html}</div></div>
      </details>
      <div class="actions">
        ${hasCandidat ? `<button class="btn-transfer" onclick="setDecision('${id}','transfer', orphelinCandId('${id}'))">✅ Transférer vers le candidat sélectionné</button>` : ''}
        <button class="btn-keep"   onclick="setDecision('${id}','keep',null)">📌 Garder comme archive</button>
        <button class="btn-delete" onclick="setDecision('${id}','delete',null)">🗑 Supprimer définitivement</button>
        <button class="btn-reset"  onclick="resetDecision('${id}')">↩ Réinitialiser</button>
      </div>
    </div>`;
    sec.insertAdjacentHTML('beforeend', block);

    // Pré-cocher : delete si pas de candidat, sinon laisser à l'utilisateur
    if (!hasCandidat) {
      setDecision(id, 'delete', null);
    }
  });
}

// ── Export ───────────────────────────────────────────────────────────────────
function exportDecisions() {
  const btn = document.getElementById('btn-export');
  btn.disabled = true;
  btn.textContent = '⏳ Envoi en cours…';
  fetch('/submit_decisions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(decisions)
  })
  .then(r => r.json())
  .then(() => {
    document.body.innerHTML = `
      <div style="text-align:center;padding:4rem;font-family:Georgia,serif;background:#f4f1eb;min-height:100vh">
        <div style="font-size:4rem">✔</div>
        <h1 style="color:#27ae60;margin:.5rem 0">Décisions enregistrées</h1>
        <p style="font-size:1.05rem;color:#555">Le pipeline continue automatiquement.</p>
        <p style="font-size:.9rem;color:#aaa;margin-top:2rem">Vous pouvez fermer cet onglet.</p>
      </div>`;
  })
  .catch(err => {
    btn.disabled = false;
    btn.textContent = '✔ Envoyer les décisions';
    alert('Erreur lors de l\'envoi : ' + err);
  });
}

// ── Init ─────────────────────────────────────────────────────────────────────
renderAmbigus();
renderOrphelins();
updateProgress();
</script>
</body>
</html>
"""

if __name__ == '__main__':
    main()
