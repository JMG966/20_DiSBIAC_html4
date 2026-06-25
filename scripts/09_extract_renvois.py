#!/usr/bin/env python3
"""
06_extract_renvois.py
=====================
Extrait les renvois inter-séquences depuis le fichier HTML balisé+nav.
Produit les_refs/renvois.json.

Usage : python3 scripts/06_extract_renvois.py [docs/fichier_05.html]
        (sans argument : cherche le *_05.html le plus récent dans docs/)

Sources exploitées :
  1. <div class="renvois"> avec en-tête explicite
     "Renvois vers X" (ou "vers la séquence X") → chaque lexical_entry contenu
     = un renvoi de la séquence courante vers la séquence X.

  2. <p class="ref-flottante"> contenant <em>cf. séq.</em>
     → renvoi de l'entrée courante vers la séquence nommée.

  3. <p class="ref-flottante"> contenant √radical
     → renvoi de type "racine" (pour information, sans cible_seq_id).

  4. <p class="lexical_entry_header"> contenant "voir séq." ou "cf. séq."
     → renvoi supplémentaire depuis l'en-tête d'entrée.

Port de 19_DiSBIAC_html3/scripts/05_extract_renvois.py vers 20_DiSBIAC_html4.
Modifications :
  • SRC pointe vers *_05.html (au lieu de *_nav.html)
  • SRC auto-détecté si absent en argument (dernier *_05.html de docs/)
"""

import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

# ─── Chemins ───────────────────────────────────────────────────────────────────
BASE = Path(__file__).parent.parent
OUT  = BASE / "les_refs" / "renvois.json"


def find_src() -> Path:
    """Retourne le fichier *_05.html le plus récent dans docs/, ou lève une erreur."""
    candidates = sorted((BASE / "docs").glob("*_05.html"), key=lambda p: p.stat().st_mtime)
    if not candidates:
        print("Erreur : aucun fichier *_05.html trouvé dans docs/", file=sys.stderr)
        sys.exit(1)
    return candidates[-1]


# ─── Nettoyage de texte ─────────────────────────────────────────────────────────

def clean(s: str) -> str:
    """Supprime soft-hyphens, normalise les espaces, NFC.
    Normalise aussi les variantes de translittération dans les labels."""
    s = s.replace('\u00AD', '')     # soft hyphen
    s = s.replace('\u00A0', ' ')    # NBSP → espace ordinaire
    s = re.sub(r'\s+', ' ', s)
    s = unicodedata.normalize('NFC', s)
    return s.strip()


def norm_label(label: str) -> str:
    """Normalise un label de séquence pour la mise en correspondance.
    ğ (U+011F, breve) → ǧ (U+01E7, caron) pour ج.
    """
    if not label:
        return label
    label = label.replace('\u011F', '\u01E7')   # ğ → ǧ
    return unicodedata.normalize('NFC', label)


def text_of(tag) -> str:
    return clean(tag.get_text())


# ─── Extraction du label de séquence ───────────────────────────────────────────

def seq_label_from_header(header_text: str) -> str:
    """
    'Séquence bl'       → 'bl'
    'Séquences {ṭ,w/y}' → '{ṭ,w/y}'
    """
    t = clean(header_text)
    m = re.match(r'Séquences?\s+(.+)$', t, re.IGNORECASE)
    return m.group(1).strip() if m else t


def renvois_header_target(header_text: str):
    """
    'Renvois vers la séquence bl' → 'bl'
    'Renvois vers la séq. bl'     → 'bl'
    'Renvois vers bl'             → 'bl'
    'Renvois'                     → None
    'Autres renvois'              → None
    """
    t = clean(header_text)
    m = re.search(r'vers(?:\s+la\s+s[eé]q(?:uence)?\.?)?\s+(.+)$', t, re.IGNORECASE)
    if m:
        label = clean(m.group(1)).rstrip('.,;')
        # Supprimer les qualificatifs de sens (ex. "ḫṭ, sens 9" → "ḫṭ")
        label = re.sub(r',?\s*sens\s+\d+\b.*$', '', label, flags=re.IGNORECASE).strip().rstrip('.,;')
        # Supprimer les numéros de footnote collés (ex. "šk135On trouvera..." → "šk")
        label = re.sub(r'\d.*$', '', label).strip().rstrip('.,;')
        return label or None
    return None


# ─── Navigation DOM ────────────────────────────────────────────────────────────

def parent_entry_id(tag):
    """ID du div.lexical_entry ancêtre le plus proche."""
    for ancestor in tag.parents:
        if isinstance(ancestor, Tag) and ancestor.name == 'div':
            cls = ancestor.get('class') or []
            if 'lexical_entry' in cls:
                return ancestor.get('id')
    return None


def parent_seq_id(tag):
    """ID du div.sequence ancêtre le plus proche."""
    for ancestor in tag.parents:
        if isinstance(ancestor, Tag) and ancestor.name == 'div':
            cls = ancestor.get('class') or []
            if 'sequence' in cls:
                return ancestor.get('id')
    return None


def extract_section_qualifier(text_after_label: str) -> str:
    """Élicite le qualificatif de section «...» qui suit immédiatement un label de séquence.
    Ex : ',« Renvois »' → 'Renvois'
    """
    m = re.search(r'[,\s]*[«""]\s*([^»""]{1,40})\s*[»""]', text_after_label[:100])
    return clean(m.group(1)) if m else ''


# ─── Extraction des cibles dans un <p class="ref-flottante"> ─────────────────────

def extract_rf_targets(p):
    """
    Retourne une liste de dicts {type, cible_label, snippet, cible_section} pour
    chaque cible identifiable dans un tag <p class="ref-flottante">.
    """
    results = []
    full = text_of(p)

    # — cf. séq. X  (em suivi de strong dans l'arbre DOM) —
    for em in p.find_all('em'):
        em_t = clean(em.get_text())
        if 'cf.' in em_t.lower() and 'séq' in em_t.lower():
            # chercher le prochain <strong> frère
            nxt = em.next_sibling
            while nxt and isinstance(nxt, NavigableString):
                nxt = nxt.next_sibling
            if nxt and isinstance(nxt, Tag) and nxt.name == 'strong':
                label = clean(nxt.get_text())
                if label:
                    after = full[full.find(label) + len(label):] if label in full else ''
                    results.append({
                        'type': 'cf-seq',
                        'cible_label': label,
                        'snippet': full[:200],
                        'cible_section': extract_section_qualifier(after),
                    })
                    continue
            # fallback : extraire depuis le texte brut
            m = re.search(r'cf\.\s*séq\.\s*([^\s,;«»"()\n]+)', full)
            if m:
                after = full[m.end():]
                results.append({
                    'type': 'cf-seq',
                    'cible_label': clean(m.group(1)).rstrip('.,;'),
                    'snippet': full[:200],
                    'cible_section': extract_section_qualifier(after),
                })

    # — √radical —
    for m in re.finditer(r'√\s*([^\s–\-,;«»"()\n]{1,20})', full):
        results.append({
            'type': 'racine',
            'cible_label': '√' + clean(m.group(1)).rstrip('.,;'),
            'snippet': full[:200],
            'cible_section': '',
        })

    return results


# ─── Extraction supplémentaire dans lexical_entry_header ───────────────────────

VOIR_SEQ_PATTERNS = [
    (r'voir\s+séq\.?\s+(?!inv[.,\s])([^\s,;«»"().]{1,30})',  'voir-seq'),
    (r'cf\.?\s+séq\.?\s+(?!inv[.,\s])([^\s,;«»"().]{1,30})', 'cf-seq'),
    (r'→\s*séq\.?\s+([^\s,;«»"().]{1,30})',                   'arrow-seq'),
]


def _next_label_sibling(em_tag):
    """Cherche le label de séquence dans les frères suivants d'un <em>."""
    node = em_tag.next_sibling
    while node and isinstance(node, NavigableString):
        stripped = re.sub(r'[.\s]', '', str(node))
        if stripped:
            label = clean(str(node)).strip('., ')
            if label and len(label) <= 20 and label not in (')', '(', 'sens', 'inverse'):
                return label
            return None
        node = node.next_sibling
    if node and isinstance(node, Tag) and node.name == 'strong':
        label = clean(node.get_text()).strip('., ')
        if label and len(label) <= 30 and label not in (')', '(', 'sens', 'inverse'):
            return label
    return None


def extract_leh_targets(p):
    """
    Retourne une liste de dicts pour un <p class="lexical_entry_header">
    contenant des références explicites à d'autres séquences.
    """
    results = []
    full = text_of(p)

    # ── Approche DOM pour les séquences inverses ───────────────────────────
    for em in p.find_all('em'):
        em_t = clean(em.get_text())
        if 'séq' in em_t.lower() and 'inv' in em_t.lower():
            label = _next_label_sibling(em)
            if label:
                ptype = 'cf-inv-seq' if re.search(r'cf\.?', em_t, re.IGNORECASE) else 'voir-inv-seq'
                results.append({
                    'type': ptype,
                    'cible_label': label,
                    'snippet': full[:200],
                })

    # ── Regex pour les séquences directes (non-inverses) ──────────────────
    seen_starts = set()
    for pattern, ptype in VOIR_SEQ_PATTERNS:
        for m in re.finditer(pattern, full, re.IGNORECASE):
            start = m.start()
            label = clean(m.group(1)).rstrip('.,;')
            if not label or start in seen_starts:
                continue
            if len(label) > 20 or label in (')', '(', 'sens') or re.search(r'\d{3,}', label):
                continue
            seen_starts.add(start)
            results.append({
                'type': ptype,
                'cible_label': label,
                'snippet': full[:200],
            })
    return results


# ─── Main ──────────────────────────────────────────────────────────────────────

def main(src: Path | None = None):
    if src is None:
        src = Path(sys.argv[1]) if len(sys.argv) > 1 else find_src()
    print(f"Lecture de {src} …")
    html = src.read_text(encoding='utf-8')
    soup = BeautifulSoup(html, 'html.parser')

    # ── 1. Index séquences : label → seq_id ─────────────────────────────────
    index_seq = {}
    for div in soup.find_all('div', class_='sequence'):
        sid = div.get('id', '')
        hdr = div.find('p', class_='sequence_header')
        if hdr and sid:
            label = seq_label_from_header(text_of(hdr))
            index_seq[norm_label(label)] = sid

    # Formes abrégées des séquences uniconsonantiques : '{ḫ,w/y}' → 'ḫw', 'ḫy', 'wḫ', 'yḫ'
    _abbreviated = {}
    for label, sid in list(index_seq.items()):
        m = re.match(r'\{([^,]+),w/y\}', label)
        if m:
            c = norm_label(m.group(1))
            _abbreviated[c + 'w'] = sid
            _abbreviated[c + 'y'] = sid
            _abbreviated['w' + c] = sid
            _abbreviated['y' + c] = sid
    index_seq.update(_abbreviated)

    print(f"  Index séquences : {len(index_seq)} entrées (dont {len(_abbreviated)} abrégées)")

    # Index des textes d'entrées : entry_id → texte court
    entry_texts = {}
    for entry_div in soup.find_all('div', class_='lexical_entry'):
        eid = entry_div.get('id', '')
        if eid:
            hdr = entry_div.find('p', class_='lexical_entry_header')
            if hdr:
                entry_texts[eid] = clean(hdr.get_text(' '))[:150]

    renvois = []
    rv_counter = 0

    def resolve(label, type_ref=None):
        """Retourne le seq_id pour un label, ou None."""
        if not label:
            return None
        nl = norm_label(label)

        sid = index_seq.get(nl)
        if sid:
            return sid

        # Cas 'inverse X'
        m_inv = re.match(r'^inverse\s+(.+)$', nl, re.IGNORECASE)
        if m_inv:
            seq_part = norm_label(m_inv.group(1).strip())
            sid = index_seq.get(seq_part)
            if sid:
                return sid
            sid = index_seq.get(seq_part[::-1])
            if sid:
                return sid

        # Types inverses → inverser le label
        if type_ref in ('voir-inv-seq', 'cf-inv-seq'):
            sid = index_seq.get(nl[::-1])
            if sid:
                return sid

        # Strip suffixes parasites
        cleaned = re.sub(r'[.,;]\s*(sens\s*\d+.*)?$', '', nl).strip()
        if cleaned != nl:
            sid = index_seq.get(cleaned)
            if sid:
                return sid

        cleaned2 = nl.rstrip(' \u2019\u0027')
        if cleaned2 != nl:
            sid = index_seq.get(cleaned2)
            if sid:
                return sid

        # Cas parenthèse : 'fm' → 'f(m)'
        if re.match(r'^f[a-z\u0600-\u06FF]$', nl):
            candidate = nl[0] + '(' + nl[1] + ')'
            sid = index_seq.get(candidate)
            if sid:
                return sid

        # Majuscule initiale
        if nl and nl[0].isupper():
            sid = index_seq.get(nl.lower()) or index_seq.get(nl[0].lower() + nl[1:])
            if sid:
                return sid

        # Label tronqué '{h' → chercher '{h,w/y}'
        if nl.startswith('{') and not nl.endswith('}'):
            for k in index_seq:
                if k.startswith(nl):
                    return index_seq[k]

        return None

    def new_rv(provenance, source_entry, source_seq,
               cible_label, cible_seq_id, **extra) -> dict:
        nonlocal rv_counter
        rv_counter += 1
        return {
            'id': f'rv{rv_counter:05d}',
            'provenance': provenance,
            'source_entry': source_entry,
            'source_entry_text': entry_texts.get(source_entry, '') if source_entry else '',
            'source_seq': source_seq,
            'cible_label': cible_label,
            'cible_seq_id': cible_seq_id,
            **extra,
        }

    # ── 2. div.renvois + div.renvoi_vers ─────────────────────────────────────
    n_rv_explicit = 0
    n_rv_generic  = 0
    seen_entries  = set()

    for div_sub in soup.find_all('div', class_='renvoi_vers'):
        src_seq  = parent_seq_id(div_sub)
        hdr_p    = div_sub.find('p', class_='renvoi_vers_header')
        hdr_text = text_of(hdr_p) if hdr_p else ''
        cible    = renvois_header_target(hdr_text)
        cible_id = resolve(cible) if cible else None
        for entry in div_sub.find_all('div', class_='lexical_entry', recursive=True):
            eid = entry.get('id', '')
            if not eid or eid in seen_entries:
                continue
            seen_entries.add(eid)
            renvois.append(new_rv(
                provenance='div-renvois', source_entry=eid, source_seq=src_seq,
                cible_label=cible, cible_seq_id=cible_id,
                renvois_header=hdr_text, cible_section='Renvois',
            ))
            if cible:
                n_rv_explicit += 1
            else:
                n_rv_generic += 1

    for div_rv in soup.find_all('div', class_='renvois'):
        src_seq  = parent_seq_id(div_rv)
        hdr_p    = div_rv.find('p', class_='renvois_header')
        hdr_text = text_of(hdr_p) if hdr_p else ''
        cible    = renvois_header_target(hdr_text)
        cible_id = resolve(cible) if cible else None

        for entry in div_rv.find_all('div', class_='lexical_entry', recursive=False):
            eid = entry.get('id', '')
            if not eid or eid in seen_entries:
                continue
            seen_entries.add(eid)
            renvois.append(new_rv(
                provenance='div-renvois', source_entry=eid, source_seq=src_seq,
                cible_label=cible, cible_seq_id=cible_id,
                renvois_header=hdr_text, cible_section='Renvois',
            ))
            if cible:
                n_rv_explicit += 1
            else:
                n_rv_generic += 1

        for div_ar in div_rv.find_all('div', class_='autres_renvois'):
            for entry in div_ar.find_all('div', class_='lexical_entry', recursive=True):
                eid = entry.get('id', '')
                if not eid or eid in seen_entries:
                    continue
                seen_entries.add(eid)
                renvois.append(new_rv(
                    provenance='div-renvois', source_entry=eid, source_seq=src_seq,
                    cible_label=None, cible_seq_id=None,
                    renvois_header='Autres renvois', cible_section='Autres renvois',
                ))
                n_rv_generic += 1

    print(f"  div.renvois → {n_rv_explicit + n_rv_generic} renvois")
    print(f"    cible explicite : {n_rv_explicit}")
    print(f"    cible générique : {n_rv_generic}")

    # ── 3. ref-flottante ── (désactivé : hors rubrique Renvois) ─────────────
    # n_rf_cf = 0 ; n_rf_rac = 0

    # ── 4. lexical_entry_header ── (désactivé : hors rubrique Renvois) ──────
    # n_leh = 0

    # ── 5. Résumé ─────────────────────────────────────────────────────────────
    total    = len(renvois)
    resolved = sum(1 for r in renvois if r.get('cible_seq_id'))
    print()
    print(f"  TOTAL       : {total}")
    print(f"  Résolus     : {resolved} ({100*resolved//total if total else 0}%)")
    print(f"  Non résolus : {total - resolved}")

    # ── 6. Écriture JSON ──────────────────────────────────────────────────────
    output = {
        'meta': {
            'source':          str(src),
            'generated':       datetime.now().isoformat(timespec='seconds'),
            'total_renvois':   total,
            'total_sequences': len(index_seq),
            'resolved':        resolved,
            'unresolved':      total - resolved,
        },
        'index_sequences': index_seq,
        'renvois': renvois,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"\n→ Écrit : {OUT}")


if __name__ == '__main__':
    main()
