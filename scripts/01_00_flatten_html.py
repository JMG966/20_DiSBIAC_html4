#!/usr/bin/env python3
"""
01_00_flatten_html.py — Conversion ODT → HTML (première étape du pipeline 20_DiSBIAC_html4).

Pré-traitements appliqués au contenu ODT avant l'appel à Pandoc :
  1. Normalisation des espaces Unicode non-standard dans les nœuds texte XML
     (U+00A0, U+202F… → U+0020 ; caractères de largeur nulle → supprimés).
  2. Résolution de l'héritage gras ODT (artefact Pandoc) :
     lorsqu'un style de paragraphe porte fo:font-weight="bold", Pandoc n'émet
     pas de <strong> pour les nœuds texte nus ni les <text:span> sans
     fo:font-weight explicite.  Ce traitement rend ce gras explicite avant
     que Pandoc ne lise le fichier.

Post-traitement appliqué au HTML produit par Pandoc :
  3. Correction de l'espacement inline : ajoute un espace entre un séparateur
     (–, —, -, ,, ;…) et une balise inline ouvrante directement collée.

Accepte un .odt (exécute Pandoc) ou un .html existant (copie dans ./docs/).
Écrit dans ./docs/<stem>_pandoc_flattened.html par défaut.

Usage :
  python scripts/01_00_flatten_html.py input.odt [output.html]
"""
from __future__ import annotations
import argparse
import copy
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

# ── Normalisation des espaces dans l'ODT ─────────────────────────────────────

# Espaces Unicode non-standard → espace ASCII U+0020
# Caractères à supprimer (largeur nulle, ne portent pas d'espace visible)
_SPACE_MAP = str.maketrans({
    '\u00A0': ' ',   # Espace insécable            (le plus courant dans l'ODT)
    '\u202F': ' ',   # Espace fine insécable
    '\u2009': ' ',   # Espace fine
    '\u2007': ' ',   # Espace de chiffre
    '\u2008': ' ',   # Espace de ponctuation
    '\u200A': ' ',   # Espace cheveu
    '\u2002': ' ',   # Demi-cadratin
    '\u2003': ' ',   # Cadratin
    '\u2004': ' ',   # Tiers de cadratin
    '\u2005': ' ',   # Quart de cadratin
    '\u2006': ' ',   # Sixième de cadratin
    '\u3000': ' ',   # Espace idéographique
    '\u200B': '',    # Espace de largeur nulle      → supprimé
    '\u200C': '',    # Joncteur de largeur nulle    → supprimé
    '\u200D': '',    # Joncteur de largeur nulle    → supprimé
    '\u200E': '',    # Marque gauche-droite         → supprimée
    '\u200F': '',    # Marque droite-gauche         → supprimée
    '\u2060': '',    # Joncteur de mot              → supprimé
    '\u00AD': '',    # Trait d'union conditionnel   → supprimé
    '\uFEFF': '',    # BOM / espace insécable nul   → supprimé
})

# Correspond aux nœuds texte XML : tout ce qui est entre > et <
# Les valeurs d'attributs sont à l'intérieur des balises <…>, donc non affectées.
_TEXT_NODE_RE = re.compile(r'(?<=>)([^<]+)(?=<)')


def _normalize_text_nodes(xml_str: str) -> str:
    """Normalise les espaces dans les nœuds texte XML (entre balises) ; sans effet sur les attributs."""
    def _fix(m: re.Match) -> str:
        return m.group(0).translate(_SPACE_MAP)
    return _TEXT_NODE_RE.sub(_fix, xml_str)


# ── Résolution de l'héritage gras ODT (artefact Pandoc) ─────────────────────────
def _fix_bold_inheritance(xml_bytes: bytes) -> bytes:
    """
    Rend explicite le gras implicitement hérité du style de paragraphe.

    Pandoc ne résout pas l'héritage paragraphe → nœud texte nu.
    Lorsqu'un style de paragraphe déclare fo:font-weight="bold", Pandoc
    n'émet pas de <strong> pour :
      - les nœuds texte nus (p.text et child.tail dans le XML ODT) ;
      - les <text:span> sans fo:font-weight explicite.

    Ce traitement :
      1. Enveloppe les nœuds texte nus dans un nouveau <text:span bold>.
      2. Remplace le style-name des <text:span> sans fw explicite par une
         variante bold de leur style original.

    Traite uniquement content.xml (styles automatiques ODT).
    """
    try:
        from lxml import etree  # type: ignore[import]
    except ImportError:
        return xml_bytes

    T      = 'urn:oasis:names:tc:opendocument:xmlns:text:1.0'
    S      = 'urn:oasis:names:tc:opendocument:xmlns:style:1.0'
    FO     = 'urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0'
    OFFICE = 'urn:oasis:names:tc:opendocument:xmlns:office:1.0'

    parser = etree.XMLParser(remove_blank_text=False, resolve_entities=False)
    root   = etree.fromstring(xml_bytes, parser)

    # ── 1. Table des styles ────────────────────────────────────────────
    style_table: dict[str, dict] = {}
    for el in root.iter(f'{{{S}}}style'):
        name = el.get(f'{{{S}}}name', '')
        tp   = el.find(f'{{{S}}}text-properties')
        fw   = None
        if tp is not None:
            v  = tp.get(f'{{{FO}}}font-weight')
            fw = (True  if v == 'bold'   else
                  False if v == 'normal' else None)
        style_table[name] = {
            'family': el.get(f'{{{S}}}family', ''),
            'parent': el.get(f'{{{S}}}parent-style-name', ''),
            'fw': fw,
            'el': el,
        }

    # ── 2. Résolution récursive du gras ───────────────────────────────────
    def resolve_bold(name: str) -> bool | None:
        seen: set[str] = set()
        while name and name not in seen:
            seen.add(name)
            s = style_table.get(name)
            if not s:
                return None
            if s['fw'] is not None:
                return s['fw']
            name = s['parent']
        return None

    bold_para_styles = {
        n for n, s in style_table.items()
        if s['family'] == 'paragraph' and resolve_bold(n) is True
    }
    if not bold_para_styles:
        return xml_bytes

    # ── 3. Conteneur des styles automatiques ─────────────────────────────
    auto_styles = root.find(f'.//{{{OFFICE}}}automatic-styles')
    if auto_styles is None:
        return xml_bytes

    # ── 4. Fabrique de styles bold ──────────────────────────────────────
    _naked_name: list[str | None] = [None]
    _variants:   dict[str, str]   = {}

    def _set_bold(tp) -> None:
        tp.set(f'{{{FO}}}font-weight',        'bold')
        tp.set(f'{{{S}}}font-weight-asian',   'bold')
        tp.set(f'{{{S}}}font-weight-complex', 'bold')

    def naked_style() -> str:
        """Style bold minimal pour envelopper les nœuds texte nus."""
        if _naked_name[0] is None:
            el = etree.SubElement(auto_styles, f'{{{S}}}style')
            el.set(f'{{{S}}}name',   '_BI_NAKED_')
            el.set(f'{{{S}}}family', 'text')
            _set_bold(etree.SubElement(el, f'{{{S}}}text-properties'))
            _naked_name[0] = '_BI_NAKED_'
        return _naked_name[0]

    def variant_of(original: str) -> str:
        """Variante bold du style original (copie + fo:font-weight=bold)."""
        if original not in _variants:
            new_name = f'_BI_{len(_variants) + 1}_'
            orig_el  = style_table.get(original, {}).get('el')
            new_el   = (copy.deepcopy(orig_el) if orig_el is not None
                        else etree.Element(f'{{{S}}}style'))
            new_el.set(f'{{{S}}}name',   new_name)
            new_el.set(f'{{{S}}}family', 'text')
            tp = new_el.find(f'{{{S}}}text-properties')
            if tp is None:
                tp = etree.SubElement(new_el, f'{{{S}}}text-properties')
            _set_bold(tp)
            auto_styles.append(new_el)
            _variants[original] = new_name
        return _variants[original]

    def wrap_text(text: str, sname: str):
        span = etree.Element(f'{{{T}}}span')
        span.set(f'{{{T}}}style-name', sname)
        span.text = text
        return span

    # ── 5. Traitement des paragraphes bold ──────────────────────────────
    for p in root.iter(f'{{{T}}}p'):
        if p.get(f'{{{T}}}style-name', '') not in bold_para_styles:
            continue

        # Texte nu avant le premier enfant
        if p.text:
            p.insert(0, wrap_text(p.text, naked_style()))
            p.text = None

        # Enfants directs (snapshot pour éviter les mutations en cours)
        for child in list(p):
            # Span sans fw explicite → variante bold
            if child.tag == f'{{{T}}}span':
                sn = child.get(f'{{{T}}}style-name', '')
                if style_table.get(sn, {}).get('fw') is None:
                    child.set(f'{{{T}}}style-name', variant_of(sn))

            # Texte nu après cet enfant (child.tail)
            if child.tail:
                new_span = wrap_text(child.tail, naked_style())
                child.tail = None
                idx = list(p).index(child)
                p.insert(idx + 1, new_span)

    return etree.tostring(root, encoding='utf-8', xml_declaration=True)


def normalize_spaces_in_odt(inp: Path) -> Path:
    """
    Retourne un ODT temporaire pré-traité :
      - espaces non-standard normalisés dans content.xml et styles.xml ;
      - héritage gras ODT résolu dans content.xml (_fix_bold_inheritance).
    Tous les autres fichiers du zip (images, métadonnées…) sont copiés tels quels.
    """
    tmp = Path(tempfile.NamedTemporaryFile(suffix='.odt', delete=False).name)
    with zipfile.ZipFile(inp, 'r') as zin:
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
            for name in zin.namelist():
                data = zin.read(name)
                if name in ('content.xml', 'styles.xml'):
                    xml_str = data.decode('utf-8')
                    xml_str = _normalize_text_nodes(xml_str)
                    data = xml_str.encode('utf-8')
                if name == 'content.xml':
                    data = _fix_bold_inheritance(data)
                zout.writestr(name, data)
    return tmp


# ── Espacement des balises inline (artefact pandoc/ODT) ───────────────────────

# Ajoute un espace manquant entre un séparateur (–, —, -, ,, ;…)
# et une balise inline ouvrante quand ils sont directement collés.
# Ex. : –<strong>foo</strong>  →  – <strong>foo</strong>
_INLINE_SPACE_RE = re.compile(
    r'(?<=[–—\-,;!?])'
    r'(<(?:em|strong|b|i)\b[^>]*>)'
    r'(?=\S)',
)


def _fix_inline_spacing(html: str) -> str:
    """Ajoute un espace entre –/—/-/,/;/!/? et une balise inline ouvrante collée."""
    return _INLINE_SPACE_RE.sub(r' \1', html)


def extract_pictures(odt: Path, dest_dir: Path) -> None:
    """Copie les entrées Pictures/ de l'ODT vers dest_dir (répertoire du fichier HTML de sortie)."""
    with zipfile.ZipFile(odt, 'r') as zin:
        for name in zin.namelist():
            if name.startswith('Pictures/') and not name.endswith('/'):
                out_path = dest_dir / name
                out_path.parent.mkdir(parents=True, exist_ok=True)
                with open(out_path, 'wb') as fh:
                    fh.write(zin.read(name))


# ── Conversion pandoc ─────────────────────────────────────────────────────────

def run_pandoc(inp: Path, out: Path) -> int:
    """
    Pré-traite l'ODT, appelle Pandoc, extrait les images, corrige l'espacement inline.
    Retourne le code de retour de Pandoc (0 = succès).
    """
    tmp_odt: Path | None = None
    try:
        tmp_odt = normalize_spaces_in_odt(inp)
        pandoc_path = "/opt/homebrew/bin/pandoc"
        cmd = [pandoc_path, str(tmp_odt), "-t", "html", "-o", str(out)]
        proc = subprocess.run(cmd)
        if proc.returncode == 0:
            # ensure images extracted so HTML can reference them locally
            extract_pictures(inp, out.parent)
            # Fix inline spacing (artefact pandoc : –<strong>…)
            html = out.read_text(encoding='utf-8')
            fixed = _fix_inline_spacing(html)
            if fixed != html:
                out.write_text(fixed, encoding='utf-8')
        return proc.returncode
    finally:
        if tmp_odt and tmp_odt.exists():
            tmp_odt.unlink()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description='01 — Convert ODT → HTML (minimal)')
    p.add_argument('input', help='Input file (.odt or .html)')
    p.add_argument('output', nargs='?', help='Output HTML file (optional)')
    args = p.parse_args(argv)

    inp = Path(args.input)
    if not inp.exists():
        print(f"Input not found: {inp}", file=sys.stderr)
        return 2

    docs_dir = Path.cwd() / 'docs'
    docs_dir.mkdir(parents=True, exist_ok=True)

    if args.output:
        out_path = docs_dir / Path(args.output).name
    else:
        out_path = docs_dir / f"{inp.stem}_pandoc_flattened.html"

    if inp.suffix.lower() == '.odt':
        print(f"Converting ODT → HTML: {inp} → {out_path}")
        rc = run_pandoc(inp, out_path)
        if rc != 0:
            print("pandoc failed", file=sys.stderr)
            return rc
        print(f"Wrote: {out_path}")
        return 0

    if inp.suffix.lower() in {'.html', '.htm'}:
        # pass-through: copy into docs/
        print(f"Copying HTML input into docs/: {inp} → {out_path}")
        out_path.write_bytes(inp.read_bytes())
        print(f"Wrote: {out_path}")
        return 0

    print('Unsupported input format — provide .odt or .html', file=sys.stderr)
    return 3


if __name__ == '__main__':
    raise SystemExit(main())
