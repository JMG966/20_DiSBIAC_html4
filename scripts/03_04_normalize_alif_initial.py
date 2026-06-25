#!/usr/bin/env python3
"""
03d_normalize_alif_initial.py
==============================

Normalise les combinaisons alif-voyelle dans les <strong>.

Règle 1 (principe) : en cas de différence de hamza initial entre arabe et
                     translittération, l'arabe a raison.

Règle 2 : TOUS les alif-fatha (اَ = U+0627 + U+064E) du document sont
          transformés en alif simple (ا = U+0627) : la fatha sur l'alif
          ordinaire est une erreur orthographique systématique.

Règle 3 : alif-kasra initial (اِ = U+0627 + U+0650, PAS إ U+0625) dans un
          mot arabe → le ʾ de translittération disparaît :
          ʾi → i,  ʾī → ī.

Règle 4 : alif-kasra-ya initial (اِي = U+0627 + U+0650 + U+064A) →
          ʾī → ī.  (sous-cas de R3, prioritaire)

Règle 5 : alif-damma-waw initial (اُو = U+0627 + U+064F + U+0648) →
          ʾū → ū.

Précisions
----------
- R2 est appliquée globalement à tous les nœuds texte du document.
- R3/R4/R5 sont appliquées uniquement dans les éléments <strong>,
  en repérant le mot arabe initial qui précède la translittération.
- L'appariement arabe↔translittération est fait par split sur les
  runs arabes ; la correction s'applique au premier ʾ qui débute un
  mot dans le segment non-arabe suivant immédiatement le mot arabe.
- إ (U+0625, alif-hamza-below = hamzat al-qat') est explicitement
  exclu : il conserve son ʾ de translittération.

I/O
---
    IN  : docs/20260318_DiSBIAC_03c.html
    OUT : docs/20260318_DiSBIAC_03d.html
    CSV : travail/03d_normalize_alif_initial.csv
"""

import csv
import re
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

HTML_IN  = Path('docs/20260318_DiSBIAC_03c.html')
HTML_OUT = Path('docs/20260318_DiSBIAC_03d.html')
CSV_OUT  = Path('travail/03d_normalize_alif_initial.csv')

# ── Constantes ────────────────────────────────────────────────────────────────

HAMZA_DIN = '\u02BE'   # ʾ  (DIN 31635)
AR_SPLIT  = re.compile(r'([\u0600-\u06FF\u064B-\u065F\u0670\u0640]+)')
AR_START  = re.compile(r'^[\u0600-\u06FF]')

# Début de "mot" dans un segment non-arabe : sauter espaces + ponctuation,
# en s'arrêtant avant tout \w (Latin) ou ʾ/ʿ.
WORD_START = re.compile(r'[^\w\u02BE\u02BF]*')


# ── Helpers ───────────────────────────────────────────────────────────────────

def _rule_for_ar(ar_word: str) -> str | None:
    """Retourne 'R4', 'R5', 'R3' ou None selon l'initiale du mot arabe."""
    if ar_word.startswith('\u0627\u0650\u064A'):   # اِي
        return 'R4'
    if ar_word.startswith('\u0627\u064F\u0648'):   # اُو
        return 'R5'
    if ar_word.startswith('\u0627\u0650'):          # اِ (hors اِي)
        return 'R3'
    return None


def _vowel_ok(rule: str, after: str) -> bool:
    """Vérifie que le caractère qui suit ʾ est compatible avec la règle."""
    if not after:
        return False
    c = after[0]
    if rule == 'R3':
        return c in ('i', '\u012B')   # i ou ī
    if rule == 'R4':
        return c == '\u012B'          # ī seulement
    if rule == 'R5':
        return c == '\u016B'          # ū seulement
    return False


def build_entry_index(soup: BeautifulSoup) -> dict:
    """id(toplevel_tag) → texte du dernier <p> arabe précédant."""
    body = soup.find('body') or soup
    index: dict = {}
    last_ar = '(non trouvé)'
    for c in body.children:
        if isinstance(c, Tag):
            index[id(c)] = last_ar
            if c.name == 'p':
                txt = c.get_text(separator=' ', strip=True)
                if AR_START.match(txt):
                    last_ar = txt
    return index


def get_toplevel_ancestor(node: Tag, body: Tag) -> Tag:
    """Remonte jusqu'à l'enfant direct du body."""
    a = node
    while a.parent and a.parent is not body:
        a = a.parent
    return a


# ── Règle 2 ───────────────────────────────────────────────────────────────────

def apply_r2_globally(soup: BeautifulSoup) -> int:
    """
    Règle 2 : remplace اَ (U+0627 + U+064E) → ا (U+0627)
    dans TOUS les nœuds texte du document.
    Retourne le nombre d'occurrences remplacées.
    """
    total = 0
    TARGET = '\u0627\u064E'
    REPL   = '\u0627'
    for node in soup.find_all(string=True):
        txt = str(node)
        if TARGET in txt:
            n    = txt.count(TARGET)
            total += n
            node.replace_with(NavigableString(txt.replace(TARGET, REPL)))
    return total


# ── Règles 3 / 4 / 5 ─────────────────────────────────────────────────────────

def apply_r3r5_in_strong(strong: Tag) -> list[dict]:
    """
    Règles 3, 4, 5 : suppression du ʾ initial dans la translittération
    lorsque le mot arabe précédent a une initiale اِ / اِي / اُو.

    Fonctionne nœud par nœud mais conserve le contexte arabe en mémoire
    entre les nœuds (pour les <strong> dont le contenu est réparti sur
    plusieurs NavigableString).

    Retourne la liste des enregistrements de modifications.
    """
    changes: list[dict] = []
    last_ar_word: str | None = None

    for node in list(strong.find_all(string=True)):
        text = str(node)
        parts    = AR_SPLIT.split(text)   # [non-AR, AR, non-AR, AR, ...]
        new_parts = list(parts)

        for j, part in enumerate(parts):
            if j % 2 == 1:          # segment arabe
                last_ar_word = part
            else:                   # segment non-arabe
                if last_ar_word is None:
                    continue
                rule = _rule_for_ar(last_ar_word)
                if rule is None:
                    continue

                # Chercher ʾ au début du premier mot du segment
                m  = WORD_START.match(part)
                ws = m.end() if m else 0

                if ws < len(part) and part[ws] == HAMZA_DIN:
                    after = part[ws + 1:]
                    if _vowel_ok(rule, after):
                        new_parts[j] = part[:ws] + part[ws + 1:]
                        changes.append({
                            'règle': rule,
                            'ar':    last_ar_word,
                            'avant': part[:60],
                            'après': new_parts[j][:60],
                        })

        new_text = ''.join(new_parts)
        if new_text != text:
            node.replace_with(NavigableString(new_text))

    return changes


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    html = HTML_IN.read_text(encoding='utf-8')
    soup = BeautifulSoup(html, 'lxml')
    body = soup.find('body') or soup
    entry_index = build_entry_index(soup)

    all_records: list[dict] = []
    stats: dict[str, int] = {'R2': 0, 'R3': 0, 'R4': 0, 'R5': 0}

    # ── Règle 2 (globale) ────────────────────────────────────────────────────
    n_r2 = apply_r2_globally(soup)
    stats['R2'] = n_r2
    all_records.append({
        'règle':  'R2',
        'entree': '(global)',
        'ar':     'اَ→ا',
        'avant':  'اَ (U+0627+U+064E)',
        'après':  'ا (U+0627)',
        'n':      n_r2,
    })

    # ── Règles 3 / 4 / 5 (par <strong>) ─────────────────────────────────────
    for strong in soup.find_all('strong'):
        ancestor = get_toplevel_ancestor(strong, body)
        entree   = entry_index.get(id(ancestor), '(non trouvé)')

        changes = apply_r3r5_in_strong(strong)
        for ch in changes:
            rule = ch['règle']
            stats[rule] += 1
            all_records.append({
                'règle':  rule,
                'entree': entree[:100],
                'ar':     ch['ar'],
                'avant':  ch['avant'],
                'après':  ch['après'],
                'n':      1,
            })

    # ── Écriture HTML ────────────────────────────────────────────────────────
    HTML_OUT.write_text(str(soup), encoding='utf-8')

    # ── Écriture CSV ─────────────────────────────────────────────────────────
    CSV_OUT.parent.mkdir(exist_ok=True)
    with CSV_OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(
            f,
            fieldnames=['règle', 'entree', 'ar', 'avant', 'après', 'n'],
            quoting=csv.QUOTE_ALL,
        )
        w.writeheader()
        w.writerows(all_records)

    # ── Rapport ──────────────────────────────────────────────────────────────
    total = stats['R2'] + stats['R3'] + stats['R4'] + stats['R5']
    print(f"03d | R2 (اَ→ا, global)       : {stats['R2']:4d} occurrences")
    print(f"03d | R3 (اِ → ʾi/ī→i/ī)     : {stats['R3']:4d} <strong>")
    print(f"03d | R4 (اِي → ʾī→ī)        : {stats['R4']:4d} <strong>")
    print(f"03d | R5 (اُو → ʾū→ū)        : {stats['R5']:4d} <strong>")
    print(f"03d | Total corrections        : {total:4d}")
    print(f"03d | Écrit                    : {HTML_OUT}")
    print(f"03d | CSV                      : {CSV_OUT}  ({len(all_records)} lignes)")


if __name__ == '__main__':
    main()
