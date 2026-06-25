#!/usr/bin/env python3
"""Affiche les conflits du diag."""
import sys
sys.path.insert(0, str(__file__.replace('_tmp_show_conflicts.py', '')))
from pathlib import Path
_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from _tmp_diag_entries import (load_pattern_db, get_skeleton, detect_pattern,
                                try_match, root_to_tr, YAML_IN, HTML_IN)
from bs4 import BeautifulSoup

db = load_pattern_db(YAML_IN)

with open(HTML_IN, encoding='utf-8') as f:
    soup = BeautifulSoup(f, 'html.parser')

paragraphs = soup.find_all('p', class_='lexical_entry_header')
print('--- CONFLITS ---')
for p in paragraphs:
    p_copy = BeautifulSoup(str(p), 'html.parser')
    for fn in p_copy.find_all(class_='fn-tip'):
        fn.decompose()
    first_strong = p.find('strong')
    if not first_strong:
        continue
    ps = first_strong.get_text(' ', strip=True).split()
    ar = ps[0] if ps else ''
    tr = ps[1].rstrip(',.;:()') if len(ps) > 1 else ''
    sk = get_skeleton(ar)
    if len(sk) >= 4:
        pat, forme, rac = detect_pattern(sk, db)
        if pat == '-CONFLIT-':
            print(f'  {ar:<18} {tr:<20} sk={"".join(sk):<10}')
            for mask, entries in db.items():
                assigned = try_match(sk, mask)
                if assigned:
                    r = root_to_tr(assigned)
                    for pa, sec in entries:
                        print(f'     → {pa:<30} rac={r}')
