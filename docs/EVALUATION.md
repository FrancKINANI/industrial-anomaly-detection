# Protocole d'évaluation

**Version :** 3.3 · **Statut :** spécifié ; conventions appliquées à M1 et M2 (métriques calculées et publiées dans `docs/M1_RESULTS.md` et `docs/M2_RESULTS.md`) et à R1 (R1 v1.0 archivé dans `docs/ROBUSTNESS_RESULTS.md`, R1.1 de référence dans `docs/ROBUSTNESS_RESULTS_R1_1.md`), M3–M5 non mesurés
**Décisions liées :** [ADR-0004](adr/ADR-0004-split-et-seuil.md),
[ADR-0005](adr/ADR-0005-evaluation-image-et-pixel.md)

---

## 1. Principes

1. **Mesurer, jamais inventer.** Aucun chiffre sans `run_id`, `metrics.json` et
   `per_item.csv`.
2. **Séparer détection et localisation.** Un score image et une carte pixel sont deux
   tâches ; on ne les agrège pas en un chiffre unique.
3. **Seuil calibré hors test.** Les seuils image et pixel sont distincts, calibrés sur
   la validation normale, puis gelés (ADR-0004).
4. **Petit échantillon assumé.** 63 anomalies : un écart de quelques points n'est pas
   une conclusion sans intervalle de confiance.
5. **Chaque module a son unité.** Image, pixel, région, caractère, frame, point 3D :
   ces unités ne se comparent pas.
6. **Réel vs synthétique.** Chaque tableau déclare `real_dataset` ou
   `synthetic_dataset` et la conclusion autorisée.

## 2. Conventions communes

| Convention | Règle |
|---|---|
| Direction du score | plus grand = plus anormal, pour toutes les méthodes |
| Quantile | interpolation linéaire entre statistiques d'ordre (type 7 de Hyndman–Fan, `numpy.quantile(..., method="linear")`) |
| Égalités au seuil | positif si `score >= seuil` |
| Seuil image M1 | $Q_{0{,}95}$ des 42 scores de validation normale |
| Seuil pixel M1 | médiane des $Q_{0{,}995}$ par image des 42 cartes normales natives |
| Redimensionnement des masques | plus proche voisin uniquement |
| Cartes de score | ramenées à la résolution native avant comparaison |
| IC | bootstrap 1000 rééchantillonnages, percentiles 2,5–97,5 |

Le détail et la justification des deux seuils sont dans l'ADR-0004. Le seuil pixel
n'est **pas** le 95ᵉ percentile de tous les pixels empilés : cette distribution
différente déclarerait ~5 % de la surface normale comme anormale.

## 3. M1 — détection d'anomalies (`real_dataset`)

### 3.1 Niveau image

| Métrique | Unité | Définition | Agrégation | Seuil | Outil | Limite d'interprétation |
|---|---|---|---|---|---|---|
| AUROC | image | $P(s(x^+)>s(x^-))$ | toutes les 83 images de test (20 normales, 63 défauts), une fois | aucun | `sklearn.metrics.roc_auc_score` | insensible au point de fonctionnement ; IC large avec 63 défauts |
| AP | image | $\sum_n (R_n-R_{n-1})P_n$ | idem | aucun | `average_precision_score` | dépend du déséquilibre ; à lire avec la prévalence |
| Matrice de confusion | image | TP/FP/TN/FN | à $\tau_{img}$ | $\tau_{img}$ | code du run | un seul point de fonctionnement, pas un optimum |
| Précision, rappel, F1 | image | $P=TP/(TP+FP)$, $R=TP/(TP+FN)$, $F_1=2PR/(P+R)$ | à $\tau_{img}$ | $\tau_{img}$ | code du run | F1 masque le coût asymétrique des erreurs |
| Rappel par type | image | défauts détectés / défauts du groupe | `broken_large` (20), `broken_small` (22), `contamination` (21) | $\tau_{img}$ | code du run | effectifs petits : IC de Wilson obligatoire |
| Taux de fausses alertes | image | FP / 20 normales de test | test normal | $\tau_{img}$ | code du run | 20 images : IC très large |

Le seuil $\tau_{img}$ est calculé sur la validation normale **avant** L2, avec sa
valeur, sa convention et son IC bootstrap dans la config gelée. On rapporte aussi le
nombre de validation au-dessus du seuil (attendu : 3/42, pas 2,1/42).

### 3.2 Niveau pixel

| Métrique | Unité | Définition | Agrégation | Seuil | Outil | Limite |
|---|---|---|---|---|---|---|
| AUROC pixel | pixel | $P(s(p^+)>s(p^-))$ | tous les pixels des 83 images ; les images normales ont un masque vide et fournissent des négatifs | aucun | `roc_auc_score` aplati | dominé par le fond ; ne prouve pas des contours corrects |
| AP pixel | pixel | aire sous la courbe précision–rappel pixel | idem | aucun | `average_precision_score` | préféré pour le déséquilibre, mais même limite de contour |
| Dice | image (puis moyenne) | $2\lvert A\cap B\rvert/(\lvert A\rvert+\lvert B\rvert)$ | par image à $\tau_{pix}$, puis médiane et moyenne sur les **63 images défectueuses** | $\tau_{pix}$ | code du run | non défini si le masque GT est vide → exclu du Dice, pas de 0 arbitraire |
| IoU | image (puis moyenne) | $\lvert A\cap B\rvert/\lvert A\cup B\rvert$ | idem | $\tau_{pix}$ | code du run | même exclusion des masques vides ; sensible aux petits objets |
| Surface de faux positifs | image | pixels prédits positifs / pixels de l'image | les **20 normales de test** : médiane et IQR | $\tau_{pix}$ | code du run | mesure ce que Dice cache sur les images saines |
| Métriques par type | pixel | AUROC/AP/Dice par groupe de défaut | par groupe | selon métrique | code du run | effectifs 20–22 : pas de classement fin |

**Traitement explicite des masques vides.** Une image normale a un masque pixel
entièrement nul :

- elle contribue normalement aux AUROC/AP pixel comme négatifs ;
- Dice et IoU sont **indéfinis** ($|A\cup B|=0$ si aucune prédiction) : on ne les met
  ni à 0 ni à 1 ; on les exclut de la moyenne et on rapporte séparément la surface de
  faux positifs ;
- si une image normale produit des pixels positifs, ils comptent comme faux positifs
  pixel, et cette surface est le résultat pertinent.

**Sensibilité du seuil pixel.** Dice/IoU sont aussi calculés avec $Q_{0{,}99}$ et
$Q_{0{,}999}$ par image (même agrégation). C'est une courbe de sensibilité, pas un
choix a posteriori.

### 3.3 Coût

Temps d'ajustement, d'extraction et de scoring mesurés séparément ; latence par image
(médiane et 95ᵉ percentile sur ≥ 30 images, après échauffement) ; mémoire maximale
mesurée ou estimée avec la méthode déclarée ; matériel déclaré. Aucune comparaison de
vitesse sans matériel et protocole identiques.

## 4. M2 — segmentation (`real_dataset` + `synthetic_dataset`)

| Objet | Métrique | Unité | Définition / convention | Agrégation | Sans GT |
|---|---|---|---|---|---|
| Qualité de segmentation | ASA | pixel (région) | pour chaque région prédite $s$, on lui attribue l'étiquette GT majoritaire ; ASA $=\sum_s \max_g \lvert s\cap g\rvert / \lvert I\rvert$ (tous les pixels, fond = une étiquette GT) | jeu géométrique synthétique (100 images) | non calculable sur MVTec réel : pas de GT objet/part |
| Qualité de segmentation | compactness | région | moyenne de $4\pi A/P^2$ (isoperimetric quotient) | synthétique + normales MVTec | calculable sans GT |
| Qualité de segmentation | undersegmentation error | pixel | $\big(\sum_g \sum_{s: \lvert s\cap g\rvert>0{,}05\lvert s\rvert} \lvert s\rvert - \sum_g \lvert g\rvert\big)/\sum_g \lvert g\rvert$ sur les régions GT premier plan ($g\ne 0$) ; le seuil 5 % porte sur la surface de la région prédite $\lvert s\rvert$ | synthétique uniquement | non calculable sur MVTec réel |
| Stabilité | recouvrement de régions | région | meilleur IoU entre régions de deux exécutions (seeds/params voisins) | normales MVTec | — |
| Fusion | $N_{régions}(\lambda)$ | région | nombre de régions après fusion pour 20 valeurs de $\lambda$ | normales MVTec | — |
| Localisation | AUROC/AP pixel | pixel | score de région projeté sur ses pixels, contre masque synthétique exact | 126 images à défaut synthétique | GT toujours connue |
| Propositions | précision/rappel | région | proposition correcte si IoU avec un défaut synthétique ≥ 0,5 | 126 images | GT toujours connue |
| Quantification | perte $\Delta E_{76}$ | pixel | écart LAB moyen sur les pixels de défaut, avant/après K-Means | 4 valeurs de $K$ | GT synthétique |
| Quantification | inertie $J(K)$ | image | somme des distances au centroïde, tracée vs $K$ | 4 valeurs de $K$ | calculable sans GT |
| Coût | temps SLIC+RAG | image | médiane, 95ᵉ percentile | normales | — |

**Lecture attendue.** Une segmentation visuellement propre avec un AUROC de
localisation faible est un résultat instructif. Le rapport montre la relation
taille de région / taille de défaut et les défauts perdus par la fusion. Aucune
phrase ne transforme « belles régions » en « bonne détection ».

## 4 bis. R1 — robustesse aux perturbations (`synthetic_dataset`)

Extension distincte de l'évaluation officielle M1/M2 : elle ne lit jamais le test
scellé M1 et ne modifie aucun résultat M1/M2. Détail du protocole :
`docs/ROBUSTNESS_PROTOCOL.md`.

| Objet | Métrique | Unité | Agrégation | Traitements |
|---|---|---|---|---|
| M1 image | AUROC, AP | image | par condition : 14 normales + 42 défauts synthétiques (perturbés) | `none`, `illum_norm`, `median3` |
| M1 pixel | AUROC pixel, AP pixel | pixel | pool des 42 images défectueuses de la condition (masques exacts) | idem |
| M2 localisation | AUROC, AP pixel N1/N2 | pixel | tables de régions des 42 défauts de la condition | `raw`, `feature_illum_norm` |
| M2 image (diagnostic) | AUROC normal vs défaut ; taux d'alerte à $\tau_{\text{image}}$ | image | max du score de région N2 ; 14 normales vs 42 défauts | `raw`, `feature_illum_norm` |
| M2 propositions | précision, rappel image | région | proposition N3 si score $\ge \tau_{\text{region}}$ et IoU masque exact $\ge 0{,}5$ | `raw`, `feature_illum_norm` |

- Deux régimes de banque normale comparés sur le même jeu : `clean` (167 images
  `fit`) et `augmented` (167 + 84 images `fit_augmented`).
- Conditions : `clean`, `dark`, `uneven_light`, `low_contrast`, `gaussian_noise`,
  `blur`, `combined`. Les résultats sont des **courbes de dégradation** par
  condition.
- Bootstrap : **block bootstrap par image source** (rééchantillonnage des 14 bases
  avec remise ; les 4 images d'une base — 1 normale + 3 défauts — sont tirées ou
  écartées ensemble). Un IC n'est calculé que pour l'AUROC image brut ; pas d'IC
  pour les métriques pixel ni les autres traitements. Réserve : 14 bases seulement,
  donc IC larges et indicatifs.
- M2 : deux seuils distincts sont calibrés par régime sur les **28 images
  `calibration_bases`** (non perturbées MVTec, disjointes des 14 bases
  d'évaluation) : $\tau_{\text{region}}$, Q0.95 des scores N2 de régions
  regroupés, pour les propositions N3 ; et $\tau_{\text{image}}$, Q0.95 des
  maxima N2 par image, pour les alertes image. Cette séparation évite de comparer
  un maximum d'image à un seuil calibré sur des régions individuelles, ce qui
  gonflerait le taux d'alerte normale avec le nombre de régions. Les runs R1.1
  archivés dans `results/R1_1/` ont utilisé un unique `tau_N3` (calibré sur les
  régions) pour les deux usages et restent inchangés ; en R1 v1.0 (archive), il
  était calibré sur les 42 `normal_val` incluant les 14 bases d'évaluation, d'où
  une réserve de chevauchement sur les alertes/propositions N3 v1.0. Dans tous les
  cas, les taux d'alerte et propositions sous conditions perturbées restent un
  diagnostic, pas un point de fonctionnement industriel calibré pour ces
  conditions.
- M1 pixel R1 est calculé sur le pool des **42 images défectueuses uniquement**,
  sans les normales comme négatifs pixellaires : il n'est **pas directement
  comparable** à l'AUROC pixel M1 officiel (qui inclut les 83 images de test).
- **Statut (révision 2026-12-25) :** protocole exécuté en v1.0 puis corrigé en
  R1.1 — quatre runs `final` R1.1 (`hog-lbp`, `resnet-nn`, `patchcore-lite`, `m2`)
  enregistrés et copiés dans `results/R1_1/`, et quatre runs R1 v1.0 archivés dans
  `results/R1/`. Les métriques, IC indicatifs et limites R1.1 sont analysés dans
  `docs/ROBUSTNESS_RESULTS_R1_1.md` ; R1 v1.0 reste dans
  `docs/ROBUSTNESS_RESULTS.md` avec la réserve de chevauchement. R1/R1.1 restent une
  extension `synthetic_dataset` : ils ne modifient pas les métriques officielles
  M1/M2 et ne constituent pas une validation industrielle.

### Révision — 2026-12-24

Deux définitions de la version 3.0 étaient dégénérées ou instables et sont corrigées
dans le code (`src/evaluation/m2_metrics.py`) avant de publier les résultats M2 :

- **UE** : la somme portait sur $\lvert s\cap g\rvert$ avec un seuil sur $\lvert g\rvert$,
  ce qui annulait presque le numérateur (formule dégénérée) et pouvait devenir négative
  sur de petits superpixels. Elle porte désormais sur la surface entière $\lvert s\rvert$
  de la région prédite, avec le seuil relatif à $\lvert s\rvert$ (règle standard de
  l'undersegmentation error) pour éviter qu'une région géante à peine chevauchante soit
  comptée en entier. Des micro-franges exclues peuvent encore donner une valeur
  légèrement négative, ce qui est déclaré.
- **ASA** : la version 3.0 prenait, pour chaque région GT, la meilleure région prédite
  unique, ce qui pénalise artificiellement une sur-segmentation correcte (une forme
  couverte par plusieurs superpixels n'en garde qu'un). Elle suit désormais la
  définition standard : chaque région prédite reçoit l'étiquette GT majoritaire et
  l'ASA est la fraction de pixels ainsi correctement étiquetés.

Le run E1 concerné (`M2-20261224-506cea49`) a été régénéré après cette correction ;
les valeurs publiées dans `docs/M2_RESULTS.md` sont celles du code corrigé.

## 5. M3 — OCR (`synthetic_dataset`)

| Métrique | Unité | Définition | Agrégation | Cas particuliers |
|---|---|---|---|---|
| Accuracy globale | caractère | corrects / total | micro, sur tout le test | rejet et non-détection comptés comme erreurs |
| Accuracy macro | caractère | moyenne des accuracies par classe | 10 classes | expose une classe faible |
| Matrice de confusion | caractère | comptes 10×10 | test complet | les rejets sont une ligne/colonne « rejet » séparée |
| Top-3 | caractère | classe correcte dans les 3 plus proches | test complet | — |
| Robustesse | caractère | accuracy vs angle, bruit gaussien, poivre et sel | par condition | une courbe par facteur, seeds déclarés |
| Couverture | caractère | acceptés / total | test complet | dépend de $\tau_{rejet}$ |
| Accuracy conditionnelle | caractère | corrects / acceptés | test complet | à lire avec la couverture |
| Taux de rejet | caractère | rejetés / total | test complet | seuil $Q_{0{,}95}$ des distances correctes de calibration |
| Latence | caractère | ms par caractère, médiane et 95ᵉ | ≥ 1000 caractères, après échauffement | — |
| Égalités 1-NN | caractère | distances exactement égales | comptées et rapportées | départage déterministe par plus petit indice de classe |

Les polices de test sont disjointes des polices d'entraînement. L'accuracy élevée sur
des chiffres synthétiques ne vaut pas validation d'un OCR industriel : cette phrase
accompagne chaque tableau M3.

## 6. M4 — vidéo et mouvement (`synthetic_dataset`)

| Métrique | Unité | Définition | Agrégation | Cas sans GT / exclusions |
|---|---|---|---|---|
| IoU masque de mouvement | frame | $\lvert M\cap G\rvert/\lvert M\cup G\rvert$ | moyenne ± écart-type sur les frames évaluables, par séquence puis par scénario | pixels occultés marqués non évaluables et exclus du dénominateur |
| Précision / rappel masque | frame | TP/(TP+FP), TP/(TP+FN) | moyenne par scénario | idem |
| EPE | point suivi | $\frac1n\sum_i \lVert\hat{\mathbf u}_i-\mathbf u_i\rVert$ | points de l'objet avec suivi valide (aller-retour < 1 px) | les points rejetés sont exclus de l'EPE et comptés dans la couverture |
| Couverture du flot | point | points suivis valides / pixels objet GT | par frame, moyenne | — |
| Taux de rejet aller-retour | point | rejetés / points suivis | par frame | — |
| IoU de suivi | frame | IoU boîte suivie / boîte GT | par frame, à partir de l'initialisation frame 0 | les frames occultées restent évaluées et sont signalées |
| FPS | frame/s | frames traitées / temps | 100 frames, 10 d'échauffement, 3 répétitions, médiane | CPU et threads déclarés |

Les trois méthodes de fond (différence simple, MOG2, KNN) sont évaluées sur les
**mêmes** séquences, avec les **mêmes** paramètres de nettoyage. Le FPS n'est comparé
qu'à protocole identique. Les cinq scénarios d'échec sont des résultats attendus, pas
des anomalies à cacher.

## 7. M5 — vision 3D (`synthetic_dataset`)

### 7.1 Stéréo

| Métrique | Unité | Définition | Agrégation | Exclusions |
|---|---|---|---|---|
| Bad-pixel rate 1 px | pixel | $\lvert d_{est}-d_{gt}\rvert>1$ | pixels valides seulement | pixels invalides/occultés exclus et leur taux rapporté |
| Bad-pixel rate 3 px | pixel | $\lvert d_{est}-d_{gt}\rvert>3$ | idem | idem |
| RMSE disparité | pixel | $\sqrt{\frac1n\sum(\hat d-d)^2}$ | pixels valides | idem |
| RMSE profondeur | mm | idem sur $Z=fB/d$ | pixels valides | erreur croissante avec $Z^2$ : rapport par tranche de $Z$ |
| Couverture | pixel | pixels valides / pixels de l'image | par paire | — |

### 7.2 SfM

| Métrique | Unité | Définition | Agrégation |
|---|---|---|---|
| Erreur de rotation | degré | angle entre $R_{est}$ et $R_{gt}$ | par paire de vues |
| Erreur de direction de translation | degré | angle entre $\hat t_{est}$ et $t_{gt}$ | par paire |
| Erreur de reprojection | pixel | RMSE des points reprojetés | points inliers |
| Taux d'inliers | point | inliers RANSAC / correspondances | par paire |
| Points triangulés | point | nombre de points 3D valides | par paire |

Aucune erreur en mètres n'est rapportée : l'échelle monoculaire n'est pas observable.

### 7.3 Lumière structurée

| Métrique | Unité | Définition | Agrégation |
|---|---|---|---|
| RMSE de hauteur | mm | $\sqrt{\frac1n\sum(\hat h-h)^2}$ | pixels valides |
| Erreur max | mm | $\max\lvert\hat h-h\rvert$ | pixels valides |
| Couverture | pixel | pixels déroulés valides / image | par condition |
| Sensibilité | mm | RMSE vs SNR et vs nombre de fréquences | courbe |

### 7.4 ToF

| Métrique | Unité | Définition | Agrégation |
|---|---|---|---|
| RMSE du nuage | mm | distance 3D point reconstruit / GT | pixels valides |
| Biais par tranche de $Z$ | mm | moyenne signée de $(\hat Z-Z)$ | tranches de 0,5 m |
| Taux d'invalides | pixel | pixels invalides / total | par scène |

Le modèle de bruit est un **écart-type** : $\sigma_Z(Z)=\sigma_0+\alpha Z^2$, avec
$\sigma_0=5$ mm et $\alpha=1{,}0$ mm/m². Le rapport écrit l'équation et ne dit jamais
« bruit proportionnel à $Z^2$ » sans préciser l'unité.

## 8. Statistiques et honnêteté

- **IC bootstrap stratifié** : on rééchantillonne les normales et les défauts
  séparément pour conserver les effectifs ; 1000 rééchantillonnages, percentiles
  2,5–97,5. Pour les métriques par type, bootstrap dans le groupe.
- **Pas de course au meilleur chiffre.** Avec 20 normales et 63 défauts, l'IC d'un
  AUROC avoisine ±0,05 à ±0,10 : deux méthodes à 0,90 et 0,93 ne sont pas
  distinguables. On écrit « non distinguables avec cet échantillon ».
- **Analyse d'erreurs obligatoire** : au moins un faux positif, un défaut manqué et
  un défaut bien localisé par méthode, avec la cause probable (représentation,
  alignement, seuil, granularité d'annotation, interpolation).
- **Séparation des statuts** : résultat de test, calibration de validation et
  observation qualitative ne sont jamais mélangés dans une même phrase.
- **Unités et non-comparabilité** : un IoU de mouvement, un AUROC pixel et une RMSE
  de hauteur ne se comparent pas. Chaque tableau a une unité et un périmètre.
- **Variantes augmentées non indépendantes** : 392 images R1 issues de 14 bases
  source (3 défauts synthétiques par base) ne sont pas 392 observations
  indépendantes ; un bootstrap par classe sur ces images est optimiste. Le block
  bootstrap par image source est implémenté pour R1 (voir §4 bis) ; pour les autres
  métriques/modules, un bootstrap par classe reste à éviter pour ce type de données.

## 9. Format des sorties

Chaque run produit :

```text
outputs/runs/<module>/<run_id>/
  config.yaml        # copie exacte de la config
  metadata.json      # dataset_id, hash du manifeste, seed, split, versions, matériel
  metrics.json       # métriques agrégées + IC + effectifs
  per_item.csv       # une ligne par image / frame / paire / région / caractère
  maps/              # cartes de score ou masques si applicable
  figures/           # overlays et courbes
  log.txt            # commandes, avertissements, échecs
  summary.md         # table prête à coller dans le rapport
```

Une valeur du rapport est retrouvable par : `run_id` → `metrics.json` →
`per_item.csv` → commande documentée. Pour les runs cités, cette preuve minimale est
aussi copiée dans `results/{M1,M2,R1}/<run_id>/` (versionnée) ; `outputs/` reste la
sortie de travail ignorée. Voir `results/README.md` et `docs/REPRODUCIBILITY.md`.

## 10. Auto-évaluation avant rendu

- [ ] Toutes les métriques du tableau principal ont un IC ou une justification de son
      absence.
- [ ] Le seuil image et le seuil pixel sont distincts, gelés, et leur convention est
      écrite.
- [ ] Les masques de test M1 n'ont été lus qu'après le gel (L2).
- [ ] Les masques vides (images normales) sont traités selon la règle §3.2.
- [ ] Chaque méthode a au moins un cas d'échec analysé.
- [ ] Chaque tableau M2–M5 porte l'étiquette `real_dataset` ou `synthetic_dataset`.
- [ ] Tout tableau R1 indique `synthetic_dataset`, les 14 bases sources et le block
      bootstrap par source (IC indicatifs, pas de conclusion sur de petits écarts).
- [ ] Aucune phrase ne transforme une observation en garantie industrielle.
- [ ] Les figures sont régénérables depuis les sorties sauvegardées.

## 11. Tests logiciels et expériences ML — ne pas confondre

| Niveau | Objet | Ce qu'il établit | Ce qu'il n'établit pas |
|---|---|---|---|
| **Tests logiciels** (`pytest`, 87 tests) | contrats, intégrité, non-fuite, formules de métriques sur cas connus, déterminisme R1, refus d'une calibration chevauchante | le code se comporte comme prévu sur les cas couverts | aucune performance de détection, aucune robustesse, aucune généralité |
| **Expériences ML M1/M2** | runs sur test scellé M1 / jeux synthétiques M2 | les valeurs mesurées dans leur protocole et leurs limites | pas une validation industrielle, pas une autre catégorie |
| **Expériences R1 / R1.1** | 4 + 4 runs sur perturbations synthétiques de 14 bases | sensibilité mesurée aux conditions déclarées ; effet de la banque augmentée ; effet de la correction de calibration | pas de nouvelles données indépendantes, pas de variation géométrique/réelle, pas de garantie de production |

Une suite de tests verte et une CI verte ne disent rien sur la robustesse du modèle :
elles disent seulement que le code couvert fonctionne. Inversement, un chiffre ML
n'est publiable qu'avec son `run_id`, son jeu déclaré (`real_dataset` /
`synthetic_dataset`), son effectif et ses limites. Les preuves des deux niveaux sont
conservées dans `results/reproducibility/` et `results/{M1,M2,R1,R1_1}/`.
