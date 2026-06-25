#!/usr/bin/env python3
"""
00_pipeline.py - Pipeline DiSBIAC — étapes 01 à 04_01.

Ouvre le sélecteur de fichiers macOS natif (Finder),
puis enchaîne :
  01_00_flatten_html          → {stem}_pandoc_flattened.html
  02_00_normalize_structure   → {stem}_normalized.html
  03_00_postprocess           → {stem}_03h.html
  04_00_tag                   → {stem}_04.html
  04_01_classify_entries      → travail/resolus/04_01a_racine_explicite.csv
                                 travail/resolus/04_01b_emprunts.csv
                                 travail/residuels/04_01c_residuel.csv

  reconcilier                 → met à jour corrections.csv (+ revue interactive)
  ── enchaînement auto ──     → 00_pipeline_A.main(skip_04_01=True, html_04=tag_out)

Utilisation : python scripts/00_pipeline.py [--stop-after ETAPE]

  ETAPE peut être : 01, 02, 03, 04, 04_01, reconcilier, review
  Sans argument, exécute toutes les étapes jusqu'au bout (Pipeline A inclus).
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

# ── Venv : relance automatique si on ne tourne pas dedans ────────────────────
_VENV      = Path('/Users/jean-marcguyetand/venvs/disbiac')
_VENV_PY   = _VENV / 'bin' / 'python'
_REQ       = Path(__file__).resolve().parent.parent / 'requirements.txt'


def _check_venv() -> None:
    """Vérifie que le venv existe et relance le script dedans si nécessaire."""
    if not _VENV_PY.exists():
        print(f'⚠  Venv introuvable : {_VENV}')
        print(f'   Créez-le avec :')
        print(f'   python3 -m venv {_VENV}')
        print(f'   {_VENV_PY} -m pip install -r {_REQ}')
        sys.exit(1)

    # Si on ne tourne pas déjà dans le venv, relancer avec son interpréteur
    running_in_venv = Path(sys.executable).resolve() == _VENV_PY.resolve()
    if not running_in_venv:
        os.execv(str(_VENV_PY), [str(_VENV_PY)] + sys.argv)


_check_venv()

BAR_WIDTH = 30


def _spinner(label: str, stop_event: threading.Event) -> None:
    """Affiche une barre de progression animée jusqu'à stop_event."""
    frames = ['⣾','⣽','⣻','⢿','⡿','⣟','⣯','⣷']
    i = 0
    t0 = time.time()
    while not stop_event.is_set():
        elapsed = time.time() - t0
        frame = frames[i % len(frames)]
        print(f'\r  {frame}  {label}  ({elapsed:.1f}s)', end='', flush=True)
        i += 1
        time.sleep(0.1)


def run_step(label: str, fn, *args, **kwargs):
    """Exécute fn(*args) avec spinner animé, affiche le temps final."""
    stop = threading.Event()
    t = threading.Thread(target=_spinner, args=(label, stop), daemon=True)
    t.start()
    t0 = time.time()
    try:
        result = fn(*args, **kwargs)
    finally:
        stop.set()
        t.join()
        elapsed = time.time() - t0
        print(f'\r  ✔  {label}  ({elapsed:.1f}s)' + ' ' * 10)
    return result

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT_DIR    = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from importlib import import_module
mod_01     = import_module('01_00_flatten_html')
mod_02     = import_module('02_00_normalize_structure')
mod_03     = import_module('03_00_postprocess')
mod_04     = import_module('04_00_tag')


def pick_odt() -> Path | None:
    """Ouvre le sélecteur de fichiers natif macOS via osascript."""
    default_dir = str(ROOT_DIR)
    script = (
        f'set defaultFolder to POSIX file "{default_dir}"\n'
        'set f to choose file of type {"odt"} '
        'with prompt "Sélectionner le fichier ODT source :" '
        'default location defaultFolder\n'
        'return POSIX path of f'
    )
    result = subprocess.run(
        ['osascript', '-e', script],
        capture_output=True, text=True
    )
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return Path(result.stdout.strip())


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--stop-after', metavar='ETAPE', default=None,
                        help='Arrête le pipeline après cette étape (ex: 04, 04_01, 04_05)')
    args = parser.parse_args()
    stop_after = args.stop_after  # None = tout exécuter

    ETAPES = ['01','02','03','04','04_01','reconcilier','review']

    def should_run(etape: str) -> bool:
        if stop_after is None:
            return True
        return ETAPES.index(etape) <= ETAPES.index(stop_after)

    os.chdir(ROOT_DIR)

    odt = pick_odt()
    if odt is None:
        print('Annulé.')
        return

    print(f'\nFichier : {odt.name}\n')
    stem = odt.stem
    docs = ROOT_DIR / 'docs'
    docs.mkdir(exist_ok=True)

    # 01_
    print('=== 01_00_flatten_html ===')
    flat_out = docs / f'{stem}_pandoc_flattened.html'
    rc = run_step('pandoc ODT → HTML', mod_01.run_pandoc, odt, flat_out)
    if rc != 0:
        print(f'  ✖ Erreur pandoc (code {rc})', file=sys.stderr)
        sys.exit(rc)
    if stop_after == '01':
        print('\n✔ Pipeline arrêté après 01_00_flatten_html')
        return

    # 02_
    print('=== 02_00_normalize_structure ===')
    norm_out = docs / f'{stem}_normalized.html'
    run_step('normalisation structurelle', mod_02.run, flat_out, norm_out, verbose=False)
    if not norm_out.exists() or norm_out.stat().st_size == 0:
        print(f'  ✖ Erreur : {norm_out} vide ou absent', file=sys.stderr)
        sys.exit(1)
    if stop_after == '02':
        print('\n✔ Pipeline arrêté après 02_00_normalize_structure')
        return

    # 03_
    print('=== 03_00_postprocess ===')
    post_out = docs / f'{stem}_03h.html'
    run_step('post-traitements', mod_03.run, norm_out, post_out, verbose=False)
    if not post_out.exists() or post_out.stat().st_size == 0:
        print(f'  ✖ Erreur : {post_out} vide ou absent', file=sys.stderr)
        sys.exit(1)
    if stop_after == '03':
        print('\n✔ Pipeline arrêté après 03_00_postprocess')
        return

    # 04_00_tag
    print('=== 04_00_tag ===')
    tag_out = docs / f'{stem}_04.html'
    run_step('balisage structurel', mod_04.process, str(post_out), str(tag_out))
    if not tag_out.exists() or tag_out.stat().st_size == 0:
        print(f'  ✖ Erreur : {tag_out} vide ou absent', file=sys.stderr)
        sys.exit(1)
    if stop_after == '04':
        print('\n✔ Pipeline arrêté après 04_00_tag')
        return

    # Import des modules qui dépendent du fichier _04.html (créé ci-dessus)
    mod_04_01  = import_module('04_01_classify_entries')
    mod_reconcilier = import_module('reconcilier')
    mod_review      = import_module('make_reconciliation_review')

    # 04_01 classification entrées
    print('=== 04_01_classify_entries ===')
    run_step('classification entrées', mod_04_01.run, str(tag_out))

    # Vérification 04_01
    csv_a = ROOT_DIR / 'travail' / 'resolus' / '04_01a_racine_explicite.csv'
    csv_b = ROOT_DIR / 'travail' / 'resolus' / '04_01b_emprunts.csv'
    csv_c = ROOT_DIR / 'travail' / 'residuels' / '04_01c_residuel.csv'
    for c in [csv_a, csv_b, csv_c]:
        if not c.exists() or c.stat().st_size == 0:
            print(f'  ✖ Erreur : {c} vide ou absent', file=sys.stderr)
            sys.exit(1)
    if stop_after == '04_01':
        print('\n✔ Pipeline arrêté après 04_01_classify_entries')
        return

    # Réconciliation corrections.csv ↔ nouveau _04.html
    print('\n=== Réconciliation corrections.csv ===')
    run_step('réconciliation', mod_reconcilier.run)
    if stop_after == 'reconcilier':
        print('\n✔ Pipeline arrêté après reconcilier')
        return

    # Revue interactive si nécessaire (ambigus / orphelins)
    confirmer = ROOT_DIR / 'travail' / 'reconciliation_a_confirmer.csv'
    import csv as _csv
    orphelins_count = sum(
        1 for r in (mod_review.load_corrections() or {}).values()
        if r.get('orphelin', '').strip().lower() in ('true', 'oui', '1')
    )
    ambigus_count = 0
    if confirmer.exists():
        with open(confirmer, encoding='utf-8') as _f:
            ambigus_count = sum(1 for _ in _csv.DictReader(_f))

    if orphelins_count > 0 or ambigus_count > 0:
        print(f'\n  {ambigus_count} cas ambigus, {orphelins_count} orphelins → revue interactive')
        mod_review.main()
    else:
        print('  Aucun cas à réviser.')
    if stop_after == 'review':
        print('\n✔ Pipeline arrêté après review')
        return

    # ── Enchaîner directement sur Pipeline A+B ───────────────────
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location('pipeline_A', SCRIPTS_DIR / '00_pipeline_A.py')
    _mod_A = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod_A)
    _mod_A.main(skip_04_01=True, html_04=tag_out)


if __name__ == '__main__':
    main()
