#!/usr/bin/env python3
"""
pipeline_B.py — Orchestrateur Pipeline B (indépendant)

Prérequis : Pipeline A terminé (python scripts/pipeline_A.py)
            ET corrections manuelles intégrées dans travail/manuels/corrections.csv

Enchaîne en séquence :
  04_02e_extract_root         — fusionne resolus quad + pattern, extrait racines
                                Entrée  : resolus/04_02b_resolus.csv
                                          resolus/04_02c_resolus.csv
                                Sortie  : resolus/04_02_resolus.csv

  04_03_appliquer_corrections — intègre les corrections manuelles
                                Entrée  : resolus/04_02_resolus.csv
                                          manuels/corrections.csv  (trésor)
                                Sortie  : resolus/04_02_resolus.csv  (mis à jour)

  04_04_inject_racine         — injecte √racine dans le HTML
                                Entrée  : docs/20260325_DiSBIAC_04.html
                                          resolus/04_02_resolus.csv
                                Sortie  : docs/20260325_DiSBIAC_04.html  (mis à jour)

SUITE : pipeline 05 et suivants.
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
    print(f'   ✓ {time.time() - t:.1f}s')


def main() -> None:
    print('═' * 60)
    print('  Pipeline B — finalisation après travail manuel')
    print('═' * 60)

    step('04_02e : extract_root',          _load('04_02e_extract_root').run)
    step('04_03  : appliquer_corrections', _load('04_03_appliquer_corrections').run_once)
    step('04_04  : inject_racine',         _load('04_04_inject_racine').run)

    print()
    print('═' * 60)
    print('  Pipeline B terminé.')
    print('  → docs/20260325_DiSBIAC_04.html mis à jour avec √racines.')
    print('  → Étape suivante : pipeline 05.')
    print('═' * 60)


if __name__ == '__main__':
    main()
