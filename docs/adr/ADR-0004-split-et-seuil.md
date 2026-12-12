# ADR-0004 — Split interne déterministe et seuil calibré sur validation normale

- **Statut :** Accepté — révisé le 2026-12-12 (voir §Révision)
- **Date :** 2026-12-10
- **Portée :** M1
- **Lié à :** ADR-0002, ADR-0005

## Contexte

Le dataset ne fournit que des images normales en entraînement (209). Pour choisir un
seuil opérationnel et comparer un petit nombre d'hyperparamètres sans toucher au
test, il faut une partition de développement. Un split aléatoire non contrôlé rend
les runs incomparables ; un split calibré sur le test rend les résultats optimistes.

## Décision

1. Split **80/20** des 209 images de `train/good` : 167 ajustement, 42 validation.
2. Tirage **sans remise**, noms triés avant tirage, `seed = 20260110`.
3. Listes persistées avec seed et hash ; un test vérifie que deux constructions
   successives sont identiques.
4. La validation sert à : calibrer le seuil, choisir parmi 2–3 configurations
   pré-déclarées, inspecter la distribution des scores normaux.
5. **Seuil image** : 95ᵉ percentile des scores de validation normale.
6. **Seuil pixel** : quantile équivalent des cartes de validation normales, appliqué
   après remise à l'échelle native.
7. Le seuil et son mode de calcul sont écrits dans la config gelée.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Pas de validation, seuil arbitraire | simple | seuil non justifié, F1 non défendable | rejeté |
| Seuil sur le test | optimal apparent | fuite directe | rejeté |
| Cross-validation sur `train/good` | exploite toutes les images | coût ×5, variance des banques de patches | rejeté (budget) |
| Split 80/20 fixe | reproductible, peu coûteux, honnête | 42 images seulement pour calibrer | **retenu** |

## Conséquences

**Positives**

- Le seuil a une justification vérifiable et reproductible.
- Les comparaisons entre méthodes portent sur le même split.
- Le taux de fausses alertes attendu sur le normal est explicite (~5 %).

**Négatives et coûts**

- 42 images donnent une estimation grossière du 95ᵉ percentile : l'incertitude du
  seuil est réelle et doit être mentionnée.
- 167 images au lieu de 209 pour l'ajustement : légère perte de couverture du normal.
- Un seuil à 5 % ne garantit pas 5 % en production : la distribution peut dériver.

## Révision — 2026-12-12

La décision reste le split 167/42 avec `seed = 20260110`, mais le seuil est
maintenant spécifié comme un **protocole**, pas comme un percentile évoqué. Deux
seuils distincts sont définis, car les distributions ne sont pas comparables.

### 1. Compromis assumé sur la taille de validation

Le seuil est estimé sur **42 images normales** seulement. C'est peu : le 95ᵉ
percentile d'un échantillon de 42 valeurs est lui-même incertain. Conséquence
opérationnelle :

- on rapporte un **intervalle de confiance du seuil** par bootstrap des 42 scores
  (1000 rééchantillonnages, percentiles 2,5–97,5) ;
- on ne présente pas le seuil comme un taux de faux positifs garanti de 5 % ;
- on ne compare pas deux méthodes sur un écart de F1 inférieur à l'incertitude du
  seuil.

### 2. Convention de quantile (les deux seuils)

- Quantile empirique par **interpolation linéaire** entre les statistiques d'ordre
  (convention Hyndman–Fan de type 7, celle de `numpy.quantile(..., method="linear")`
  et de `numpy.percentile` par défaut).
- Les scores sont triés par ordre croissant ; les égalités sont conservées.
- **Règle de décision :** un score est positif si `score >= tau`. Tous les scores
  exactement égaux à `tau` sont donc positifs. Le nombre d'éléments de validation
  au-dessus du seuil est enregistré : avec 42 valeurs et $p=0{,}95$, on obtient
  typiquement **3 images** au-dessus du seuil (et non 2,1), ce qui est une
  conséquence mécanique de l'échantillon discret, à mentionner.
- Direction du score : **plus grand = plus anormal**, pour toutes les méthodes.

### 3. Seuil image

- $\tau_{img} = Q_{0{,}95}\big(\{s_1,\dots,s_{42}\}\big)$ où $s_i$ est le score
  image de la $i$-ème image de validation normale.
- Le score image est l'agrégation déclarée des scores locaux (maximum par défaut,
  voir `EXPERIMENT_PLAN.md` §4) ; il est calculé sans masque ni étiquette.
- Sensibilité : $\tau_{img}$ recalculé sur 1000 bootstrap ; on rapporte aussi le
  taux de fausses alertes observé sur les 42 images (attendu : 3/42 ≈ 7,1 %).

### 4. Seuil pixel — distribution différente, convention différente

Le 95ᵉ percentile **de tous les pixels** des 42 cartes normales n'est pas le
pendant du seuil image : empiler ~34 millions de pixels et prendre $Q_{0{,}95}$
déclarerait environ 5 % de la surface normale comme anormale, soit des dizaines de
milliers de pixels par image. Ce n'est pas un point de fonctionnement acceptable.

Convention retenue, qui contrôle une **surface de fausse alerte par image** :

1. pour chaque carte de validation normale $i$ (remise à la résolution native), on
   calcule $q_i = Q_{0{,}995}$ de ses pixels ;
2. $\tau_{pix} = \operatorname{médiane}_{i=1..42}(q_i)$ ;
3. un pixel est positif si `score_pixel >= tau_pix` ;
4. on rapporte la surface de faux positifs médiane et l'intervalle interquartile
   sur les 42 images (en pixels et en pourcentage de l'image).

Ce choix vise environ 0,5 % de pixels au-dessus du seuil par image normale, mais la
valeur réellement observée est mesurée, pas supposée. Sensibilité : Dice/IoU sont
aussi calculés avec $Q_{0{,}99}$ et $Q_{0{,}999}$ (même agrégation), présentés comme
une courbe. Le seuil principal reste $\tau_{pix}$ ; on ne choisit pas après coup la
convention qui maximise Dice sur le test.

### 5. Gel

Les deux seuils, leur convention, le hash de la configuration et la date de gel sont
écrits dans la config gelée **avant** l'ouverture L2 (ADR-0002). Aucun recalcul sur
le test.

## Critères de révision

- Si l'écart-type des scores normaux de validation est très instable entre deux
  splits, documenter la sensibilité plutôt que changer de split.
- Un percentile image différent (99ᵉ) ne se justifie que par un coût de faux positif
  argumenté dans le contexte industriel visé.
- Un changement de la convention pixel (par exemple une surface de fausse alerte
  cible différente) est une nouvelle révision datée du présent ADR, pas un réglage
  silencieux.

## Références

- `docs/EVALUATION.md` §3.1, `docs/DATA_PROTOCOL.md` §4.3
- `specs/EXPERIMENT_PLAN.md` §5
