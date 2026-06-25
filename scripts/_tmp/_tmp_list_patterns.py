#!/usr/bin/env python3
"""
Liste tous les patterns du YAML avec ≥1 consonne fixe.
Trie par longueur de masque, puis par nombre de fixes (desc).
"""
import yaml
import re
import unicodedata

YAML_PATH = 'les_refs/schemas_v2_adapted.yaml'

AR2TR = {
    '\u0621': 'ʾ', '\u0623': 'ʾ', '\u0625': 'ʾ', '\u0624': 'ʾ', '\u0626': 'ʾ',
    '\u0628': 'b', '\u062a': 't', '\u062b': 'ṯ', '\u062c': 'ǧ', '\u062d': 'ḥ',
    '\u062e': 'ḫ', '\u062f': 'd', '\u0630': 'ḏ', '\u0631': 'r', '\u0632': 'z',
    '\u0633': 's', '\u0634': 'š', '\u0635': 'ṣ', '\u0636': 'ḍ', '\u0637': 'ṭ',
    '\u0638': 'ẓ', '\u0639': 'ʿ', '\u063a': 'ġ', '\u0641': 'f', '\u0642': 'q',
    '\u0643': 'k', '\u0644': 'l', '\u0645': 'm', '\u0646': 'n', '\u0647': 'h',
    '\u0648': 'w', '\u064a': 'y', '\u0627': 'ā', '\u0649': 'ā',
}

AR_DIACS = re.compile(r'[\u064e\u064f\u0650\u064b\u064c\u064d\u0652\u0670]')


def expand_shadda(word: str) -> str:
    result = []
    for c in word:
        if c == '\u0651' and result:
            for j in range(len(result) - 1, -1, -1):
                if unicodedata.combining(result[j]) == 0:
                    result.append(result[j])
                    break
        else:
            result.append(c)
    return ''.join(result)


def pattern_to_mask(pattern: str):
    """
    Retourne (mask, n_fixed) depuis un pattern arabe.
    mask = liste de 'R1'|'R2'|'R3'|'R4'|'fx:X' par position consonantique.
    ف→R1, ع→R2, ل→R3 (puis R4 si 2ème ل après R3).
    ء / أ / إ / ؤ / ئ dans les fixes = 'fx:ʾ'.
    ا (alif de prolongation) = 'fx:ā'.
    و / ي en position fixe = 'fx:w' / 'fx:y'.
    """
    p = unicodedata.normalize('NFC', pattern)
    p = expand_shadda(p)
    p = AR_DIACS.sub('', p)
    p = p.replace('\u0629', '')  # ة finale supprimée

    mask = []
    l_count = 0
    for c in p:
        if c not in AR2TR:
            continue
        if c == '\u0641':    # ف → R1
            mask.append('R1')
        elif c == '\u0639':  # ع → R2
            mask.append('R2')
        elif c == '\u0644':  # ل → R3 puis R4
            l_count += 1
            mask.append('R3' if l_count == 1 else 'R4')
        else:
            mask.append(f'fx:{AR2TR[c]}')

    n_fixed = sum(1 for m in mask if m.startswith('fx:'))
    return mask, n_fixed


def find_patterns(obj, section=''):
    """Collecte récursive de tous les champs 'pattern' avec leur section."""
    results = []
    if isinstance(obj, dict):
        if 'pattern' in obj:
            results.append((obj['pattern'], section))
        for k, v in obj.items():
            new_sec = k if not section else section
            results.extend(find_patterns(v, new_sec))
    elif isinstance(obj, list):
        for item in obj:
            results.extend(find_patterns(item, section))
    return results


def main():
    with open(YAML_PATH, encoding='utf-8') as f:
        data = yaml.safe_load(f)

    all_patterns = find_patterns(data)
    print(f'Total patterns dans le YAML : {len(all_patterns)}')

    # Grouper par masque unique
    by_mask: dict[tuple, dict] = {}
    excluded_zero = []
    for pat, section in all_patterns:
        mask, n_fixed = pattern_to_mask(pat)
        if n_fixed == 0:
            excluded_zero.append(pat)
            continue
        key = tuple(mask)
        if key not in by_mask:
            by_mask[key] = {'patterns': set(), 'n_fixed': n_fixed, 'section': section}
        by_mask[key]['patterns'].add(pat)

    # Trier par (longueur, -n_fixed)
    sorted_masks = sorted(by_mask.items(), key=lambda x: (len(x[0]), -x[1]['n_fixed']))

    print(f'Patterns EXCLUS (0 fixe)    : {len(excluded_zero)}')
    print(f'Masques uniques avec ≥1 fixe: {len(sorted_masks)}')
    print()

    # En-tête
    col_mask = 55
    print(f'{"Masque (R1/R2/R3/R4 + fx:X)":<{col_mask}}  {"L":>3}  {"Fx":>3}  Patterns arabes')
    print('-' * 130)

    for mask, info in sorted_masks:
        mask_str = ' '.join(mask)
        pats = ', '.join(sorted(info['patterns']))
        print(f'{mask_str:<{col_mask}}  {len(mask):>3}  {info["n_fixed"]:>3}  {pats}')

    print()
    print('--- Patterns exclus (0 fixe) ---')
    for p in sorted(set(excluded_zero)):
        print(f'  {p}')


if __name__ == '__main__':
    main()
