# Référence des commandes Unix — DiSBIAC

> Document de référence pour les commandes shell utilisées dans ce projet.
> Shell : **zsh** (macOS). Les exemples sont orientés vers les fichiers du projet.

---

## Table des matières

1. [Navigation et liste](#1-navigation-et-liste)
2. [Recherche dans les fichiers](#2-recherche-dans-les-fichiers)
3. [Affichage et pagination](#3-affichage-et-pagination)
4. [Transformation de texte](#4-transformation-de-texte)
5. [Fichiers et répertoires](#5-fichiers-et-répertoires)
6. [Processus et jobs](#6-processus-et-jobs)
7. [Python et environnements](#7-python-et-environnements)
8. [Réseau](#8-réseau)
9. [Redirections et pipelines](#9-redirections-et-pipelines)
10. [Divers utiles](#10-divers-utiles)

---

## 1. Navigation et liste

### `ls` — lister les fichiers

```bash
ls                    # liste simple du répertoire courant
ls -l                 # liste longue : permissions, taille, date
ls -lh                # idem, taille lisible (K, M, G)
ls -la                # inclut les fichiers cachés (. et ..)
ls -lt                # trié par date, plus récent en premier
ls scripts/           # liste un répertoire donné
ls docs/*.html        # glob : tous les .html dans docs/
```

**Détail d'une ligne `-l`** :
```
-rw-r--r--  1  user  staff  14M  15 mar 14:32  20260305_DiSBIAC_nav.html
│           │         │      │    │             └── nom
│           │         │      │    └── date de modification
│           │         │      └── taille
│           │         └── groupe
│           └── nombre de liens
└── type+permissions (- = fichier, d = répertoire, l = lien)
```

### `pwd` — répertoire courant

```bash
pwd   # affiche le chemin absolu du répertoire courant
```

### `cd` — changer de répertoire

```bash
cd /Volumes/SSD_JMG/00.General/19_DiSBIAC_html3
cd scripts/           # relatif
cd ..                 # répertoire parent
cd -                  # répertoire précédent
cd ~                  # répertoire personnel
```

---

## 2. Recherche dans les fichiers

### `grep` — chercher un motif (texte fixe ou regex basique)

```bash
grep "pattern" fichier.txt          # chercher dans un fichier
grep -n "pattern" fichier.txt       # avec numéros de ligne
grep -c "pattern" fichier.txt       # compter les occurrences
grep -i "pattern" fichier.txt       # insensible à la casse
grep -r "pattern" scripts/          # récursif dans un répertoire
grep -v "pattern" fichier.txt       # lignes ne contenant PAS le motif
grep -l "pattern" docs/*.html       # noms des fichiers qui contiennent
grep -o "pattern" fichier.txt       # afficher uniquement la partie qui correspond
grep -A 3 "pattern" fichier.txt     # + 3 lignes après
grep -B 2 "pattern" fichier.txt     # + 2 lignes avant
grep -w "mot" fichier.txt           # mot entier seulement (word boundary)
```

**Exemples projet** :
```bash
grep -c 'class="fascicule"' docs/20260305_DiSBIAC_tagged.html    # → 27
grep -n "bodyLeft\|minLeft" scripts/03_tag.py                    # chercher plusieurs patterns
grep -o 'id="[^"]*"' docs/20260305_DiSBIAC_nav.html | head -20  # extraire tous les ids
```

**Astuce `\|`** : en grep basique, `\|` est l'alternance (OU). Préférer `egrep`/`grep -E` pour les regex étendues.

---

### `egrep` / `grep -E` — grep avec regex étendue (ERE)

```bash
egrep "mot1|mot2" fichier.txt         # alternance sans backslash
grep -E "mot1|mot2" fichier.txt       # équivalent
grep -E "^Renvois?\s+(vers|à)" f.txt  # quantificateurs +, ?, {n}
grep -E "\b(sens|sub_sens)\b" f.txt   # word boundaries
```

**Différence grep / egrep** :

| Syntaxe | grep (BRE) | egrep / grep -E (ERE) |
|---|---|---|
| alternance | `mot1\|mot2` | `mot1\|mot2` |
| quantificateur + | `\+` | `+` |
| groupes | `\(...\)` | `(...)` |
| ? optionnel | `\?` | `?` |

---

### `find` — chercher des fichiers par nom/propriété

```bash
find . -name "*.py"                   # tous les .py récursivement
find . -name "*.html" -newer f.txt    # plus récents que f.txt
find . -type f -size +1M              # fichiers > 1 Mo
find scripts/ -name "_*.py"           # scripts temporaires (préfixe _)
find . -name "__pycache__" -type d    # trouver les répertoires cache
```

---

## 3. Affichage et pagination

### `head` — afficher le début d'un fichier

```bash
head fichier.txt          # 10 premières lignes (défaut)
head -20 fichier.txt      # 20 premières lignes
head -c 500 fichier.txt   # 500 premiers octets
```

**Usage courant** : limiter la sortie d'une commande longue :
```bash
grep -o 'id="[^"]*"' docs/20260305_DiSBIAC_nav.html | head -30
```

---

### `tail` — afficher la fin d'un fichier

```bash
tail fichier.txt          # 10 dernières lignes
tail -20 fichier.txt      # 20 dernières lignes
tail -f fichier.log       # suivre en temps réel (utile pour logs)
tail -c 200 fichier.txt   # 200 derniers octets
```

**Combinaison head + tail** (extraire lignes 50 à 60) :
```bash
head -60 fichier.txt | tail -11
```

---

### `less` — paginer un fichier (navigation interactive)

```bash
less fichier.txt          # ouvrir
less docs/20260305_DiSBIAC_nav.html
```

**Touches dans less** :

| Touche | Action |
|---|---|
| `espace` / `f` | page suivante |
| `b` | page précédente |
| `g` | début du fichier |
| `G` | fin du fichier |
| `/motif` | chercher vers l'avant |
| `?motif` | chercher vers l'arrière |
| `n` | occurrence suivante |
| `q` | quitter |

---

### `cat` — afficher / concaténer des fichiers

```bash
cat fichier.txt                       # afficher entièrement
cat f1.txt f2.txt > fusion.txt        # concaténer vers un nouveau fichier
cat f1.txt f2.txt >> existant.txt     # ajouter à la fin d'un fichier existant
cat -n fichier.txt                    # afficher avec numéros de ligne
```

**Note** : pour les gros fichiers, préférer `less` (cat charge tout en mémoire).

---

### `nl` — numéroter les lignes

```bash
nl fichier.txt              # numéroter les lignes non vides
nl -b a fichier.txt         # numéroter toutes les lignes (y compris vides)
nl -v 0 fichier.txt         # commencer à 0
```

Similaire à `cat -n` mais avec plus d'options de formatage.

---

## 4. Transformation de texte

### `awk` — traitement par colonnes / champs

`awk` lit ligne par ligne et découpe en champs séparés par un délimiteur (espace par défaut).

```bash
awk '{print $1}' fichier.txt           # 1ère colonne
awk '{print $NF}' fichier.txt          # dernière colonne
awk -F ',' '{print $2}' data.csv       # colonne 2 d'un CSV (séparateur ,)
awk -F ',' 'NR > 1 {print $1, $3}' data.csv  # sauter la 1ère ligne (header)
awk '{print NR, $0}' fichier.txt       # ajouter numéros de ligne
awk '$3 > 100' data.csv                # filtrer : lignes où colonne 3 > 100
awk 'END {print NR}' fichier.txt       # compter le nombre de lignes
awk -F ',' '{sum += $2} END {print sum}' data.csv  # sommer colonne 2
```

**Exemples projet** :
```bash
# Extraire les IDs et leur classe depuis le HTML
grep -o 'id="[^"]*" class="[^"]*"' docs/20260305_DiSBIAC_nav.html \
  | awk -F'"' '{print $2, $4}'
```

---

### `sed` — éditeur de flux (substitution, suppression)

```bash
sed 's/ancien/nouveau/' fichier.txt          # remplacer 1ère occurrence par ligne
sed 's/ancien/nouveau/g' fichier.txt         # remplacer toutes les occurrences
sed 's/ancien/nouveau/gi' fichier.txt        # insensible à la casse
sed -i '' 's/foo/bar/g' fichier.txt          # modifier en place (macOS : -i '')
sed -n '10,20p' fichier.txt                  # afficher lignes 10 à 20
sed '/pattern/d' fichier.txt                 # supprimer les lignes qui matchent
sed 's/<[^>]*>//g' fichier.html              # supprimer les balises HTML
sed -n 's/.*id="\([^"]*\)".*/\1/p' f.html   # extraire valeurs d'attribut id
```

**Note macOS** : `sed -i ''` (guillemets vides obligatoires) vs Linux `sed -i`.

---

### `wc` — compter lignes, mots, octets

```bash
wc fichier.txt             # lignes  mots  octets
wc -l fichier.txt          # lignes seulement
wc -w fichier.txt          # mots seulement
wc -c fichier.txt          # octets
wc -m fichier.txt          # caractères (utile pour UTF-8)

# Compter les résultats d'un grep
grep -c 'class="fascicule"' docs/20260305_DiSBIAC_tagged.html
# ou :
grep 'class="fascicule"' docs/20260305_DiSBIAC_tagged.html | wc -l
```

---

### `diff` — comparer deux fichiers

```bash
diff fichier1.txt fichier2.txt          # différences ligne par ligne
diff -u fichier1.txt fichier2.txt       # format unifié (+ lisible, standard git)
diff -i fichier1.txt fichier2.txt       # insensible à la casse
diff -w fichier1.txt fichier2.txt       # ignorer espaces blancs
diff -r rep1/ rep2/                     # comparer deux répertoires récursivement
diff <(sort f1.txt) <(sort f2.txt)      # comparer après tri (process substitution)
```

**Lecture du format unifié** :
```
--- a/fichier.txt    (ancien)
+++ b/fichier.txt    (nouveau)
@@ -10,4 +10,5 @@   (contexte : ligne 10, 4/5 lignes)
 ligne inchangée
-ligne supprimée
+ligne ajoutée
```

---

### `sort` — trier des lignes

```bash
sort fichier.txt              # tri alphabétique
sort -r fichier.txt           # ordre inverse
sort -n fichier.txt           # tri numérique
sort -k2 fichier.txt          # trier sur la 2ème colonne
sort -t',' -k3 data.csv       # trier un CSV sur la 3ème colonne
sort -u fichier.txt           # trier + dédoublonner (unique)
```

---

### `uniq` — dédoublonner des lignes consécutives

```bash
uniq fichier.txt              # supprimer les doublons consécutifs
sort fichier.txt | uniq       # dédoublonner partout (tri + uniq)
sort fichier.txt | uniq -c   # compter les occurrences
sort fichier.txt | uniq -d   # afficher seulement les doublons
```

---

### `tr` — translittérer / supprimer des caractères

```bash
tr 'a-z' 'A-Z'                           # minuscules → majuscules (stdin)
echo "bonjour" | tr 'a-z' 'A-Z'         # → BONJOUR
tr -d '\r' < fichier_windows.txt         # supprimer les \r (CRLF → LF)
tr -s ' ' < fichier.txt                  # compacter les espaces multiples
cat fichier.txt | tr ',' '\n'            # remplacer virgules par sauts de ligne
```

---

## 5. Fichiers et répertoires

### `cp` — copier

```bash
cp source.txt dest.txt                  # copier un fichier
cp -r rep1/ rep2/                       # copier un répertoire entièrement
cp -p source.txt dest.txt               # préserver permissions et dates
cp *.html backup/                       # copier tous les .html dans backup/
cp -i source.txt dest.txt               # demander confirmation si dest existe
```

---

### `mv` — déplacer / renommer

```bash
mv ancien.txt nouveau.txt               # renommer
mv fichier.txt répertoire/              # déplacer
mv rep1/ rep2/                          # renommer un répertoire
```

---

### `rm` — supprimer

```bash
rm fichier.txt                          # supprimer un fichier
rm -r répertoire/                       # supprimer récursivement
rm -i fichier.txt                       # demander confirmation
rm -f fichier.txt                       # forcer sans confirmation (⚠️)
rm *.pyc                                # supprimer par glob
```

> ⚠️ Pas de corbeille sur le terminal. `rm` est définitif.

---

### `mkdir` — créer des répertoires

```bash
mkdir nouveau_rep
mkdir -p a/b/c                          # créer tout l'arbre si nécessaire
```

---

### `file` — détecter le type d'un fichier

```bash
file docs/20260305_DiSBIAC_nav.html    # → HTML document, UTF-8 Unicode text
file scripts/03_tag.py                 # → Python script, UTF-8 Unicode text
file image.png                         # → PNG image data, 800 x 600
file data.csv                          # → ASCII text  (ou UTF-8 text)
```

Utile pour vérifier l'encodage ou le type réel d'un fichier (indépendamment de l'extension).

---

## 6. Processus et jobs

### `ps aux` — lister les processus

```bash
ps aux                        # tous les processus de tous les utilisateurs
ps aux | grep python          # filtrer sur python
ps aux | grep "03_tag"        # trouver un script en cours d'exécution
```

**Colonnes importantes** :
```
USER   PID  %CPU  %MEM  ...  COMMAND
user   1234   0.0   0.1  ...  python scripts/03_tag.py
       │
       └── PID = identifiant du processus (utile pour kill)
```

---

### `kill` — envoyer un signal à un processus

```bash
kill 1234                    # signal TERM (arrêt propre) au PID 1234
kill -9 1234                 # signal KILL (arrêt forcé, immédiat)
kill -l                      # lister tous les signaux disponibles
```

**Signaux courants** :

| Signal | Numéro | Effet |
|---|---|---|
| `TERM` | 15 | arrêt propre (défaut) |
| `KILL` | 9 | arrêt forcé (ne peut pas être intercepté) |
| `INT` | 2 | interruption (= Ctrl+C) |
| `HUP` | 1 | rechargement configuration |

---

### `sleep` — attendre N secondes

```bash
sleep 2                      # attendre 2 secondes
sleep 0.5                    # attendre 500 ms
sleep 1h                     # attendre 1 heure
```

**Usage courant** : enchaîner des commandes avec pause, ou dans des boucles.
```bash
for i in 1 2 3; do echo $i; sleep 1; done
```

---

### `nohup` — lancer un processus détaché du terminal

```bash
nohup .venv/bin/python scripts/00_pipeline.py > pipeline.log 2>&1 &
```

- **`nohup`** : le processus continue même si le terminal est fermé (ignore le signal HUP).
- **`&`** : lancer en arrière-plan (retour immédiat au prompt).
- **`> pipeline.log 2>&1`** : rediriger stdout et stderr vers un fichier (voir §9).

La sortie non redirigée va dans `nohup.out` par défaut.

---

### `jobs`, `fg`, `bg` — gérer les processus en arrière-plan

```bash
jobs                         # liste les jobs du terminal courant
fg %1                        # ramener le job 1 au premier plan
bg %1                        # envoyer le job 1 en arrière-plan
Ctrl+Z                       # suspendre le processus au premier plan
Ctrl+C                       # interrompre le processus au premier plan
```

---

## 7. Python et environnements

### `source` — exécuter un script dans le shell courant

```bash
source .venv/bin/activate           # activer l'environnement virtuel
source ~/.zshrc                     # recharger la configuration zsh
```

**Différence avec `./script.sh`** : `./script.sh` lance un sous-shell (les variables
exportées ne remontent pas). `source` exécute dans le shell courant, donc les
modifications d'environnement (PATH, variables) restent actives.

---

### Environnement virtuel Python

```bash
python3 -m venv .venv               # créer l'environnement
source .venv/bin/activate           # activer
deactivate                          # désactiver
.venv/bin/python script.py          # utiliser sans activer (chemin explicite)
.venv/bin/pip install beautifulsoup4 lxml
.venv/bin/pip list                  # packages installés
.venv/bin/pip freeze > requirements.txt
```

---

### `pytest` — lancer les tests

```bash
pytest                              # découverte automatique (fichiers test_*.py)
pytest tests/test_03_tag.py        # un fichier spécifique
pytest -v                           # verbose (affiche le nom de chaque test)
pytest -k "test_cover"             # filtrer par nom de test
pytest -x                           # s'arrêter au premier échec
pytest --tb=short                   # traceback court
pytest -s                           # afficher les print() pendant les tests
```

---

## 8. Réseau

### `curl` — transférer des données HTTP

```bash
curl https://exemple.com                          # GET, affiche le contenu
curl -o output.html https://exemple.com           # sauvegarder dans un fichier
curl -L https://exemple.com                       # suivre les redirections
curl -I https://exemple.com                       # headers HTTP seulement (HEAD)
curl -X POST -d '{"key":"val"}' -H "Content-Type: application/json" URL
curl -u user:pass https://api.exemple.com         # authentification basique
curl --silent https://exemple.com | head -20      # silencieux (pas de barre de progression)
```

---

### `jq` — parser et filtrer du JSON

```bash
cat data.json | jq '.'                            # formater / indenter du JSON
cat data.json | jq '.clé'                         # accéder à une clé
cat data.json | jq '.tableau[0]'                  # premier élément d'un tableau
cat data.json | jq '.tableau[] | .nom'            # itérer + extraire champ
cat data.json | jq 'length'                       # longueur d'un objet/tableau
cat data.json | jq 'keys'                         # liste des clés
cat data.json | jq 'select(.type == "renvois")'   # filtrer
cat data.json | jq '[.[] | select(.resolu == true)] | length'  # compter
```

**Exemples projet** :
```bash
cat les_refs/le_tree.json | jq 'keys'
cat les_refs/le_tree.json | jq '.[] | .label' | head -10
```

---

## 9. Redirections et pipelines

### L'opérateur `|` (pipe) — enchaîner des commandes

La sortie standard (stdout) de la commande gauche devient l'entrée (stdin) de la droite.

```bash
grep "fascicule" fichier.html | wc -l        # compter les occurrences
cat log.txt | sort | uniq -c | sort -rn      # fréquence des lignes
ls -lt docs/ | head -5                       # 5 fichiers les plus récents
grep -o 'id="[^"]*"' nav.html | sort | uniq  # tous les IDs uniques, triés
```

---

### Redirections `>`, `>>`, `<`

```bash
commande > fichier.txt      # stdout → fichier (écrase)
commande >> fichier.txt     # stdout → fichier (ajoute à la fin)
commande < fichier.txt      # fichier → stdin de la commande
```

---

### `2>&1` — rediriger stderr vers stdout

```bash
commande > sortie.txt 2>&1      # stdout + stderr → fichier
commande 2>&1 | grep "Error"    # filtrer les erreurs dans un pipe
```

**Explication** :
- `1` = descripteur de fichier stdout
- `2` = descripteur de fichier stderr
- `2>&1` = "redirige stderr (2) vers le même endroit que stdout (1)"

**Cas courant — Python dans le terminal** :
```bash
.venv/bin/python scripts/03_tag.py docs/input.html docs/output.html 2>&1 | head -50
```
- Sans `2>&1` : les messages d'erreur Python (stderr) n'apparaissent pas dans `head`.
- Avec `2>&1` : stdout et stderr sont mélangés, `head` les voit tous les deux.

**Cas courant — Python dans un script Python** (via `subprocess`) :
```python
import subprocess
result = subprocess.run(
    [".venv/bin/python", "scripts/03_tag.py", "input.html", "output.html"],
    capture_output=True, text=True      # équivalent de 2>&1, stocké dans result.stdout/stderr
)
print(result.stdout)
print(result.stderr)
```

---

### `/dev/null` — poubelle

```bash
commande > /dev/null            # ignorer stdout
commande 2> /dev/null           # ignorer stderr
commande > /dev/null 2>&1       # ignorer tout
```

---

### `tee` — copier vers fichier ET stdout

```bash
commande | tee fichier.txt           # affiche ET enregistre
commande | tee -a fichier.txt        # idem, ajoute à la fin
commande 2>&1 | tee log.txt          # stdout+stderr vers écran ET log
```

---

### Process substitution `<(...)` — traiter la sortie d'une commande comme un fichier

```bash
diff <(sort f1.txt) <(sort f2.txt)           # comparer deux fichiers triés
grep "pattern" <(cat f1.txt f2.txt)          # chercher dans la concaténation
wc -l <(grep "fascicule" nav.html)           # compter sans fichier intermédiaire
```

---

## 10. Divers utiles

### `echo` — afficher du texte

```bash
echo "Bonjour"
echo $PATH                            # afficher une variable
echo $?                               # code de retour de la dernière commande (0 = succès)
echo -n "sans saut de ligne"
echo -e "avec\ttabulation\net newline"
```

---

### `which` / `type` — trouver où se trouve une commande

```bash
which python3                         # → /usr/bin/python3
which .venv/bin/python                # → .venv/bin/python
type python3                          # python3 is /usr/bin/python3
type ll                               # ll is an alias for ...
```

---

### `env` / `export` — variables d'environnement

```bash
env                                   # lister toutes les variables
echo $HOME                            # valeur d'une variable
export MA_VAR="valeur"               # définir une variable pour les sous-processus
export PATH="$PATH:/nouveau/chemin"  # ajouter au PATH
```

---

### `chmod` — modifier les permissions

```bash
chmod +x script.sh                   # rendre exécutable
chmod 644 fichier.txt                # rw-r--r-- (lecture pour tous, écriture propriétaire)
chmod 755 script.sh                  # rwxr-xr-x (exécutable par tous)
chmod -R 755 répertoire/             # récursif
```

---

### `time` — mesurer la durée d'exécution

```bash
time .venv/bin/python scripts/03_tag.py docs/input.html docs/output.html
# → real  0m4.231s   (durée totale)
# → user  0m3.980s   (temps CPU utilisateur)
# → sys   0m0.251s   (temps CPU système)
```

---

### `history` — historique des commandes

```bash
history                              # afficher tout l'historique
history | grep python                # filtrer l'historique
!!                                   # répéter la dernière commande
!grep                                # répéter la dernière commande grep
Ctrl+R                               # recherche interactive dans l'historique
```

---

### `xargs` — construire des commandes depuis stdin

```bash
find . -name "*.pyc" | xargs rm      # supprimer tous les .pyc trouvés
grep -l "renvoi_vers" scripts/*.py | xargs grep -n "renvoi_vers"
echo "f1.html f2.html f3.html" | xargs -n1 wc -l   # traiter un par un
```

---

### `touch` — créer un fichier vide / mettre à jour la date

```bash
touch nouveau_fichier.txt            # créer s'il n'existe pas
touch fichier_existant.txt           # mettre à jour la date de modification
```

---

## Aide rapide

```bash
man commande                         # manuel complet (quitter : q)
commande --help                      # aide courte
commande -h                          # aide courte (variante)
tldr commande                        # exemples concis (si installé : brew install tldr)
```

---

## Récapitulatif des codes de retour

Toute commande Unix retourne un entier (`$?`) :

| Code | Signification |
|---|---|
| `0` | succès |
| `1` | erreur générique |
| `2` | mauvais usage (arguments invalides) |
| `127` | commande introuvable |
| `130` | interrompue par Ctrl+C |

```bash
grep "pattern" fichier.txt
echo $?        # → 0 si trouvé, 1 si non trouvé, 2 si erreur
```
