from pathlib import Path
content = Path('docs/reconciliation_review.html').read_text(encoding='utf-8')
print('section-ambigus:', 'section-ambigus' in content)
print('renderAmbigus:', 'renderAmbigus' in content)
print('Taille totale:', len(content))
idx = content.find('const DATA =')
json_end = content.find('\nconst decisions', idx)
json_str = content[idx:json_end]
print('Taille JSON block:', len(json_str))
for bad in ['</script', '<script', '<!--']:
    found = json_str.lower().find(bad.lower())
    if found >= 0:
        print(f'PROBLEME: {bad!r} trouve a offset {found}')
        print(repr(json_str[max(0,found-80):found+60]))
    else:
        print(f'OK: {bad!r} absent')
