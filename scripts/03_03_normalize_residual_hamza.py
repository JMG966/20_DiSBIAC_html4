#!/usr/bin/env python3
"""
03c_normalize_residual_hamza.py
================================

Normalise les caractères résiduels U+0027 ' et U+2018 ' → ʾ U+02BE (hamza DIN)
dans les <strong>.

Contexte
--------
Après 03b, les ayin (U+201B → ʿ) et hamza typographiques (U+2019 → ʾ)
sont normalisés. Restent U+0027 (ASCII apostrophe) et U+2018 (LEFT SINGLE
QUOTATION MARK), tous des hamza résiduels.

Cascade de résolution
---------------------
    1. Titres « Séquence XY » / « Séquences {X,w/y} » :
       remplacement direct → ʾ (position alphabétique DIN confirme).
    2. <strong> avec arabe :
       a) Remplacement systématique U+0027/U+2018 → ʾ si le nombre de
          hamza dans l'arabe ≥ nombre de caractères ambigus.
       b) Sinon, alignement lettre à lettre arabe↔translittération :
          chaque consonne arabe est appariée à sa translittération ;
          hamza arabe → ʾ, ayin arabe → ʿ.
    3. <strong> sans arabe et hors Séquence :
       remplacement systématique → ʾ.
    4. Si aucune méthode ne résout → CSV, pas de modification.

I/O
---
    IN  : docs/20260318_DiSBIAC_03b.html
    OUT : docs/20260318_DiSBIAC_03c.html
    CSV : travail/03c_normalize_residual_hamza.csv
"""

import csv
import re
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

HTML_IN  = Path('docs/20260318_DiSBIAC_03b.html')
HTML_OUT = Path('docs/20260318_DiSBIAC_03c.html')
CSV_OUT  = Path('travail/03c_normalize_residual_hamza.csv')

# ── Constantes ───────────────────────────────────────────────────────

HAMZA_DIN = '\u02BE'  # ʾ
AYIN_DIN  = '\u02BF'  # ʿ

AMBIGUOUS = {'\u0027', '\u2018'}          # caractères à résoudre
HAMZA_AR  = set('\u0621\u0623\u0625\u0624\u0626\u0622')  # ء أ إ ؤ ئ آ
AYIN_AR   = '\u0639'                       # ع

# Diacritiques arabes (à ignorer pour le squelette consonantique)
AR_DIACRITICS = set(chr(c) for c in range(0x064B, 0x0660)) | {'\u0670', '\u0640'}
AR_ALEF = '\u0627'  # ا (voyelle, pas une consonne)

AR_CHAR  = re.compile(r'[\u0600-\u06FF]')
AR_START = re.compile(r'^[\u0600-\u06FF]')
AR_RUN   = re.compile(r'[\u0600-\u06FF\u064B-\u065F\u0670\u0640]+')

# Consonnes de translittération DIN 31635
TRANSLIT_CONSONANTS = (
    set('btdrzsfqklmnh')
    | {'\u1E6F', '\u01E7', '\u1E25', '\u1E2B', '\u1E0F', '\u0161',
       '\u1E63', '\u1E0D', '\u1E6D', '\u1E93', '\u0121', '\u1E97',
       'w', 'y', HAMZA_DIN, AYIN_DIN}
)


# ── Helpers ──────────────────────────────────────────────────────────

def build_entry_index(soup: BeautifulSoup) -> dict:
    """id(toplevel_tag) → texte du dernier <p> arabe précédant."""
    body = soup.find('body') or soup
    index = {}
    last_ar = '(non trouvé)'
    for c in body.children:
        if isinstance(c, Tag):
            index[id(c)] = last_ar
            if c.name == 'p':
                txt = c.get_text(separator=' ', strip=True)
                if AR_START.match(txt):
                    last_ar = txt
    return index


def get_toplevel_ancestor(node, body) -> Tag:
    """Remonte jusqu'à l'enfant direct du body."""
    a = node
    while a.parent and a.parent is not body:
        a = a.parent
    return a


def _has_ambiguous(text: str) -> bool:
    return any(c in text for c in AMBIGUOUS)


def _count_ambiguous(text: str) -> int:
    return sum(1 for c in text if c in AMBIGUOUS)


def _count_ar_hamza(text: str) -> int:
    return sum(1 for c in text if c in HAMZA_AR)


def _has_arabic(text: str) -> bool:
    return bool(AR_CHAR.search(text))


def _replace_in_strong(strong: Tag, targets: set, repl: str) -> int:
    """Remplace targets dans tous les nœuds texte du <strong>. Retourne le compte."""
    n = 0
    for node in list(strong.find_all(string=True)):
        txt = str(node)
        new = txt
        for ch in targets:
            if ch in new:
                n += new.count(ch)
                new = new.replace(ch, repl)
        if new != txt:
            node.replace_with(NavigableString(new))
    return n


def _extract_ar_consonants(ar_text: str) -> list[str]:
    """Squelette consonantique arabe (sans diacritiques ni alef voyelle)."""
    return [c for c in ar_text if c not in AR_DIACRITICS and c != AR_ALEF]


# ── Alignement lettre à lettre ───────────────────────────────────────

def _align_segment(ar_cons: list[str], tr_segment: str) -> str | None:
    """
    Aligne consonnes arabes avec un segment de translittération.
    Remplace les caractères ambigus selon la consonne arabe correspondante.
    Retourne le segment corrigé, ou None si l'alignement échoue.
    """
    result = list(tr_segment)
    ai = 0
    for ti in range(len(result)):
        c = result[ti]
        if c in TRANSLIT_CONSONANTS or c in AMBIGUOUS:
            if ai >= len(ar_cons):
                return None
            ar_c = ar_cons[ai]
            if c in AMBIGUOUS:
                if ar_c in HAMZA_AR:
                    result[ti] = HAMZA_DIN
                elif ar_c == AYIN_AR:
                    result[ti] = AYIN_DIN
                else:
                    return None
            ai += 1
    return ''.join(result)


def _try_letter_by_letter(strong: Tag) -> bool:
    """
    Alignement lettre à lettre : pour chaque segment de translittération
    contenant un caractère ambigu, aligner avec le segment arabe précédent.
    Retourne True si tous les ambigus ont été résolus.
    """
    all_resolved = True
    last_ar_word = None

    for node in list(strong.descendants):
        if not isinstance(node, NavigableString):
            continue

        text = str(node)

        # Découper en segments arabes / non-arabes
        parts = re.split(r'([\u0600-\u06FF\u064B-\u065F\u0670\u0640]+)', text)
        new_parts = []
        modified = False

        for part in parts:
            if AR_CHAR.search(part):
                last_ar_word = part
                new_parts.append(part)
            elif _has_ambiguous(part) and last_ar_word is not None:
                ar_cons = _extract_ar_consonants(last_ar_word)
                aligned = _align_segment(ar_cons, part)
                if aligned is not None and not _has_ambiguous(aligned):
                    new_parts.append(aligned)
                    modified = True
                else:
                    new_parts.append(part)
                    all_resolved = False
            else:
                new_parts.append(part)
                if _has_ambiguous(part):
                    all_resolved = False

        if modified:
            new_text = ''.join(new_parts)
            node.replace_with(NavigableString(new_text))

    return all_resolved


# ── Fonction principale ──────────────────────────────────────────────

def normalize_residual_hamza(soup: BeautifulSoup) -> tuple[list[dict], dict]:
    records = []
    stats = {'séquence': 0, 'systématique': 0, 'lettre_à_lettre': 0, 'non_résolu': 0}
    body = soup.find('body') or soup
    entry_index = build_entry_index(soup)

    for strong in soup.find_all('strong'):
        full = strong.get_text(separator=' ', strip=False)
        if not _has_ambiguous(full):
            continue

        ancestor = get_toplevel_ancestor(strong, body)
        entree = entry_index.get(id(ancestor), '(non trouvé)')
        avant = full
        n_ambig = _count_ambiguous(full)

        # ── Niveau 1 : Séquences ──
        if full.strip().startswith('Séquence'):
            n = _replace_in_strong(strong, AMBIGUOUS, HAMZA_DIN)
            records.append({
                'entree_lexicale': entree,
                'operation': 'séquence→ʾ',
                'statut': f'{n} remplacé(s)',
                'avant': avant,
                'après': strong.get_text(separator=' ', strip=False),
            })
            stats['séquence'] += 1
            continue

        # ── Niveau 2 : avec arabe ──
        if _has_arabic(full):
            n_hamza = _count_ar_hamza(full)
            if n_hamza >= 1:
                # 2a : systématique
                n = _replace_in_strong(strong, AMBIGUOUS, HAMZA_DIN)
                records.append({
                    'entree_lexicale': entree,
                    'operation': 'systématique→ʾ',
                    'statut': f'{n} remplacé(s)',
                    'avant': avant,
                    'après': strong.get_text(separator=' ', strip=False),
                })
                stats['systématique'] += 1
                continue

            # 2b : lettre à lettre
            if _try_letter_by_letter(strong):
                records.append({
                    'entree_lexicale': entree,
                    'operation': 'lettre-à-lettre',
                    'statut': 'résolu',
                    'avant': avant,
                    'après': strong.get_text(separator=' ', strip=False),
                })
                stats['lettre_à_lettre'] += 1
                continue
        else:
            # Pas d'arabe, pas Séquence → systématique
            n = _replace_in_strong(strong, AMBIGUOUS, HAMZA_DIN)
            records.append({
                'entree_lexicale': entree,
                'operation': 'systématique→ʾ (sans arabe)',
                'statut': f'{n} remplacé(s)',
                'avant': avant,
                'après': strong.get_text(separator=' ', strip=False),
            })
            stats['systématique'] += 1
            continue

        # ── Niveau 3 : non résolu ──
        records.append({
            'entree_lexicale': entree,
            'operation': 'NON_RÉSOLU',
            'statut': f'{n_ambig} ambigu(s)',
            'avant': avant,
            'après': '',
        })
        stats['non_résolu'] += 1

    return records, stats


def main():
    html = HTML_IN.read_text(encoding='utf-8')
    soup = BeautifulSoup(html, 'html.parser')

    records, stats = normalize_residual_hamza(soup)

    HTML_OUT.write_text(str(soup), encoding='utf-8')

    CSV_OUT.parent.mkdir(exist_ok=True)
    with CSV_OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(
            f,
            fieldnames=['entree_lexicale', 'operation', 'statut', 'avant', 'après'],
            quoting=csv.QUOTE_ALL,
        )
        w.writeheader()
        w.writerows(records)

    total = sum(stats.values())
    print(f"03c | séquence             : {stats['séquence']}")
    print(f"03c | systématique         : {stats['systématique']}")
    print(f"03c | lettre-à-lettre      : {stats['lettre_à_lettre']}")
    print(f"03c | non résolu (CSV)     : {stats['non_résolu']}")
    print(f"03c | total <strong> traités: {total}")


if __name__ == '__main__':
    main()
