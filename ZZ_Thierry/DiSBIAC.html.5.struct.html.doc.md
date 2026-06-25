
# Le HTML

Les annotations suite à la recherche (par CSS: on ne peut pas les sélectionner, mais ctrl+F
marche, au moins dans Firefox):

- `[!pas trouvé: ...]`: texte qui a été recherché, mais pas trouvé

- `[!trouvé: ...]`: texte qui a été trouvé, mais pas là où on l'attendait

- `[~précision: ...]`: texte trouvé à un endroit plus précis que celui qui est référencé

<!--
- `[!items: ...]`:

- `[!invalide: ...]`:
-->

Quand on coche dans le menu hamburger "Montrer par [...] les types de complément détectés":

- `[type de complément]` en bleu, où _type de complément_ peut être:
  - analogie
  - avis
  - composé
  - croisement
  - dénominal
  - dérivé
  - énantiosémie
  - extension
  - extension_variante
  - rapprochement
  - sens_probable
  - surnom
  - synonyme
  - variante
  - voir

- `[[complément?]]` en rouge: je ne sais pas quel type de complément assigner, s'il le faut
  - emploi métaphorique
  - emprunt au persan

# Les fichiers de log

## `4-struct.rb.err`

Cas où deux paragraphes sont remis en un seul :

```
merging into one paragraph:
- prev: حوش √ḥwš – حاش ḥāša entamer un morceau par tous les côtés pour le manger plus vite
- next: – III. s'écarter, se mettre à l'écart – V. être privée de son mari ; s'éloigner, se mettre à l'écart – حوشيّ ḥūšiyy misanthrope, qui fuit le commerce des hommes ; difficile ; inintelligible (se dit d'un langage, d'une langue étrangère) ; obscur, sombre – حوشية ḥūšiyaẗ isolement, éloignement du commerce des hommes de celui qui les fuit, misanthropie – حواشة ḥuwāšaẗ horreur, ce dont on a horreur, ce qu'on évite, ou dont on rougit, ou qui est une cause d'éloignement, un cas de rupture
merging into one paragraph:
- prev: خبند √ḫbnd – إخبندى iḫbandā avoir les muscles bien formés, et les formes du corps arrondies –
- next: خبندى ḫabandā qui a le muscles bien formés et les formes arrondies (homme, femme, telle ou telle partie du corps)
merging into one paragraph:
- prev: طمل √ṭml – IV. effacer (l'écriture) – VIII. épuiser, absorber tout au point de ne rien laisser – طميل ṭamīl celui dont les affaires ou les actions sont enveloppées de mystère –
- next: طملة ṭimlaẗ femme très faible
merging into one paragraph:
- prev: أياء ’ayā’, إياء ’iyā’ lumière et éclat du soleil : rapprocher de يوح yuḥ, يوحى yuḥā soleil
- next: sous séq. {ḥ,w/y}, sens 1.
```

Cas où on indente les autres items en se fondant sur l'indentation des titres :

```
item tree by indentation (no empty):
- ident=1: Noms-bases (content: 5 paras)
- ident=1: Termes scientifiques ou techniques (content: 22 paras)
- ident=2: Diverses sortes de dattes (content: 4 paras)
- ident=2: Le cas de عجوز ‛aǧūz (content: 1 para)
- ident=1: Renvois (content: 4 paras)
result:
- Noms-bases (5 paras)
- Termes scientifiques ou techniques (22 paras)
  - Diverses sortes de dattes (4 paras)
  - Le cas de عجوز ‛aǧūz (1 para)
- Renvois (4 paras)
```

Facile :

```
duplicate sens number "8" in séq. ‛k, changed to "9"
duplicate sens number "9" in séq. ‛k, changed to "10"
duplicate sens number "10" in séq. ‛k, changed to "11"
duplicate sens number "11" in séq. ‛k, changed to "12"
duplicate sens number "12" in séq. ‛k, changed to "13"
duplicate sens number "13" in séq. ‛k, changed to "14"
duplicate sens number "14" in séq. ‛k, changed to "15"
duplicate sens number "15" in séq. ‛k, changed to "16"
```

Une racine quinquilitère : si ce n'est pas une erreur, dis-le-moi, je la mettrai dans les cas acceptés.

```
racine: "√ḥndqq"
```

Cas où on a une lettre initiale en gras (devant la barre `|`) :

```
initial letter in bold: سرّ surr c|ordon ombilical, cette partie qu'on coupe à l'enfant nouveau-né – سرر sarar cordon ombilical – سرر sirar cordon ombilical que l'on coupe à l'enfant nouveau-né – سرّة surraẗ nombril, cette partie qui reste après que le cordon ombilical a été coupé (ce dernier s'appelle surr) – أسرّ ’asarr qui a mal au nombril > سرّ sarra se plaindre d'une douleur au nombril – II. arriver jusqu'au nombril de qqn, toucher au nombril
initial letter in bold: Extension : غَمْجَرَ ġamǧara e|nduire d'une substance glutineuse (un arc cassé) – غمْجَار ġimǧār toute substance glutineuse avec laquelle on enduit un arc cassé – غمْجَارة ġimǧāraẗ arc gercé ou cassé enduit d'une matière glutineuse
initial letter in bold: مهن mahana servir qqn comme domestique – VIII. se faire servir par qqn, prendre qqn pour domestique, valet ; se faire domestique, entrer au service de qqn comme valet – ماهن māhin domestique, valet – ماهنة māhinaẗ servante – مهنة mahnaẗ, mihnaẗ s|ervice de domestique, de valet – مهنة mahnaẗ, mihnaẗ, mahanaẗ, mahinaẗ habileté et promptitude à servir, qualité d'un domestique qui entend le service
```

Quand il trouve une translittération d'une seule lettre.
L'arabe est marqué par `{{...}}` et les translittérations par `[[...]]`:

```
empty/1-char trans range(s):
before: {{صَؤُلَ}} [[ṣa’ula]] être farouche, furieux (se dit d'un chameau ; comp. {{صال}} [[u]]) – {{صَؤُل}} [[ṣa’ul]], {{صَئِل}} [[ṣa’il]] farouche, qui se jette sur les hommes (chameau)
after:  {{صَؤُلَ}} [[ṣa’ula]] être farouche, furieux (se dit d'un chameau ; comp. {{صال}} [[u]]) – {{صَؤُل}} [[ṣa’ul]], {{صَئِل}} [[ṣa’il]] farouche, qui se jette sur les hommes (chameau)
```

Quand il trouve del l'arabe en bold italiques, avec le format

`bold italic > bold: "arabe bold italic" in texte complet du paragraphe`

Il vire les italiques.

```
bold italic > bold: "فضغ " in فضغ √fḍġ – مفضغ mifḍaġ qui parle avec affectation et commet néanmoins des fautes (cf. séq. fḍ, « Renvois »)
bold italic > bold: "مفضغ " in فضغ √fḍġ – مفضغ mifḍaġ qui parle avec affectation et commet néanmoins des fautes (cf. séq. fḍ, « Renvois »)
```

Cas où on a des translittérations, mais pas de bold.
- la 1e ligne est le texte ;
- la 2e ligne est ce même texte, mais avec les caractères arabes remplacés par `·`,
  pour comprendre l'alignement avec les lignes suivantes ;
- la ligne avec des `a` et des `t` montre où il a repéré de l'arabe, et où il a trouvé des translittérations ;
- la ligne avec des `s` et des `p` montre où il a repéré des espaces et de la ponctuation ;
- la ligne avec des `i` montre où sont les italiques ;
- la ligne avec des `c` montre où sont les "small caps".

```
translittération(s) sans bold:
Sur cette racine, voir J-C. Rolland, « L’idiot du village : une étude de la racine بلد √bld », dans Lettre de la SELEFA nº 5, 2016, en ligne : http ://selefa.asso.fr/files_pdf/AcLETTRE_05_D1_L'IDIOT.pdf|Repris et complété dans Dix études de lexicologie arabe, Lulu.com, 2016, réédité en 2017.
Sur cette racine, voir J-C. Rolland, « L’idiot du village : une étude de la racine ··· √bld », dans Lettre de la SELEFA nº 5, 2016, en ligne : http ://selefa.asso.fr/files_pdf/AcLETTRE_05_D1_L'IDIOT.pdf|Repris et complété dans Dix études de lexicologie arabe, Lulu.com, 2016, réédité en 2017.
-----------------------------------------------------------------------------------aaa-tttt---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
---s-----s------ps----s-p-ps-------psps-------s--s-------sps---s-----s--s--s------s---s----spps----s------s--s--s------s--s-ps----ps--s-----sps----sppp------p----p--p-----p---p--------p--p--p-p-----p----------s--s--------s----s---s------s--s-----------s-----ps----p---ps----ps-------s--s----p
----------------------------------------------------------------------------------------iii--ii-----iiiiiiiiiiiiiiiiiiii-----------------------------------------------------------------------------------------------------------iiiiiiiiiiiiiiiiiiiiiiiiiiiiiii----------------------------------
----------------------------ccccccc-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

translittération(s) sans bold:
Ce مُمَدَّه mumaddah auquel Kazimirski renvoie est introuvable. Peut-être s’agit-il d’une coquille pour مُمَدَّد mumaddad tendu avec les cordes (tente dressée) ?
Ce ········ mumaddah auquel Kazimirski renvoie est introuvable. Peut-être s’agit-il d’une coquille pour ········ mumaddad tendu avec les cordes (tente dressée) ?
---aaaaaaaa-tttttttt------------------------------------------------------------------------------------aaaaaaaa-tttttttt----------------------------------------
--s--------s--------s------s----------s-------s---s-----------ps----p----s------p--s-----s--------s----s--------s--------s-----s----s---s------sp-----s-------psp
------------iiiiiiii---------------------------------------------------------------------------------------------iiiiiiii----------------------------------------
```

## `5-explore.rb.err`

Les translittérations avec des caractères non standards, remplacés :

```
caractère de translittération non standard "j": rabājiyyaẗ -> rabāǧiyyaẗ (pour رباجيّة)
caractère de translittération non standard "x": mlūxiyā -> mlūḫiyā (pour ملوخيا)
```

Les translittérations avec des caractères non standards, laissés tels quels :

```
caractère de translittération non standard: A
- Allah (pour الله)
caractère de translittération non standard: e
- el-watadī (pour الوتدي)
- el-mu’tafikāt (pour المؤتفكات)
- el-mutabāriyāni (pour المتباريانِ)
- el-mubarbir (pour المبربر)
- el-mubtaġī (pour المبتغًي)
- el-mubtaġī (pour المبتغًي)
- el-ṯālūṯ (pour الثالوث)
- el-ǧāri’ (pour ألجارئ)
- el-muǧtari’ (pour مجترئ)
- el-ǧawzā’ (pour الجوزاء)
- el-ḥawādī (pour حوادي)
- el-muḥarrab (pour محرّب)
- el-mutaḥarrib (pour متحرّب)
- el-dabarān (pour الدبران)
- (el-)sa‛ānīn (pour سعانين)
- el-ṣuradāni (pour الصردانِ)
- eṣ-ṣaq‛a’ā’ (pour الصقعآء)
- el-‛aǧūz (pour العجوز)
- el-maṭāyib (pour مطايب)
- el-‛ummahā (pour العمّهى)
- el-‛ummayhā (pour العمّيهى)
- (el)‛amāniyaẗ (pour عمانية)
- el-’aġṯā (pour أغثى)
- el-muminnāni (pour الممنّانِ)
- (el-)mawāliyā (pour مواليا)
- (el)-hawāhī (pour هواهي)
```
