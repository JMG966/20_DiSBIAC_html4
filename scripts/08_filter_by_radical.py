#!/usr/bin/env python3
"""
Redirecteur vers 08_filter_pipeline.py.
Conservé pour la compatibilité (10_merge.py appelle ce script).
"""
import importlib, sys
from pathlib import Path

_scripts = Path(__file__).parent
if str(_scripts) not in sys.path:
    sys.path.insert(0, str(_scripts))

if __name__ == '__main__':
    importlib.import_module('08_filter_pipeline').main()
