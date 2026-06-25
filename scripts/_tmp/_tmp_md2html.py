#!/usr/bin/env python3
"""Convertit les_refs/le_processus.md → les_refs/le_processus.html"""
import re, html as html_mod
from pathlib import Path

ROOT = Path(__file__).parent.parent
SRC  = ROOT / "les_refs" / "le_processus.md"
DST  = ROOT / "les_refs" / "le_processus.html"

md = SRC.read_text(encoding="utf-8")

# ── helpers ───────────────────────────────────────────────────────────────────

def esc(s: str) -> str:
    return html_mod.escape(s)

def inline(s: str) -> str:
    """
    Parse inline markdown gauche→droite.
    Priorité : `code` > **bold** > *italic* > texte brut.
    Tout contenu est HTML-échappé (y compris l'intérieur des code spans).
    Gère correctement **`code`** → <strong><code>…</code></strong>.
    """
    result = []
    i = 0
    n = len(s)
    while i < n:
        # Code span
        if s[i] == '`':
            j = s.find('`', i + 1)
            if j != -1:
                result.append(f'<code>{esc(s[i+1:j])}</code>')
                i = j + 1
                continue
            result.append('`')
            i += 1
            continue
        # Bold (avant italic)
        if s[i:i+2] == '**':
            j = s.find('**', i + 2)
            if j != -1:
                result.append(f'<strong>{inline(s[i+2:j])}</strong>')
                i = j + 2
                continue
            result.append('**')
            i += 2
            continue
        # Italic
        if s[i] == '*' and (i + 1 < n) and s[i+1] != '*':
            j = i + 1
            while j < n and s[j] != '*':
                j += 1
            if j < n:
                result.append(f'<em>{inline(s[i+1:j])}</em>')
                i = j + 1
                continue
        # Char ordinaire → échappé
        result.append(esc(s[i]))
        i += 1
    return ''.join(result)

# ── table ─────────────────────────────────────────────────────────────────────

def render_table(rows: list) -> str:
    def cells(row):
        return [c.strip() for c in row.strip().strip('|').split('|')]
    out = ['<table><thead><tr>']
    for c in cells(rows[0]):
        out.append(f'<th>{inline(c)}</th>')
    out.append('</tr></thead><tbody>')
    for row in rows[2:]:   # rows[1] = séparateur |---|
        out.append('<tr>')
        for c in cells(row):
            out.append(f'<td>{inline(c)}</td>')
        out.append('</tr>')
    out.append('</tbody></table>')
    return '\n'.join(out)

# ── renderer principal (récursif) ─────────────────────────────────────────────

def render_blocks(lines: list) -> str:
    """
    Convertit une liste de lignes markdown en HTML.
    Appelé pour le document entier, et récursivement pour le contenu
    des items de listes numérotées (après dé-indentation de 3 espaces).
    """
    out = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # ── ligne vide ────────────────────────────────────────────────
        if stripped == '':
            i += 1
            continue

        # ── bloc de code ──────────────────────────────────────────────
        if stripped.startswith('```'):
            lang = stripped[3:].strip()
            cls  = f' class="lang-{lang}"' if lang else ''
            body_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith('```'):
                body_lines.append(esc(lines[i]))
                i += 1
            i += 1  # clôture ```
            out.append(f'<pre><code{cls}>' + '\n'.join(body_lines) + '</code></pre>')
            continue

        # ── titre ─────────────────────────────────────────────────────
        m = re.match(r'^(#{1,6})\s+(.*)', line)
        if m:
            level = len(m.group(1))
            text  = m.group(2)
            anchor = re.sub(r'[^\w\u0600-\u06FF]', '-', text.lower()).strip('-')
            anchor = re.sub(r'-+', '-', anchor)
            out.append(f'<h{level} id="{anchor}">{inline(text)}</h{level}>')
            i += 1
            continue

        # ── séparateur HR ─────────────────────────────────────────────
        if re.match(r'^-{3,}\s*$', stripped):
            out.append('<hr>')
            i += 1
            continue

        # ── tableau ───────────────────────────────────────────────────
        if stripped.startswith('|') and stripped.endswith('|'):
            rows = []
            while i < n and lines[i].strip().startswith('|') and lines[i].strip().endswith('|'):
                rows.append(lines[i])
                i += 1
            if len(rows) >= 2:
                out.append(render_table(rows))
            continue

        # ── liste numérotée ───────────────────────────────────────────
        if re.match(r'^\d+\.\s+', line):
            out.append('<ol>')
            while i < n:
                line = lines[i]
                m2 = re.match(r'^\d+\.\s+(.*)', line)
                if not m2:
                    break
                # Première ligne de l'item
                item_lines = [m2.group(1)]
                i += 1
                # Collecte des lignes de continuation
                while i < n:
                    l = lines[i]
                    ls = l.strip()
                    if ls == '':
                        # Ligne vide : regarder en avant
                        j = i + 1
                        while j < n and lines[j].strip() == '':
                            j += 1
                        if j >= n:
                            i = j
                            break
                        next_l = lines[j]
                        if re.match(r'^\d+\.\s+', next_l):
                            # Prochain item numéroté : fin de l'item courant
                            i += 1   # consomme la ligne vide
                            break
                        elif next_l.startswith('   ') or next_l.startswith('\t'):
                            # Continuation de l'item courant
                            item_lines.append('')
                            i += 1
                        else:
                            # Fin de la liste entière
                            break
                    elif l.startswith('   '):
                        item_lines.append(l[3:])   # dé-indente 3 espaces
                        i += 1
                    elif l.startswith('\t'):
                        item_lines.append(l[1:])
                        i += 1
                    else:
                        break
                # Rendu récursif du contenu de l'item
                item_html = render_blocks(item_lines)
                out.append(f'<li>{item_html}</li>')
            out.append('</ol>')
            continue

        # ── liste à puces ─────────────────────────────────────────────
        m = re.match(r'^([ \t]*)[-*]\s+(.*)', line)
        if m:
            indent = len(m.group(1))
            out.append('<ul>')
            while i < n:
                l = lines[i]
                ls = l.strip()
                m3 = re.match(r'^([ \t]*)[-*]\s+(.*)', l)
                if m3 and len(m3.group(1)) == indent:
                    out.append(f'<li>{inline(m3.group(2))}</li>')
                    i += 1
                elif ls == '':
                    i += 1  # ligne vide tolérée dans une liste
                else:
                    break
            out.append('</ul>')
            continue

        # ── paragraphe ────────────────────────────────────────────────
        out.append(f'<p>{inline(stripped)}</p>')
        i += 1

    return '\n'.join(out)

# ── rendu du document ─────────────────────────────────────────────────────────

body = render_blocks(md.splitlines())

# ── sommaire ──────────────────────────────────────────────────────────────────

toc_lines = []
for tag in body.split('\n'):
    m = re.match(r'<h([234]) id="([^"]*)">(.*?)</h\d>', tag)
    if m:
        level, anchor, text = m.group(1), m.group(2), m.group(3)
        text_plain = re.sub(r'<[^>]+>', '', text)
        cls = {'2': 'toc-h2', '3': 'toc-h3', '4': 'toc-h4'}.get(level, 'toc-h4')
        toc_lines.append(f'<a class="{cls}" href="#{anchor}">{text_plain}</a>')

toc = '\n'.join(toc_lines)

# ── CSS ───────────────────────────────────────────────────────────────────────

CSS = """
  :root { --blue: #1a1a8c; --green: #1a7a1a; --brown: #7a4000; }
  * { box-sizing: border-box; }
  body {
    font-family: Georgia, serif;
    font-size: 15px;
    line-height: 1.7;
    background: #fafafa;
    color: #111;
    margin: 0;
  }
  #toc {
    position: fixed;
    top: 0; left: 0;
    width: 240px; height: 100vh;
    overflow-y: auto;
    background: #eef0f8;
    border-right: 1px solid #bbb;
    padding: 1em .7em 2em;
    font-family: sans-serif;
    font-size: 0.76em;
    line-height: 1.35;
  }
  #toc-title { font-weight: bold; font-size: 1.1em; margin-bottom: .6em; color: #333; }
  #toc a {
    display: block;
    text-decoration: none;
    color: var(--blue);
    padding: 1px 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  #toc a:hover { text-decoration: underline; }
  .toc-h2 { font-weight: bold; margin-top: .5em; }
  .toc-h3 { margin-left: .9em; }
  .toc-h4 { margin-left: 1.8em; color: var(--brown); font-style: italic; }
  #main {
    margin-left: 240px;
    padding: 2em 2.5em 4em;
    max-width: 960px;
  }
  h1 { font-size: 1.65em; border-bottom: 2px solid #333; padding-bottom: .3em; }
  h2 { font-size: 1.3em; border-bottom: 1px solid #aaa; padding-bottom: .15em;
       margin-top: 2em; color: var(--blue); }
  h3 { font-size: 1.12em; margin-top: 1.6em; color: var(--green); }
  h4 { font-size: 1em; margin-top: 1.3em; color: var(--brown); font-style: italic; }
  hr { border: none; border-top: 1px solid #ccc; margin: 2em 0; }
  code {
    font-family: Menlo, Consolas, monospace;
    font-size: 0.86em;
    background: #eef;
    padding: 1px 5px;
    border-radius: 3px;
  }
  pre {
    background: #f4f4f4;
    border: 1px solid #ddd;
    border-radius: 4px;
    padding: 1em 1.2em;
    overflow-x: auto;
    font-size: 0.84em;
    line-height: 1.5;
  }
  pre code { background: none; padding: 0; }
  table {
    border-collapse: collapse;
    width: 100%;
    margin: 1em 0;
    font-size: 0.91em;
  }
  th {
    background: #e8eaf6;
    border: 1px solid #bbb;
    padding: .4em .7em;
    text-align: left;
  }
  td {
    border: 1px solid #ccc;
    padding: .35em .7em;
    vertical-align: top;
  }
  tr:nth-child(even) td { background: #f9f9f9; }
  ul { margin: .4em 0 .5em 1.5em; padding: 0; }
  li { margin: .25em 0; }
  p  { margin: .5em 0; text-align: justify; }
  @media (max-width: 800px) {
    #toc  { display: none; }
    #main { margin-left: 0; padding: 1em; }
  }
"""

# ── document final ────────────────────────────────────────────────────────────

doc = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Le Processus DiSBIAC — Pipeline complet</title>
<style>{CSS}</style>
</head>
<body>
<nav id="toc">
  <div id="toc-title">Sommaire</div>
  {toc}
</nav>
<div id="main">
{body}
</div>
</body>
</html>"""

DST.write_text(doc, encoding="utf-8")
print(f"✓ Écrit : {DST}  ({len(doc):,} octets)")
