"""
04_00_tag.py — Balisage structurel du HTML normalisé

Usage : python3 scripts/04_00_tag.py docs/fichier_03h.html docs/fichier_04.html

Entrée  : *_03h.html  (produit par 03h)
Sortie  : *_04.html   (HTML balisé avec div.fascicule / div.sequence / div.lexical_entry…)

Traitements :
  • Classification de chaque bloc <p> selon les RULES (fascicule, sequence,
    sens, sub_sens, lexical_entry, …) et imbrication dans des <div class="…">
  • Attribution d'IDs stables selon l'arbre (arbre.txt) via make_id_from_path()
  • Correction du gras sur les en-têtes lexical_entry (fix_lexical_entry_bold)
  • Injection des footnotes Pandoc en info-bulles inline (tooltips CSS/JS)
  • Gestion des blocs de couverture et de l'introduction avant le premier fascicule

Dépendances : stdlib uniquement
"""

import re
import sys
from collections import defaultdict
from html.parser import HTMLParser

# ── Correction du gras sur les groupes arabe+translit ─────────────────────────

# Caractères de translittération étendus (latin de base + extensions IPA/phonétique)
# U+0100-U+024F : Latin Extended-A/B (š U+0161, ǧ U+01E7, ā U+0101, ū U+016B…)
_TR_CHARS = r"a-zA-Z\u0100-\u024F\u0250-\u02AF\u1E00-\u1EFF\u02B0-\u02FFʿʾ'"
# Mot arabe : caractères U+0600–U+06FF (lettres + harakāt + tatweel)
_AR_WORD  = r'[\u0600-\u06FF]+'
# Un groupe mot_arabe + optionnel(√ ou apostrophe) + translit + optionnel(numéro)
_PAIR_RE  = re.compile(
    rf'(?P<ar>{_AR_WORD}(?:\s+{_AR_WORD})*)'    # 1+ mots arabes
    rf'\s*(?P<sep>[√\']*)'                         # séparateur optionnel √ ou '
    rf'\s*(?P<tr>[{_TR_CHARS}][\S]*)',            # translittération
    re.UNICODE,
)


def fix_lexical_entry_bold(inner: str) -> str:
    """Enveloppe dans <strong> le groupe arabe+translit initial d'un
    lexical_entry_header quand il n'est pas déjà en gras.

    Cas traités :
    ① ARABIC_end  : "أرم <strong>'arm</strong>…"    →  "<strong>أرم 'arm</strong>…"
    ② ROOT_√      : "قري √<strong>qry</strong>…"    →  "<strong>قري √qry</strong>…"
    ③ HAMZA       : "أمت '<strong>amata</strong>"   →  "<strong>أمت 'amata</strong>"
                    ' (U+2019) = ʾ (hamza translittéré), premier char de la translit
    ④ FULL_NO_STR : "جنح √ǧnḥ – جناح ǧunāḥ…"      →  "<strong>جنح √ǧnḥ</strong>…"
    ⑤ MULTI_PAIR  : "زرنيخ zarnīḫ, زرنيق zarnīq…"  →  "<strong>زرنيخ zarnīḫ, زرنيق zarnīq</strong>…"
    ⑥ EM_wrap     : "<em>ياه</em><strong> yāh</strong>"  →  "<strong>ياه yāh</strong>"
    """
    # Texte brut du inner (sans balises)
    raw = re.sub(r'<[^>]+>', '', inner).strip()
    if not raw or not any('\u0600' <= c <= '\u06FF' for c in raw):
        return inner  # pas d'arabe, rien à faire

    # Garde : si l'arabe est déjà dans <strong> (direct ou via <em><strong>…</strong></em>)
    # → faux positif détecté par is_bare, ne rien faire
    if re.match(r'^\s*(?:<em>\s*)?<strong>[^<]*[\u0600-\u06FF]', inner, re.UNICODE):
        return inner

    # Cas ⑥ : arabe dans <em> suivi de <strong>translit</strong>
    # ex: <em>ياه</em><strong> yāh</strong>
    m6 = re.match(
        r'^\s*<em>([\u0600-\u06FF][^<]*)</em>\s*(<strong>)',
        inner, re.UNICODE
    )
    if m6:
        ar_part = m6.group(1).strip()
        rest = inner[m6.end(1) + len('</em>'):].lstrip()  # commence par <strong>
        sm = re.match(r'<strong>(.*?)</strong>', rest, re.DOTALL)
        if sm:
            bold_content = sm.group(1).strip()
            after = rest[sm.end():]
            return f'<strong>{ar_part} {bold_content}</strong>{after}'

    # Cas ①②③ : inner commence par arabe nu (+ opt √ ou ') puis <strong>
    # ③ inclut le cas "'" sans espace : "أمت '<strong>…"
    m = re.match(
        rf"^\s*({_AR_WORD}(?:\s+{_AR_WORD})*)\s*([√']*)\s*(<strong>)",
        inner, re.UNICODE
    )
    if m:
        ar_part  = m.group(1).strip()
        sep_part = m.group(2).strip()
        # sep_part = '√' ou "'" (hamza ASCII, normalisé par 03b)
        rest = inner[m.end(2):].lstrip()  # commence par <strong>
        sm = re.match(r'<strong>(.*?)</strong>', rest, re.DOTALL)
        if sm:
            bold_content = sm.group(1).strip()
            after_strong = rest[sm.end():]
            return f'<strong>{ar_part} {sep_part}{bold_content}</strong>{after_strong}'
        # Fallback : insérer le préfixe dans le <strong> ouvert
        return f'<strong>{ar_part} {sep_part}' + rest[len('<strong>'):]

    # Cas ④⑤ : aucun <strong> du tout — envelopper le(s) couple(s) initial(aux)
    # On traite aussi le cas "arabe √translit – arabe translit" (④ étendu)
    if '<strong>' not in inner:
        pos = 0
        last_end = 0
        while True:
            skip = re.match(r'^[\s,–-]*', raw[pos:])
            pos += skip.end() if skip else 0
            pm = _PAIR_RE.match(raw, pos)
            if not pm:
                break
            last_end = pm.end()
            pos = pm.end()
            # Autoriser virgule pour paire suivante (⑤), mais pas tiret (④)
            cont = re.match(r'^[\s]*,\s*', raw[pos:])
            if cont:
                pos += cont.end()
            else:
                break
        if last_end > 0:
            group_text = raw[:last_end].strip()
            inner_lstripped = inner.lstrip()
            if inner_lstripped.startswith(group_text):
                rest = inner_lstripped[len(group_text):]
                return f'<strong>{group_text}</strong>{rest}'

    return inner


# ── Extraction des footnotes ──────────────────────────────────────────────────

def extract_footnotes(html):
    """Retourne un dict {fnN: texte_plain} depuis la section footnotes Pandoc."""
    notes = {}
    # Chaque <li id="fnN">…</li> — peut s'étendre sur plusieurs lignes
    for m in re.finditer(r'<li id="(fn\d+)">(.*?)</li>', html, re.DOTALL):
        fid = m.group(1)
        inner = m.group(2)
        # Supprimer le lien retour ↩︎
        inner = re.sub(r'<a[^>]+class="footnote-back"[^>]*>.*?</a>', '', inner, flags=re.DOTALL)
        # Texte brut : conserver les balises inline légères pour lisibilité
        # mais retirer les balises de structure
        text = re.sub(r'</?p>', ' ', inner)
        text = re.sub(r'<[^>]+>', '', text)   # supprimer tout balisage restant
        text = re.sub(r'\s+', ' ', text).strip()
        notes[fid] = text
    return notes


def inject_tooltips(html, notes):
    """Remplace chaque <a class="footnote-ref" href="#fnN">…</a> par un span tooltip."""
    def replacer(m):
        href = m.group(1)          # "#fnN"
        fid  = href.lstrip('#')    # "fnN"
        num  = m.group(2)          # contenu du <sup> ou texte interne
        tip  = notes.get(fid, '')
        # Echapper les guillemets dans le tooltip
        tip_safe = tip.replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;').replace('>', '&gt;')
        return (
            f'<span class="fn-ref" tabindex="0">'
            f'<sup>{num}</sup>'
            f'<span class="fn-tip">{tip_safe}</span>'
            f'</span>'
        )
    # Forme : <a class="footnote-ref" href="#fnN" id="fnrefN" role="doc-noteref"><sup>N</sup></a>
    pattern = re.compile(
        r'<a\s[^>]*class="footnote-ref"[^>]*href="(#fn\d+)"[^>]*>'
        r'\s*<sup>(\d+)</sup>\s*</a>',
        re.DOTALL,
    )
    return pattern.sub(replacer, html)

# ── Regex d'identification (ordre : du plus spécifique au plus général) ───────
RULES = [
    (re.compile(r"^Fascicule",                                                   re.I), "fascicule"),
    (re.compile(r"^Séquences?\b",                                                re.I), "sequence"),
    (re.compile(r"^(NB\.?\d?\s?:?|Notes?\s*(préliminaires?)?\s*:?|Remarques?\s*(préliminaire|générale)?)", re.I), "nb_note_remarque"),
    (re.compile(r"^Sens\s*\d+\.\d+\.\d+",                                       re.I), "sub_sub_sens"),
    (re.compile(r"^Sens\s*\d+\.\d+",                                            re.I), "sub_sens"),
    (re.compile(r"^\d+\.\d+\.",                                                       ), "sub_sens"),
    (re.compile(r"^Sens\s*\d*\s*\.?\s*:",                                       re.I), "sens"),
    (re.compile(r"^(I{1,3}|IV|V?I{0,3}|VI{0,3}|IX|X)\.\s+\S",                      ), "semantisme"),
    (re.compile(r"^\t?\s?Autres\s+items",                                        re.I), "autres_items"),
    (re.compile(r"^\s?Noms-bases",                                               re.I), "noms_bases"),
    (re.compile(r"^Formations?\s+onomatop",                                      re.I), "form_onomatop"),
    (re.compile(r"^Interjections?\b",                                            re.I), "interjections"),
    (re.compile(r"^Mots?\s+isol",                                                re.I), "mot_isole"),
    (re.compile(r"^(Termes?\s+(scientifiques|techniques?)|Terme\s+technique)",   re.I), "termes_scitech"),
    (re.compile(r"^\t?Termes?\s+de\s+(botanique|agriculture|zoologie|élevage)",  re.I), "bota_zoo"),
    (re.compile(r"^\t?Termes?\s+d.habillement",                                 re.I), "habil"),
    (re.compile(r"^\t?Autres\s+termes",                                         re.I), "autres_termes"),
    (re.compile(r"^Terminologie\s+grammaticale",                                 re.I), "term_gram"),
    (re.compile(r"^Emprunts",                                                    re.I), "emprunts"),
    (re.compile(r"^Renvois?\s+(vers\b|\u00e0\b).*s[ée]quence\s+inv",             re.I), "renvoi_seqinv"),
    (re.compile(r"^Renvois?\s+(vers\b|\u00e0\b)",                                re.I), "renvoi_vers"),
    (re.compile(r"^Renvois?(?!\s+(vers|\u00e0)\b)",                              re.I), "renvois"),
    (re.compile(r"^Autres\s+renvois",                                           re.I), "autres_renvois"),
    (re.compile(r"^Inexpliqués",                                                 re.I), "inexpliques"),
    (re.compile(r"^Diverses\s+sortes",                                           re.I), "diverses"),
    (re.compile(r"^Le\s+cas\s+de",                                              re.I), "le_cas"),
    (re.compile(r"^Mots\s+compos",                                               re.I), "mots_composes"),
    (re.compile(r"^Formes?\s+compos",                                            re.I), "formes_composees"),
    (re.compile(r"^[\u0600-\u06FF]{2,}"),                                               "lexical_entry"),
]

# ── Système de nommage (selon les_refs/arbre.txt) ─────────────────────────────
# Préfixes des types pour la construction des IDs (lettres de l'arbre).
TYPE_PREFIX = {
    "fascicule":      "f",
    "sequence":       "q",
    "sens":           "s",
    "sub_sens":       "ss",
    "sub_sub_sens":   "sss",
    "semantisme":     "m",
    "autres_items":   "k",
    "noms_bases":     "n",
    "emprunts":       "e",
    "term_gram":      "g",
    "interjections":  "j",
    "form_onomatop":  "o",
    "mot_isole":      "t",
    "mots_composes":  "c",
    "inexpliques":    "p",
    "termes_scitech": "i",
    "le_cas":         "l",
    "diverses":       "d",
    "bota_zoo":       "z",
    "habil":          "h",
    "autres_termes":  "a",
    "renvois":        "r",
    "autres_renvois": "u",
    "renvoi_vers":    "v",
    "renvoi_seqinv":  "y",
    "lexical_entry":  "x",
}


def make_id_from_path(path: list[tuple[str, int]]) -> str:
    """Construire un ID stable à partir du chemin (liste de (type, index))."""
    parts = []
    for btype, idx in path:
        prefix = TYPE_PREFIX.get(btype)
        if not prefix:
            continue
        parts.append(f"{prefix}{idx}")
    return "-".join(parts)


# ── Enfants autorisés par type de parent ──────────────────────────────────────
CHILDREN = {
    "document":       ["fascicule"],
    "introduction":   [],
    "fascicule":      ["sequence", "nb_note_remarque"],
    "sequence":       ["semantisme", "sens", "autres_items", "nb_note_remarque"],
    "semantisme":     ["sens", "nb_note_remarque"],
    "sens":           ["sub_sens", "lexical_entry", "nb_note_remarque"],
    "sub_sens":       ["sub_sub_sens", "lexical_entry", "nb_note_remarque"],
    "sub_sub_sens":   ["lexical_entry"],
    "autres_items":   ["noms_bases", "form_onomatop", "interjections", "mot_isole",
                       "termes_scitech", "term_gram",
                       "emprunts", "renvois", "renvoi_vers", "renvoi_seqinv", "autres_renvois", "inexpliques",
                       "diverses", "le_cas",
                       "mots_composes", "formes_composees",
                       "lexical_entry", "nb_note_remarque"],
    "mots_composes":  ["lexical_entry", "nb_note_remarque"],
    "formes_composees": ["lexical_entry", "nb_note_remarque"],
    "termes_scitech": ["lexical_entry", "bota_zoo", "habil", "autres_termes", "nb_note_remarque"],
    "noms_bases":     ["lexical_entry", "nb_note_remarque"],
    "form_onomatop":  ["lexical_entry", "nb_note_remarque"],
    "interjections":  ["lexical_entry", "nb_note_remarque"],
    "mot_isole":      ["lexical_entry", "nb_note_remarque"],
    "bota_zoo":       ["lexical_entry", "nb_note_remarque"],
    "habil":          ["lexical_entry", "nb_note_remarque"],
    "autres_termes":  ["lexical_entry", "nb_note_remarque"],
    "term_gram":      ["lexical_entry", "nb_note_remarque"],
    "emprunts":       ["lexical_entry", "nb_note_remarque"],
    "renvois":        ["lexical_entry", "renvoi_vers", "renvoi_seqinv", "autres_renvois", "nb_note_remarque"],
    "renvoi_vers":    ["lexical_entry", "nb_note_remarque"],
    "renvoi_seqinv":  ["lexical_entry", "nb_note_remarque"],
    "autres_renvois": ["lexical_entry", "nb_note_remarque"],
    "inexpliques":    ["lexical_entry", "nb_note_remarque"],
    "diverses":       ["lexical_entry", "nb_note_remarque"],
    "le_cas":         ["lexical_entry", "nb_note_remarque"],
    "lexical_entry":  [],
    "nb_note_remarque": [],
}


class BlockCollector(HTMLParser):
    """Collecte les blocs <p>, <blockquote>, <table>, <section> et <ul> de premier niveau.

    Note : dans le pipeline 20_, les ex-<blockquote> sont devenus <em>\n<p>…</p>\n</em>.
    La balise <em> n'étant pas dans la liste des balises structurelles collectées,
    elle est transparente : les <p> qu'elle contient sont collectés normalement
    comme blocs de premier niveau.
    """

    def __init__(self):
        super().__init__()
        self.blocks = []
        self._depth = 0
        self._current_tag = None
        self._current_attrs = {}
        self._buf = []

    def handle_starttag(self, tag, attrs):
        # On collecte les balises de structure de haut niveau
        if tag in ("p", "blockquote", "table", "section", "ul") and self._depth == 0:
            self._current_tag = tag
            self._current_attrs = dict(attrs)
            self._buf = []
            self._depth = 1
        elif self._depth > 0:
            self._depth += 1
            attr_str = "".join(f' {k}="{v}"' if v else f" {k}" for k, v in attrs)
            self._buf.append(f"<{tag}{attr_str}>")

    def handle_endtag(self, tag):
        if self._depth == 0:
            return
        self._depth -= 1
        if self._depth == 0:
            self.blocks.append((self._current_tag, self._current_attrs, "".join(self._buf)))
            self._current_tag = None
            self._current_attrs = {}
            self._buf = []
        else:
            self._buf.append(f"</{tag}>")

    def handle_data(self, data):
        if self._depth > 0:
            self._buf.append(data)

    def handle_entityref(self, name):
        if self._depth > 0:
            self._buf.append(f"&{name};")

    def handle_charref(self, name):
        if self._depth > 0:
            self._buf.append(f"&#{name};")

    def handle_startendtag(self, tag, attrs):
        if self._depth > 0:
            attr_str = "".join(f' {k}="{v}"' for k, v in attrs if v)
            self._buf.append(f"<{tag}{attr_str}/>")


# Types dont le header doit être en italique
ITALIC_HEADER = {
    "sens", "sub_sens", "sub_sub_sens",
    "semantisme",
    "autres_items", "noms_bases", "form_onomatop", "interjections", "mot_isole", "termes_scitech",
    "bota_zoo", "habil", "autres_termes", "term_gram",
    "emprunts", "renvois", "renvoi_vers", "renvoi_seqinv", "autres_renvois", "inexpliques",
    "diverses", "le_cas",
    "mots_composes", "formes_composees",
}

# Types dans lesquels les <p> non classifiés avant le premier mot arabe
# doivent être mis en italique (continuation de la description du sens)
SENS_TYPES = {"sens", "sub_sens", "sub_sub_sens"}


_INTRO_TITLE = re.compile(
    r"^(Introduction|La\s+résolution\s+du\s+puzzle"
    r"|La\s+micro-structure"
    r"|Remarques?\s*:?"
    r"|Conclusion)\s*$",
    re.I,
)

# Références flottantes à l'intérieur des lexical_entry
_REF_FLOTTANTE = re.compile(
    r"^(Variantes?\s*\d*\s*:|Rapprochements?\s*[\d:]*\s*:|Extensions?\s*\d*\s*:"
    r"|Croisements?\s*\d*\s*:|Dérivés?\s*\d*\s*:|Voir\s+aussi\b)",
    re.I,
)
_REF_TYPE = {
    "variante":      "variante",
    "rapprochement": "rapprochement",
    "extension":     "extension",
    "croisement":    "croisement",
    "dérivé":        "derive",
    "voir aussi":    "voir-aussi",
}

def ref_flottante_class(raw):
    """Retourne la classe CSS si c'est une référence flottante, sinon None."""
    m = _REF_FLOTTANTE.match(raw)
    if not m:
        return None
    key = re.sub(r'\s*\d+\s*:?$', '', m.group(1)).strip().rstrip(':').lower()
    for k, v in _REF_TYPE.items():
        if key.startswith(k):
            return f"ref-flottante ref-{v}"
    return "ref-flottante"


def classify(text):
    t = text.strip()
    for pat, btype in RULES:
        if pat.search(t):
            return btype
    return None


def pop_until_accepts(stack, btype, out):
    while len(stack) > 1:
        if btype in CHILDREN.get(stack[-1], []):
            break
        # Ne jamais fermer un fascicule sauf pour ouvrir un autre fascicule
        if stack[-1] == 'fascicule' and btype != 'fascicule':
            break
        out.append(f'</div><!-- /{stack.pop()} -->')


def process(input_path, output_path):
    with open(input_path, encoding="utf-8") as f:
        html = f.read()

    # Extraire les footnotes AVANT de parser les blocs
    notes = extract_footnotes(html)

    collector = BlockCollector()
    collector.feed(html)
    blocks = collector.blocks

    out = []
    out.append("<!DOCTYPE html>")
    out.append('<html lang="fr">')
    out.append("""<head><meta charset='utf-8'><title>DiSBIAC</title>
<style>
  /* couverture : police, tailles et emphases provenant de l'ODT original */
  .cover_author { font-family: 'Times New Roman', serif; font-size: 20pt; font-weight: normal; font-style: normal; }
  .cover_title  { font-family: 'Times New Roman', serif; font-size: 26pt; font-weight: bold;   font-style: italic; }
  .cover_collab { font-family: 'Times New Roman', serif; font-size: 18pt; font-weight: normal; font-style: normal; }
  /* Couverture : table centrée + section droits/contact centrée */
  table { margin: 0 auto; text-align: center; }
  .cover-info { text-align: center; border: none !important; background: transparent !important;
    margin: 1.5em auto !important; padding: 0 !important; }

  body { font-family: serif; max-width: 960px; margin: 2em auto; background: #f9f9f9; text-align: justify; }

  /* Cadres colorés par niveau */
  div[class] { border-left-width: 1px; border-left-style: solid; margin: 4px 0 4px 8px; padding: 4px 6px; }

  .document       { border-left-color: #000; background: #fff; }
  .introduction   { border-left-color: #888; background: #f5f5f5; }
  .fascicule      { border-left-color: #1a1a8c; background: #eef0ff; }
  .sequence       { border-left-color: #1a7a1a; background: #f0fff0; }
  .sens           { border-left-color: #b8860b; background: #fffdf0; }
  .semantisme     { border-left-color: #7a6000; background: #fffbe8; }
  .semantisme > p { font-weight: bold; }
  .sub_sens       { border-left-color: #c06000; background: #fff8f0; }
  .sub_sub_sens   { border-left-color: #a00000; background: #fff5f5; }
  .lexical_entry  { border-left-color: #c06080; background: #fff0f4; margin-left: 0; }
  .autres_items   { border-left-color: #6a0dad; background: #fdf0ff; }
  .noms_bases, .form_onomatop, .interjections, .mot_isole, .termes_scitech,
  .bota_zoo, .habil, .autres_termes, .term_gram,
  .emprunts, .renvois, .renvoi_vers, .renvoi_seqinv, .autres_renvois, .inexpliques,
  .diverses, .le_cas,
  .mots_composes, .formes_composees { border-left-color: #888; background: #f8f8ff; }
  .nb_note_remarque { border-left-color: #aaa; background: #f5f5f5; font-style: italic; }
  .fascicule > .nb_note_remarque { font-style: normal; }

  /* Texte */
  p { margin: 2px 0; }
  p.sens_desc { font-style: italic; color: #444; }
  p[class$="_header"] { font-weight: normal; margin-bottom: 4px; }
  .fascicule > p { font-weight: bold; font-size: 1.1em; }
  .sequence > p  { font-weight: bold; }

  /* Références flottantes (Variante, Extension, Rapprochement…) */
  p.ref-flottante {
    margin: 2px 0 2px 1.5em;
    font-size: 0.93em;
    color: #333;
    border-left: 2px solid #bbb;
    padding-left: 6px;
  }
  p.ref-variante      { border-left-color: #4a90d9; }
  p.ref-extension     { border-left-color: #2e8b57; }
  p.ref-rapprochement { border-left-color: #d4820a; }
  p.ref-croisement    { border-left-color: #9b3090; }
  p.ref-derive        { border-left-color: #c0392b; }
  p.ref-voir-aussi    { border-left-color: #777;    font-style: italic; }

  /* Listes numérotées dans l'introduction */
  p.intro-list-item {
    margin: 3px 0 3px 2.5em;
    text-indent: -2.5em;
    padding-left: 2.5em;
  }

  /* Listes à puces : réduire l'espacement vertical pour uniformiser avec le texte */
  ul {
    margin: 2px 0;
    padding-left: 1.5em;
  }
  li {
    margin: 0;
    padding: 0;
    list-style-position: outside;
  }

  /* Texte de continuation après une liste à puces (même indentation que le contenu de <li>) */
  p.sens_desc.list-continuation {
    margin-left: 2.5em;
  }

  /* Mots qui ne doivent pas être italicisés (e.g. "conséquences") même dans un bloc italic */
  span.no-italic {
    font-style: normal;
  }
  p.intro-title {
    font-weight: bold;
    font-size: 1.05em;
    margin: 1em 0 0.3em 0;
  }

  /* Footnotes en info-bulles */
  .fn-ref { position: relative; display: inline-block; cursor: help; }
  .fn-ref sup { color: #1a1a8c; font-size: 0.75em; }
  .fn-tip {
    display: none;
    position: absolute;
    bottom: 1.4em; left: 50%; transform: translateX(-50%);
    width: 28em; max-width: 90vw;
    background: #fffbe6; border: 1px solid #b8860b;
    border-radius: 4px; padding: 6px 9px;
    font-size: 0.82em; font-style: normal; color: #222;
    line-height: 1.4; z-index: 400;
    white-space: normal; text-align: left;
    box-shadow: 0 2px 6px rgba(0,0,0,.2);
  }
  .fn-ref:hover .fn-tip,
  .fn-ref:focus .fn-tip  { display: block; }
  /* Zone de survol étendue au mot précédant le numéro */
  .fn-word-wrap { cursor: help; }
  .fn-word-wrap:hover .fn-tip { display: block; }
  /* Tooltip sous le mot quand manque de place au-dessus */
  .fn-ref.fn-below .fn-tip { bottom: auto; top: 1.6em; }
</style>
</head>""")
    out.append("<body>")
    out.append('<div class="document">')

    stack = ["document"]
    path: list[tuple[str, int]] = []              # chemin courant (types + indices)
    counters_stack = [defaultdict(int)]           # compteurs d'occurrence par parent
    intro_open = False
    cover_info_open = False
    fascicule_seen = False

    def id_attr(attrs: dict) -> str:
        """Return string for id attribute if present in attrs."""
        if attrs and 'id' in attrs:
            return f' id="{attrs["id"]}"'
        return ''

    prev_tag = None
    list_continuation = False
    for tag_name, attrs, inner in blocks:

        # Injecter les tooltips footnotes dans le contenu du bloc
        inner = inject_tooltips(inner, notes)

        if tag_name == "table":
            out.append(f"<table>{inner}</table>")
            continue

        if tag_name == "section":
            # Section footnotes Pandoc : supprimée (remplacée par tooltips inline)
            continue

        raw = re.sub(r"<[^>]+>", "", inner).strip()

        # <p> commençant par ">" = sous-thème de sens (ex-blockquote dans le nouveau
        # pipeline : les <p>&gt;…</p> à l'intérieur des <em> sont collectés comme
        # blocs ordinaires ; le HTMLParser décode &gt; → > dans handle_data)
        if tag_name == "p" and raw.startswith(">"):
            inner_clean = re.sub(r"</?em>", "", inner)
            out.append(f'<p class="sens_desc list-continuation"><em>{inner_clean}</em></p>')
            prev_tag = tag_name
            list_continuation = True
            continue

        # Préserver les listes (<ul><li>…) : elles ne doivent pas être traitées
        # comme des paragraphes ordinaires (sinon elles disparaissent).
        if tag_name == "ul":
            out.append(f"<ul>{inner}</ul>")
            prev_tag = tag_name
            list_continuation = True
            continue

        btype = classify(raw)

        # Avant le premier fascicule → cover-info (centré) puis introduction
        if not fascicule_seen and btype != "fascicule":
            raw_plain = re.sub(r"<[^>]+>", "", inner).strip()
            ida = id_attr(attrs)
            if _INTRO_TITLE.match(raw_plain):
                # Fermer le cover-info s'il est ouvert
                if cover_info_open:
                    out.append("</div><!-- /cover-info -->")
                    cover_info_open = False
                # Ouvrir l'introduction
                if not intro_open:
                    out.append('<div class="introduction">')
                    stack.append("introduction")
                    intro_open = True
                out.append(f'<p{ida} class="intro-title">{raw_plain}</p>')
            else:
                # Paragraphes avant le titre Introduction → section centrée
                if not intro_open and not cover_info_open:
                    out.append('<div class="cover-info">')
                    cover_info_open = True
                # Items numérotés de l'intro (<strong>N</strong>. texte)
                if re.match(r'^\s*<strong>\d+</strong>\.', inner):
                    out.append(f'<p{ida} class="intro-list-item">{inner}</p>')
                else:
                    out.append(f"<p{ida}>{inner}</p>")
            continue

        # Fermeture du cover-info et de l'introduction
        if btype == "fascicule":
            if cover_info_open:
                out.append("</div><!-- /cover-info -->")
                cover_info_open = False
            if intro_open:
                out.append("</div><!-- /introduction -->")
                stack.pop()
                intro_open = False

        if btype is None:
            ref_cls = ref_flottante_class(raw)
            if ref_cls:
                out.append(f'<p class="{ref_cls}">{inner}</p>')
            elif stack[-1] in SENS_TYPES:
                inner_clean = re.sub(r"</?em>", "", inner)
                out.append(f'<p class="sens_desc list-continuation"><em>{inner_clean}</em></p>')
                list_continuation = True
            else:
                out.append(f"<p>{inner}</p>")
                list_continuation = False
            prev_tag = tag_name
            continue

        pop_until_accepts(stack, btype, out)

        # Maintenir le chemin (path) et les compteurs en phase avec la pile de blocs
        # (stack) lorsque des blocs sont fermés par pop_until_accepts().
        while len(path) > len(stack) - 1:
            path.pop(); counters_stack.pop()

        # Correction structurelle : renvoi_vers / autres_renvois apparaissant
        # directement dans autres_items sans rubrique "Renvois" parent
        # (oubli de l'auteur dans l'ODT source).
        # On injecte une div.renvois synthétique avant d'ouvrir la sous-rubrique.
        if btype in ('renvoi_vers', 'renvoi_seqinv', 'autres_renvois') and stack[-1] == 'autres_items':
            parent_counters = counters_stack[-1]
            rv_idx = parent_counters.get('renvois', 0) + 1
            parent_counters['renvois'] = rv_idx
            path.append(('renvois', rv_idx))
            counters_stack.append(defaultdict(int))

            div_id = f' id="{make_id_from_path(path)}"'
            out.append(f'<div class="renvois"{div_id}>')
            out.append('<p class="renvois_header"><em>Renvois</em></p>')
            stack.append('renvois')

        # Calcul d'un ID stable selon l'arbre (lettres + numéros par niveau)
        parent_counters = counters_stack[-1]
        idx = parent_counters.get(btype, 0) + 1
        parent_counters[btype] = idx
        path.append((btype, idx))
        counters_stack.append(defaultdict(int))

        div_id = ''
        if btype in TYPE_PREFIX:
            div_id = f' id="{make_id_from_path(path)}"'

        out.append(f'<div class="{btype}"{div_id}>')
        if btype in ITALIC_HEADER:
            inner_clean = re.sub(r"</?(?:em|strong)>", "", inner)
            if btype == "semantisme":
                out.append(f'<p class="{btype}_header"><strong><em>{inner_clean}</em></strong></p>')
            else:
                out.append(f'<p class="{btype}_header"><em>{inner_clean}</em></p>')
        elif btype == "lexical_entry":
            out.append(f'<p class="{btype}_header">{fix_lexical_entry_bold(inner)}</p>')
        else:
            out.append(f'<p class="{btype}_header">{inner}</p>')
        stack.append(btype)

        if btype == "fascicule":
            fascicule_seen = True

    while stack:
        out.append(f"</div><!-- /{stack.pop()} -->")

    out.append("""
<script>
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.fn-ref').forEach(function (ref) {
      var parent  = ref.parentNode;
      var prev    = ref.previousSibling;
      var wrapper = document.createElement('span');
      wrapper.className = 'fn-word-wrap';

      if (prev && prev.nodeType === 3) {
        /* Noeud texte : extraire le dernier mot */
        var txt = prev.textContent;
        var m   = txt.match(/^([\\s\\S]*\\s)?(\\S+\\s*)$/);
        var before = (m && m[1]) ? m[1] : '';
        var word   = (m && m[2]) ? m[2] : txt;
        if (before) { prev.textContent = before; }
        else        { parent.removeChild(prev); }
        wrapper.appendChild(document.createTextNode(word));
        parent.insertBefore(wrapper, ref);
      } else if (prev && prev.nodeType === 1) {
        /* Element inline (ex : <em>, <strong>) : l'englober avec fn-ref */
        parent.insertBefore(wrapper, prev);
        wrapper.appendChild(prev);
      } else {
        /* Pas de predecesseur : envelopper seulement fn-ref */
        parent.insertBefore(wrapper, ref);
      }
      wrapper.appendChild(ref);

      /* Positionnement adaptatif : vertical (au-dessus/dessous) + horizontal (dans le cadre) */
      wrapper.addEventListener('mouseenter', function () {
        var tip = ref.querySelector('.fn-tip');
        var prevD = tip.style.display, prevV = tip.style.visibility;
        /* Réinitialiser tout ajustement précédent */
        tip.style.marginLeft = '';
        tip.style.visibility = 'hidden';
        tip.style.display    = 'block';
        var tipH    = tip.offsetHeight;
        /* Correction horizontale : rester dans la zone de contenu */
        var tipRect   = tip.getBoundingClientRect();
        var pad       = 8; /* marge minimale, px */
        var bodyRect  = document.body.getBoundingClientRect();
        var minLeft   = bodyRect.left + pad;
        var maxRight  = bodyRect.right - pad;
        if (tipRect.right > maxRight) {
          /* Déborde à droite : décaler vers la gauche */
          tip.style.marginLeft = (maxRight - tipRect.right) + 'px';
        } else if (tipRect.left < minLeft) {
          /* Déborde dans le panneau de nav (gauche) : décaler vers la droite */
          tip.style.marginLeft = (minLeft - tipRect.left) + 'px';
        }
        tip.style.display    = prevD;
        tip.style.visibility = prevV;
        /* Basculer en-dessous si manque de place au-dessus */
        var spaceAbove = wrapper.getBoundingClientRect().top;
        ref.classList.toggle('fn-below', spaceAbove < tipH + 20);
      });
    });
  });
})();
</script>""")
    out.append("</body></html>")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))

    print(f"✓ Écrit : {output_path}  ({len(blocks)} blocs traités)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage : python3 scripts/04_00_tag.py <input_03h.html> <output_04.html>")
        sys.exit(1)
    process(sys.argv[1], sys.argv[2])
