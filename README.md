# Puissance réelle d'un radiateur à lamelles : étude CFD

Simulation OpenFOAM d'un radiateur à eau de 30 éléments, pour répondre à quatre questions :

1. La CFD retrouve-t-elle la puissance annoncée par le constructeur ?
2. Que devient cette puissance à basse température d'eau (40/35 °C) ?
3. Quel est l'effet du mur extérieur, et d'un réflecteur posé derrière le radiateur ?
4. Que gagne-t-on avec des ventilateurs en façade ?

Le dépôt contient les 18 cas OpenFOAM prêts à lancer, les historiques de calcul et les scripts d'analyse.

![Champs de température et de vitesse](results/figures/champs_murR4_40-35.png)

*Coupe entre deux ailettes, eau à 40/35 °C, mur isolé. Les pointillés marquent le radiateur. L'air de la pièce entre par l'avant sur toute la hauteur, s'échauffe entre les ailettes et monte le long du mur.*

## Résultats en bref

- **Validation** : avec un rayonnement estimé vers 20 °C, la CFD est à −2 % de la valeur constructeur à ΔT50, et à ±4 % entre ΔT30 et ΔT60. À ΔT10, elle la dépasse de 20 %.
- **À 40/35 °C** : le radiateur émet **485 à 509 W** selon le mur, pour 488 W selon la loi constructeur.
- **Mur en pierre ou mur isolé** : la pièce reçoit la même puissance (environ 482 W), mais derrière la pierre 27 W de plus sont perdus vers l'extérieur.
- **Réflecteur** : à température d'eau fixée, le radiateur émet 33 W de moins et la pièce reçoit 19 W de moins. En contrepartie, la part de chaleur perdue par le mur est divisée par deux : il faut environ **2,7 % de chaleur en moins pour un même apport à la pièce**.
- **Ventilateurs** : gain d'environ **+30 %** à 40/35 °C (résultat exploratoire).

## Résultats détaillés

### Puissance selon l'écart de température

![Puissance en fonction de ΔT](results/figures/puissance_vs_dT.png)

Deux séries ont été calculées, air à 20 °C :

- **A, rayonnement estimé** : convection par CFD, murs adiabatiques. Le rayonnement est calculé à part, sur l'enveloppe du radiateur (1,79 m², ε = 0,9) vers un environnement à 20 °C. C'est la série la plus proche d'un essai normalisé EN 442.
- **B, rayonnement couplé** : rayonnement résolu dans la CFD, devant un mur isolé R = 4 avec 5 °C dehors.

| ΔT log | Eau | Constructeur | A : convection + rayonnement | **A : total** | Écart | B : convection + rayonnement | **B : total** | Écart |
|---:|:---:|---:|---:|---:|---:|---:|---:|---:|
| 10,0 K | 31/29 °C | 235 W | 185 + 97 W | **282 W** | +19,7 % | 184 + 60 W | **244 W** | +3,9 % |
| 19,9 K | 42/38 °C | 585 W | 440 + 204 W | **644 W** | +10,1 % | 432 + 128 W | **560 W** | −4,2 % |
| 29,9 K | 53/47 °C | 996 W | 717 + 321 W | **1 038 W** | +4,2 % | 706 + 204 W | **910 W** | −8,6 % |
| 39,9 K | 64/56 °C | 1 453 W | 1 015 + 450 W | **1 465 W** | +0,8 % | 997 + 289 W | **1 285 W** | −11,5 % |
| 49,8 K | 75/65 °C | 1 947 W | 1 326 + 591 W | **1 917 W** | −1,6 % | 1 301 + 381 W | **1 681 W** | −13,7 % |
| 59,8 K | 86/74 °C | 2 474 W | 1 643 + 745 W | **2 388 W** | −3,5 % | 1 622 + 482 W | **2 104 W** | −14,9 % |

- La pente CFD est plus faible que celle du constructeur : P ∝ ΔT^1,2 dans les deux séries, contre ΔT^1,313.
- La série B est environ 12 % sous la série A. La convection change peu (1 à 2 %) : l'écart vient du rayonnement, inférieur de 35 à 38 %.
- Le mur isolé chauffe nettement derrière le radiateur, ce qui réduit le rayonnement. Sa température moyenne, sur 0,9 × 2 m :

  | ΔT | 10 K | 20 K | 30 K | 40 K | 50 K | 60 K |
  |---|---:|---:|---:|---:|---:|---:|
  | Mur | 24 °C | 28 °C | 32 °C | 36 °C | 41 °C | 45 °C |

- Cet écart ne mesure pas l'effet du seul mur isolé. La méthode diffère aussi : la série B compte un mur réchauffé par le radiateur, mais omet les deux flancs d'extrémité (environ 10 % de l'enveloppe).
- L'écart de la série B au constructeur n'est donc pas une erreur du catalogue : un essai EN 442 se fait dans une cabine aux parois froides, pas devant un mur isolé.

### Effet du mur et du réflecteur, eau à 40/35 °C

![Comparaison des murs](results/figures/comparaison_murs.png)

| | Mur isolé R = 4 | Mur en pierre 50 cm | Mur en pierre + réflecteur |
|---|---:|---:|---:|
| Convection | 373 W | 373 W | 379 W |
| Rayonnement | 111 W | 136 W | 97 W |
| **Puissance émise** | **485 W** | **509 W** | **476 W** |
| Perte du mur (0,9 × 2 m) | 9,5 W | 82,6 W | 66,1 W |
| dont due au radiateur | 3,0 W | 27,2 W | 12,9 W |
| **Puissance utile à la pièce** | **482 W** | **482 W** | **463 W** |
| Part utile | 99,4 % | 94,7 % | 97,3 % |

La puissance utile est la puissance émise moins la perte *supplémentaire* du mur, c'est-à-dire la différence avec le même mur sans radiateur. Air à 20 °C, extérieur à 5 °C.

Le réflecteur simulé a une émissivité de 0,05, sur 2 mm de mousse. Il limite la chaleur absorbée par le mur, mais le radiateur rayonne moins : la pièce en reçoit moins **à température d'eau égale**. Pour compenser, il faut chauffer un peu plus l'eau. Le bilan reste favorable au réflecteur : 508,9 / 481,7 = 1,056 W émis par watt utile sans réflecteur, contre 475,7 / 462,9 = 1,028 avec, soit −2,7 %. Ce chiffre est indicatif : il est proche de l'incertitude du calcul et ne couvre que ce mur en pierre, non isolé.

### D'où part la chaleur

Répartition à 40/35 °C devant le mur isolé (champ de la dernière itération, d'où 2 à 3 W d'écart avec les moyennes ci-dessus) :

| Face | Surface | Convection | Part de la convection | Flux convectif | Rayonnement |
|---|---:|---:|---:|---:|---:|
| Flancs (entre ailettes) | 5,42 m² | 310 W | 84 % | 57 W/m² | 75 W |
| Chant avant | 0,24 m² | 41 W | 11 % | 173 W/m² | 22 W |
| Chant arrière (côté mur) | 0,24 m² | 13 W | 4 % | 55 W/m² | 9 W |
| Dessous et dessus | 0,07 m² | 6 W | 2 % | 83 W/m² | 5 W |

![Flux convectif le long de l'ailette](results/figures/flux_ailette.png)

- Les flancs font l'essentiel du travail par leur surface, mais le chant avant, au contact de l'air frais, échange trois fois plus par m².
- Le flux double au pied de l'ailette, là où l'air froid arrive par le dessous. Plus haut il reste presque constant, car l'air aspiré par l'avant renouvelle le canal sur toute la hauteur.

![Température de l'air à mi-hauteur, vue de dessus](results/figures/vue_dessus.png)

*Température de l'air à mi-hauteur, vue de dessus (cinq ailettes, mur en bas). L'air entre frais par l'avant (en haut) et se réchauffe en avançant vers le mur.*

En haut du radiateur, 44 m³/h d'air à 33 °C montent entre les ailettes, et 64 m³/h à 30 °C entre le mur et les ailettes.

### Ventilateurs en façade, eau à 40/35 °C (exploratoire)

![Vitesse de l'air avec et sans ventilateur](results/figures/ventilateur_vitesse.png)

| | Sans ventilateur | Avec 3 ventilateurs | Gain |
|---|---:|---:|---:|
| Convection | 379 W | 561 W | +48 % |
| Rayonnement (estimé) | 173 W | 165 W | −8 W |
| **Total** | **552 W** | **726 W** | **+31 %** |

Trois ventilateurs (1,4 m/s, environ 59 m³/h chacun) aspirent l'air entre les ailettes et le soufflent vers la pièce. À prendre comme un ordre de grandeur, **+25 à +35 %** : géométrie provisoire (pas de 29 mm, ailettes de 12 mm), maillage grossier, calculs arrêtés vers 900 itérations sur 1 500 prévues, la convection avec ventilateurs baissant encore légèrement.

### Garde au sol

Passer de 12 à 15 cm ne change pas la convection de façon mesurable : 440 W dans les deux cas, à ΔT20.

## Modèle

| | |
|---|---|
| Radiateur | 30 éléments au pas de 30 mm, hauteur 800 mm, profondeur 113 mm, ailettes de 10 mm |
| Pose | à 40 mm du mur, garde au sol de 150 mm (120 mm pour la série A) |
| Donnée constructeur | 65,2 W par élément à ΔT50, exposant 1,313 |
| Domaine | une demi-tranche d'élément entre deux plans de symétrie ; 0,8 m devant le mur, 2 m de haut |
| Maillage | `blockMesh`, 736 098 mailles hexaédriques |
| Solveur | `buoyantSimpleFoam`, stationnaire, laminaire, air gaz parfait |
| Paroi du radiateur | température imposée, linéaire entre l'aller (haut) et le retour (bas) |
| Frontières ouvertes | avant et haut, `totalPressure` sur `p_rgh`, air entrant à 20 °C |
| Rayonnement couplé | `fvDOM`, 48 directions, ε = 0,9 |
| Mur extérieur | résistance 1D, 5 °C dehors : 4,04 m²K/W (isolé) ou 0,358 m²K/W (pierre) |
| Ventilateurs | demi-motif de 5 éléments, k-ω SST, 457 380 mailles, vitesse imposée dans l'anneau |

Les puissances sont ramenées à 30 éléments (demi-tranche × 60) et moyennées sur les 300 dernières itérations, 500 pour la série A.

### Convergence

![Convergence des calculs](results/figures/convergence.png)

### Limites

- Radiateur supposé infiniment long : ni effets de bord, ni flancs d'extrémité, ni collecteurs.
- Écoulement laminaire, sans transition turbulente à fort ΔT.
- Température d'eau imposée : le modèle ne dit pas comment le retour d'eau réagit.
- Pas d'étude de convergence en maillage. Les puissances varient encore de 1 à 2 % en fin de calcul, et de 3 à 5 % pour les petits flux des murs.
- Validation par comparaison au catalogue constructeur uniquement, sans mesure de puissance.

## Lancer les simulations

**Prérequis** : Linux, Python 3, et soit Docker, soit OpenFOAM (branche openfoam.com) déjà chargé dans le terminal. L'étude a été faite avec OpenFOAM v2606. ParaView (`pvpython`) n'est utile que pour les coupes.

```bash
pip install -r requirements.txt

# Essai rapide (environ 1 min) : vérifie l'installation, résultat non convergé
NP=8 ENDTIME=40 ./scripts/run_case.sh convection_DT20
rm -r runs/convection_DT20

# Calcul complet d'un ou plusieurs cas, sur 16 processus
NP=16 ./scripts/run_case.sh murR4_40-35 pierre_40-35

# Bilans de vos calculs, écrits dans runs/analyse/
python3 scripts/analyze.py --runs
```

Comptez 10 à 20 min par cas sur 16 à 20 cœurs récents, et jusqu'à 1 Go de disque. Les calculs se font dans `runs/` ; les fichiers de `cases/` ne sont jamais modifiés.

### Les cas

| Cas | Contenu |
|---|---|
| `convection_DT10` … `DT60` | Série A : convection seule |
| `murR4_DT10` … `DT60` | Série B : rayonnement couplé, mur isolé |
| `murR4_40-35`, `pierre_40-35`, `pierre_reflecteur_40-35` | Comparaison des murs à 40/35 °C |
| `garde_sol_15cm_DT20` | Garde au sol de 15 cm, à comparer à `convection_DT20` |
| `ventilateur_sans`, `ventilateur_avec` | Ventilateurs en façade |

### Créer une variante

`make_case.py` se règle par variables d'environnement (unités SI, températures en kelvins) :

```bash
# Mur en pierre, réflecteur sur 5 mm de mousse
RAD=1 Rwall=0.358 zb=0.15 REFL=1 Rfoam=0.125 ENDTIME=1200 \
  python3 scripts/make_case.py cases/ma_variante
NP=16 ./scripts/run_case.sh ma_variante
```

| Variable | Rôle | Défaut |
|---|---|---|
| `Tin`, `Tout`, `Tamb` | eau aller, eau retour, air | 313,15 / 308,15 / 293,15 |
| `pitch`, `t`, `depth`, `gapWall`, `zb` | pas, épaisseur, profondeur, distance au mur, garde au sol | 0,030 / 0,010 / 0,113 / 0,040 / 0,12 |
| `RAD=1` | rayonnement couplé | désactivé |
| `Rwall`, `Text` | résistance du mur, température extérieure | adiabatique / 278,15 |
| `REFL=1`, `Rfoam`, `EPS_REFL` | réflecteur, résistance de la mousse, émissivité | désactivé / 0,05 / 0,05 |
| `ENDTIME` | nombre d'itérations (multiple de 100) | 4000 |

`python3 scripts/generate_cases.py` recrée les 18 cas d'origine. Les bilans de `analyze.py` ne portent que sur eux : ajoutez-y le nom de votre variante.

### Refaire les tableaux et figures publiés

```bash
python3 scripts/analyze.py        # results/*.csv, sans relancer de calcul
python3 scripts/plot_results.py   # graphiques
```

Les coupes demandent un calcul terminé :

```bash
pvpython scripts/export_slices.py runs/murR4_40-35 runs/coupes
python3 scripts/plot_fields.py radiateur runs/coupes runs/champs.png

# Flux par face, débit d'air et vue de dessus (cas à rayonnement couplé)
pvpython scripts/export_radiator.py runs/murR4_40-35 runs/coupes
python3 scripts/plot_radiator.py murR4_40-35 runs/coupes runs/figures
```

### Pièges rencontrés

- `prghTotalPressure` sur les frontières ouvertes crée un faux tirage (environ 2,6 m/s, puissance × 3). Utiliser `totalPressure` sur `p_rgh`.
- `specularRadiation` exige des plans `symmetryPlane`, avec `patchType symmetryPlane`.
- Avec `IDefault = 0`, murs et sol se refroidissent sans limite au démarrage et le calcul diverge. L'initialiser à σT⁴/π.
- Une première maille trop épaisse au sol (15 mm) rend instable le couplage entre rayonnement et température.
- `reconstructPar` échoue sur les champs `ILambda_*` : ne reconstruire que les champs utiles.

## Pistes

- Réflecteur : mousse plus épaisse (5 mm), émissivité de 0,10, pose sur toute la hauteur du mur.
- Ventilateurs : reprendre les calculs avec la géométrie définitive, un maillage plus fin et plusieurs vitesses.
- Coupler le modèle à la température d'eau, pour un débit donné.
- Vérifier la convergence en maillage.

## Contenu du dépôt

```
cases/       18 cas OpenFOAM prêts à lancer
scripts/     génération, calcul, analyse, figures
results/     tableaux CSV, figures, historiques des flux (monitoring/)
```

## Licence

[MIT](LICENSE)
