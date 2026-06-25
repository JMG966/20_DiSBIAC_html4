#!/usr/bin/env python3
"""
04_04_to_10.py — Enchaîne les étapes finales du pipeline DiSBIAC.

  04_03  appliquer_corrections   (intègre tous les corrections_*.csv)
  04_04  inject_racine           (√racine dans *_04.html, avec sauvegarde)
  05_00  nav                     (panneau de navigation → *_05.html)
  09     extract_renvois         (→ les_refs/renvois.json)
  10     merge                   (→ docs/20260325_DiSBIAC_merged.html)

Usage : python scripts/04_04_to_10.py [--start-at ETAPE]
  ETAPE : 04_03 | 04_04 | 05 | 09 | 10   (par défaut : 04_03)

Remarque : le script s'assure de tourner dans le venv disbiac.
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

# ── Venv ──────────────────────────────────────────────────────────────────────
_VENV_PY = Path('/Users/jean-marcguyetand/venvs/disbiac/bin/python')

def _check_venv() -> None:
    if not _VENV_PY.exists():
        print(f'⚠  Venv introuvable : {_VENV_PY}')
        sys.exit(1)
    if Path(sys.executable).resolve() != _VENV_PY.resolve():
        os.execv(str(_VENV_PY), [str(_VENV_PY)] + sys.argv)

_check_venv()

# ── Paths ─────────────────────────────────────────────────────────────────────
SCRIPTS = Path(__file__).resolve().parent
ROOT    = SCRIPTS.parent
DOCS    = ROOT / 'docs'

sys.path.insert(0, str(SCRIPTS))

# ── Spinner ───────────────────────────────────────────────────────────────────
def _spinner(label: str, stop_event: threading.Event) -> None:
    frames = ['⣾','⣽','⣻','⢿','⡿','⣟','⣯','⣷']
    i = 0
    t0 = time.time()
    while not stop_event.is_set():
        elapsed = time.time() - t0
        print(f'\r  {frames[i % len(frames)]}  {label}  ({elapsed:.1f}s)',
              end='', flush=True)
        i += 1
        time.sleep(0.1)

def run_step(label: str, fn, *args, **kwargs):
    stop = threading.Event()
    t = threading.Thread(target=_spinner, args=(label, stop), daemon=True)
    t.start()
    t0 = time.time()
    ok = False
    try:
        result = fn(*args, **kwargs)
        ok = True
        return result
    finally:
        stop.set()
        t.join()
        elapsed = time.time() - t0
        icon = '✔' if ok else '✖'
        print(f'\r  {icon}  {label}  ({elapsed:.1f}s)' + ' ' * 20)

# ── Imports différés ──────────────────────────────────────────────────────────
def _import(name):
    from importlib import import_module
    return import_module(name)

ETAPES = ['04_03', '04_04', '05', '09', '10']

def should_run(etape: str, start_at: str) -> bool:
    return ETAPES.index(etape) >= ETAPES.index(start_at)

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    import argparse
    parser = argparse.ArgumentParser(description='Pipeline DiSBIAC étapes 04_04 → 10')
    parser.add_argument('--start-at', metavar='ETAPE', default='04_03',
                        choices=ETAPES,
                        help='Première étape à exécuter (défaut : 04_03)')
    args = parser.parse_args()
    start_at = args.start_at

    os.chdir(ROOT)

    # Cherche le *_04.html le plus récent
    candidates = sorted(DOCS.glob('*_04.html'), key=lambda p: p.stat().st_mtime)
    # Exclure les sauvegardes _bak_ et les fichiers de diagnostic (diag_*)
    candidates = [p for p in candidates if '_bak_' not in p.name and not p.name.startswith('diag_')]
    if not candidates:
        sys.exit("✖  Aucun *_04.html dans docs/ — relancer 04_00_tag d'abord.")
    tag_out = candidates[-1]
    stem    = tag_out.stem.removesuffix('_04')   # ex. '20260325_DiSBIAC'
    nav_out = DOCS / f'{stem}_05.html'

    print(f'\nCorpus source : {tag_out.name}')
    print(f'Démarrage à   : étape {start_at}\n')

    # ── 04_03 ─────────────────────────────────────────────────────────────────
    if should_run('04_03', start_at):
        print('=== 04_03_appliquer_corrections ===')
        mod = _import('04_03_appliquer_corrections')
        run_step('intégration corrections manuelles', mod.run_once)

    # ── 04_04 ─────────────────────────────────────────────────────────────────
    if should_run('04_04', start_at):
        print('=== 04_04_inject_racine ===')
        mod = _import('04_04_inject_racine')
        run_step('injection √racine (+ sauvegarde)', mod.run, tag_out)

    # ── 05 ────────────────────────────────────────────────────────────────────
    if should_run('05', start_at):
        print('=== 05_00_nav ===')
        mod = _import('05_00_nav')
        run_step('panneau de navigation', mod.inject, str(tag_out), str(nav_out))

    # ── 09 ────────────────────────────────────────────────────────────────────
    if should_run('09', start_at):
        print('=== 09_extract_renvois ===')
        mod = _import('09_extract_renvois')
        run_step('extraction renvois', mod.main, nav_out)

    # ── 10 ────────────────────────────────────────────────────────────────────
    if should_run('10', start_at):
        print('=== 10_merge ===')
        mod = _import('10_merge')
        run_step('fusion corpus + filtre', mod.main)

    merged = DOCS / f'{stem}_merged.html'
    if merged.exists():
        size_mb = merged.stat().st_size / 1_048_576
        print(f'\n✅  {merged.name}  ({size_mb:.1f} Mo)  —  prêt.')
    else:
        print('\n⚠  merged.html introuvable — vérifier les logs ci-dessus.')


if __name__ == '__main__':
    main()
