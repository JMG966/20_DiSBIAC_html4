#!/usr/bin/env python3
"""
pipeline_A.py — Orchestrateur Pipeline A (indépendant)

Enchaîne en séquence :
  04_01_classify_entries  — classify √ / emprunts / résiduel
                            Entrée  : docs/20260325_DiSBIAC_04.html
                            Sorties : resolus/04_01a_racine_explicite.csv
                                      resolus/04_01b_emprunts.csv
                                      residuels/04_01c_residuel.csv

  04_02a_norm             — normalisation ar + tr
                            Sortie  : residuels/04_02a.csv

  04_02b_classify_quad    — patterns quadrilitères
                            Sorties : resolus/04_02b_resolus.csv
                                      residuels/04_02b_residuel.csv

  04_02c_find_pattern     — correspondance patterns YAML
                            Sorties : resolus/04_02c_resolus.csv
                                      residuels/04_02c_residuel.csv

  04_02d_split_residuel   — résiduel → flag.csv
                            Sortie  : manuels/flag.csv
                                      (entrées déjà dans corrections.csv exclues)

Prérequis : docs/20260325_DiSBIAC_04.html existant (produit par 00_pipeline.py)
            travail/manuels/corrections.csv existant (trésor manuel)

SUITE : après travail manuel dans flag.csv → corrections.csv,
        lancer Pipeline B : python scripts/pipeline_B.py
"""
import importlib.util
import sys
import time
from pathlib import Path

# ── Venv : relance automatique si nécessaire ─────────────────────────────────
_VENV_PY = Path('/Users/jean-marcguyetand/venvs/disbiac/bin/python')
if _VENV_PY.exists() and Path(sys.executable).resolve() != _VENV_PY.resolve():
    import os
    os.execv(str(_VENV_PY), [str(_VENV_PY)] + sys.argv)

ROOT    = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))


def _load(name: str):
    """Charge un module dont le nom commence par un chiffre."""
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f'{name}.py')
    assert spec is not None and spec.loader is not None, f'Module introuvable : {name}'
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def step(label: str, fn, *args, **kwargs):
    print(f'\n── {label} ──')
    t = time.time()
    fn(*args, **kwargs)
    print(f'   ({time.time() - t:.1f}s)')


def main(skip_04_01: bool = False, html_04: Path | None = None) -> None:
    """
    Orchestrateur Pipeline A.

    Args:
        skip_04_01 : si True, saute l'appel à 04_01_classify_entries
                     (utile quand 00_pipeline.py l'a déjà exécutée).
        html_04    : chemin du fichier *_04.html (optionnel).
                     S'il est fourni, il est transmis aux sous-modules
                     qui savent le recevoir (04_01_classify_entries, etc.).
                     Sinon, chaque sous-module utilise _latest_04().
    """
    print('═' * 60)
    print('  Pipeline A')
    print('═' * 60)

    if not skip_04_01:
        step('04_01 : classify_entries',
             _load('04_01_classify_entries').run,
             str(html_04) if html_04 else None)
    else:
        print('\n── 04_01 : classify_entries ── (déjà exécuté par 00_pipeline.py, sauté)')

    step('04_02a : norm',              _load('04_02a_norm').run)
    step('04_02b : classify_quad',     _load('04_02b_classify_quad').run)
    step('04_02c : find_pattern',      _load('04_02c_find_pattern').run)
    step('04_02d : split_residuel',    _load('04_02d_split_residuel').run)

    # Revue interactive des entrées en attente (flag.csv)
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location('make_flag_review', SCRIPTS / 'make_flag_review.py')
    _mod  = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)

    flag_path = ROOT / 'travail' / 'manuels' / 'flag.csv'
    n_flag = 0
    if flag_path.exists():
        with open(flag_path, encoding='utf-8') as _f:
            n_flag = sum(1 for _ in _f) - 1  # sans l'en-tête

    if n_flag > 0:
        print(f'\n  {n_flag} entrée(s) à saisir manuellement → revue interactive')
        _mod.main()
    else:
        print('\n  Aucune entrée manuelle requise.')

    # Pipeline B — enchaîner automatiquement
    print()
    print('═' * 60)
    print('  Pipeline B — finalisation')
    print('═' * 60)

    step('04_02e : extract_root',          _load('04_02e_extract_root').run)
    step('04_03  : appliquer_corrections', _load('04_03_appliquer_corrections').run_once)
    step('04_04  : inject_racine',         _load('04_04_inject_racine').run,
         html_04 if html_04 else None)

    # ── Étapes 05 → 10 ───────────────────────────────────────────────────────
    print()
    print('═' * 60)
    print('  Pipeline C — navigation, index, renvois, merge')
    print('═' * 60)

    # 05 : injection panneau de navigation (_04.html → _05.html)
    _mod_05 = _load('05_00_nav')
    if html_04 is None:
        html04  = max((ROOT / 'docs').glob('*_04.html'), key=lambda p: p.stat().st_mtime)
    else:
        html04  = html_04
    html05  = html04.parent / html04.name.replace('_04.', '_05.')
    step('05_00 : navigation', _mod_05.inject, str(html04), str(html05))

    # 08 : génération de l'index de filtrage par radicale
    # Précharger les sous-modules que 08_filter_pipeline importe par leur ancien nom
    import importlib as _il, sys as _sys
    for _alias, _fname in [('08a_index', '08_01_index'), ('08b_assets', '08_02_assets'), ('08c_builder', '08_03_builder')]:
        if _alias not in _sys.modules:
            _spec2 = _il.util.spec_from_file_location(_alias, SCRIPTS / f'{_fname}.py')
            _m = _il.util.module_from_spec(_spec2); _spec2.loader.exec_module(_m)
            _sys.modules[_alias] = _m
    _mod_08 = _load('08_filter_pipeline')
    _old_argv = _sys.argv
    _sys.argv = ['08_filter_pipeline.py', '--build-index', '--input', str(html05)]
    step('08    : index filtrage radical', _mod_08.main)
    _sys.argv = _old_argv
    # 09 : extraction des renvois
    _mod_09 = _load('09_extract_renvois')
    step('09    : extraction renvois', _mod_09.main, html05)

    # 10 : merge final (corpus + filtre dans un seul fichier)
    _mod_10 = _load('10_merge')
    step('10    : merge final', _mod_10.main)




if __name__ == '__main__':
    main()
