"""
Exercice : 100 premiers mots arabes de 04.html vs schèmes YAML.

MÉTHODE :
  1. Matching flexible : comparaison mot arabe brut (avec harakāt éventuels,
     shadda, madda, ta marbuta) aux patterns YAML, après expansion madda/shadda.
     - Pour chaque position consonantique :
         role R (ف/ع/ل) = joker libre
         role Z (autre lettre) = valeur fixe à vérifier
     - Ta marbuta finale ignorée des deux côtés pour la comparaison
  2. Si mot vocalisé et plusieurs candidats : discrimination vocalique
  3. Extraction racine = consonnes aux positions R dans le pattern retenu

Sortie CSV : ar_word, tr_word, statut, schema_yaml, methode, racine, p_text
"""

import re, yaml, csv
from bs4 import BeautifulSoup

HTML_FILE = "/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/docs/20260325_DiSBIAC_04.html"
YAML_FILE = "/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/les_refs/schemas_v2_adapted.yaml"
OUT_CSV   = "/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/travail/yaml_match_100.csv"
N = 100

HARAKAAT = frozenset("\u064B\u064C\u064D\u064E\u064F\u0650\u0652\u0653\u0654\u0655\u0656\u0657\u0658\u0670")
SHADDA   = "\u0651"
MADDA    = "\u0622"   # آ
HAMZA    = "\u0621"   # ء
ALIF     = "\u0627"   # ا
TA_MARB  = "\u0629"   # ة
RADICALS = frozenset("فعل")
VOC_SHORT = {"\u064E": "a", "\u064F": "u", "\u0650": "i"}
VOC_LONG_MARKER = {ALIF: "ā", "\u0648": "ū", "\u064A": "ī"}


def tokenise(s: str, is_pattern: bool) -> list:
    """
    Retourne une liste de tokens :
      {'k': 'C', 'v': char, 'r': 'R'|'Z'|None}   consonne
      {'k': 'V', 'v': str}                          voyelle
    is_pattern=True → les ف/ع/ل reçoivent r='R', les autres consonnes r='Z'
    is_pattern=False → toutes les consonnes reçoivent r=None
    Expansion madda et shadda effectuées dans les deux cas.
    """
    s = s.replace(MADDA, HAMZA + ALIF)
    toks = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == SHADDA:
            # Doubler la dernière consonne
            prev_c = next((t for t in reversed(toks) if t['k'] == 'C'), None)
            if prev_c:
                toks.append({'k': 'C', 'v': prev_c['v'], 'r': prev_c['r']})
            i += 1; continue
        if c in HARAKAAT:
            v = VOC_SHORT.get(c, None)
            if v:
                toks.append({'k': 'V', 'v': v})
            i += 1; continue
        # Voyelle longue : alif/waw/ya après une voyelle courte
        if c in VOC_LONG_MARKER and toks and toks[-1]['k'] == 'V':
            long_map = {"a": "ā", "u": "ū", "i": "ī"}
            short = toks[-1]['v']
            if short in long_map:
                toks[-1]['v'] = long_map[short]   # allonger
            i += 1; continue
        # Consonne ordinaire
        role = ('R' if c in RADICALS else 'Z') if is_pattern else None
        toks.append({'k': 'C', 'v': c, 'r': role})
        i += 1
    return toks


def cons(toks): return [t for t in toks if t['k'] == 'C']
def vocs(toks): return [t['v'] for t in toks if t['k'] == 'V']


def match(word_toks, pat_toks):
    """
    Aligne consonnes du mot avec celles du pattern (ta marbuta finale exclue).
    Retourne (ok, racine) ou (False, '').
    """
    wc = [t for t in cons(word_toks) if t['v'] != TA_MARB]
    pc = [t for t in cons(pat_toks)  if t['v'] != TA_MARB]
    if len(wc) != len(pc):
        return False, ""
    radicals = []
    for wt, pt in zip(wc, pc):
        if pt['r'] == 'R':
            radicals.append(wt['v'])
        else:  # Z : la lettre du mot doit correspondre exactement
            if wt['v'] != pt['v']:
                return False, ""
    return True, "".join(radicals)


def voc_match(word_toks, pat_toks):
    """Vrai si les voyelles du mot (si présentes) sont compatibles avec le pattern."""
    wv = vocs(word_toks)
    pv = vocs(pat_toks)
    if not wv:
        return True   # mot non vocalisé → pas d'infirmation
    n = min(len(wv), len(pv))
    return wv[:n] == pv[:n]


def collect_patterns(obj, path=""):
    res = []
    if isinstance(obj, dict):
        if "pattern" in obj:
            res.append((obj["pattern"], path))
        for k, v in obj.items():
            res.extend(collect_patterns(v, path + "/" + str(k)))
    elif isinstance(obj, list):
        for item in obj:
            res.extend(collect_patterns(item, path))
    return res


AR_RE = re.compile(r"[\u0600-\u06FF√]+")

def split_strong(text):
    ar = " ".join(AR_RE.findall(text)).strip()
    tr = re.sub(r"\s+", " ", AR_RE.sub(" ", text).replace("√", " ")).strip()
    return ar, tr


def main():
    with open(YAML_FILE, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    raw = collect_patterns(data.get("schemas", {}))
    seen = {}
    for pat, path in raw:
        if pat not in seen:
            seen[pat] = path

    patterns = []
    for pat, path in seen.items():
        toks = tokenise(pat, is_pattern=True)
        patterns.append({"pat": pat, "path": path, "toks": toks})
    print(f"Patterns YAML uniques : {len(patterns)}")

    with open(HTML_FILE, encoding="utf-8") as f:
        soup = BeautifulSoup(f, "lxml")
    entries = soup.find_all("p", class_="lexical_entry_header")
    print(f"Entrées HTML totales  : {len(entries)}")

    rows = []
    for p in entries[:N]:
        strong = p.find("strong")
        if not strong:
            continue
        ar_word, tr_word = split_strong(strong.get_text(" ", strip=True))
        p_text = p.get_text(" ", strip=True)
        first_ar = ar_word.split()[0] if ar_word else ""
        if not first_ar:
            continue

        wtoks = tokenise(first_ar, is_pattern=False)

        # Passe 1 : matching consonantique
        candidats = []
        for pd in patterns:
            ok, racine = match(wtoks, pd["toks"])
            if ok:
                candidats.append({"pat": pd["pat"], "path": pd["path"],
                                   "racine": racine, "methode": 1})

        # Passe 2 : discrimination vocalique si mot vocalisé et > 1 candidat
        if len(candidats) > 1 and vocs(wtoks):
            strict = []
            for c in candidats:
                pt = tokenise(c["pat"], is_pattern=True)
                if voc_match(wtoks, pt):
                    strict.append({**c, "methode": 2})
            if strict:
                candidats = strict

        # Dédupliquer sur la racine
        racines = {}
        for c in candidats:
            if c["racine"] not in racines:
                racines[c["racine"]] = c

        uniques = list(racines.keys())

        if not uniques:
            statut, racine_f, schema_f, meth = "non-identifié", "", "", ""
        elif len(uniques) == 1:
            statut = "identifié"
            racine_f = uniques[0]
            schema_f = racines[racine_f]["pat"]
            meth     = str(racines[racine_f]["methode"])
        else:
            statut   = "ambigu"
            racine_f = " | ".join(uniques)
            schema_f = " | ".join(racines[r]["pat"] for r in uniques)
            meth     = "1"

        rows.append({"ar_word": ar_word, "tr_word": tr_word,
                     "statut": statut, "schema_yaml": schema_f,
                     "methode": meth, "racine": racine_f,
                     "p_text": p_text[:200]})

    fields = ["ar_word","tr_word","statut","schema_yaml","methode","racine","p_text"]
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, fieldnames=fields).writeheader()
        csv.DictWriter(f, fieldnames=fields).writerows(rows)
    # ré-écrire proprement
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    n_id  = sum(1 for r in rows if r["statut"] == "identifié")
    n_amb = sum(1 for r in rows if r["statut"] == "ambigu")
    n_no  = sum(1 for r in rows if r["statut"] == "non-identifié")
    print(f"\nCSV : {OUT_CSV}")
    print(f"  identifié     : {n_id}/{len(rows)}")
    print(f"  ambigu        : {n_amb}/{len(rows)}")
    print(f"  non-identifié : {n_no}/{len(rows)}")
    print()
    print(f"{'ar_word':20s} {'tr_word':25s} {'statut':14s} {'m':1s} {'racine'}")
    print("-"*80)
    for r in rows:
        print(f"{r['ar_word']:20s} {r['tr_word']:25s} {r['statut']:14s} "
              f"{r['methode']:1s} {r['racine'][:30]}")

if __name__ == "__main__":
    main()
