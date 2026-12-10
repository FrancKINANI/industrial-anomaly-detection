# Protocole d'évaluation

**Version :** 1.0 · **Statut :** spécifié
**Décisions liées :** [ADR-0005](adr/ADR-0005-evaluation-image-et-pixel.md),
[ADR-0004](adr/ADR-0004-split-et-seuil.md)

---

## 1. Principes

1. **Mesurer, jamais inventer.** Aucun chiffre du rapport ne peut exister sans
   fichier de sortie qui le régénère.
2. **Séparer détection et localisation.** Un score image et une carte pixel sont
   deux tâches distinctes ; on ne les agrège pas en un chiffre unique.
3. **Seuil calibré hors test.** L'opérateur est choisi sur la validation normale.
4. **Petit échantillon assumé.** 63 anomalies : les écarts de quelques points de
   métrique ne sont pas des conclusions.
5. **Chaque module a sa métrique.** Comparer un IoU de masque de mouvement à un
   AUROC d'anomalie n'a aucun sens.

## 2. Module M1 — détection d'anomalies (cœur)

### 2.1 Niveau image

| Métrique | Définition | Rôle |
|---|---|---|
| AUROC | $P(s(x^+)>s(x^-))$, seuil libre | séparation globale, insensible au seuil |
| AP (average precision) | $\sum_n (R_n-R_{n-1})P_n$ | Performance en régime de faible rappel, plus informative sur données déséquilibrées |
| Matrice de confusion | normal/defectueux à seuil $\tau$ | lecture opérationnelle |
| Précision, rappel, F1 | à seuil $\tau$ | coût des faux positifs vs défauts manqués |
| Rappel par type de défaut | `broken_large`, `broken_small`, `contamination` | diagnostic des modes d'échec |

**Seuil $\tau$ :** 95ᵉ percentile des scores de la validation normale, orienté
« plus grand = plus anormal ». Justification : on accepte par construction ~5 % de
fausses alertes sur des images normales ; on ne prétend pas à un taux garanti en
production. La règle, le percentile et la valeur sont enregistrés dans la config.

### 2.2 Niveau pixel

| Métrique | Définition | Remarque |
|---|---|---|
| AUROC pixel | sur tous les pixels, masque binaire | dominé par le fond : à interpréter avec prudence |
| AP pixel | idem, insensible au déséquilibre | préféré pour comparer |
| IoU / Dice à seuil | $\lvert A\cap B\rvert/\lvert A\cup B\rvert$ ; $2\lvert A\cap B\rvert/(\lvert A\rvert+\lvert B\rvert)$ | seuil choisi sur cartes de validation normales |
| Taille relative des défauts | surface masque / surface image | contexte indispensable |
| Overlays | superpositions qualitatives | 6 à 10 cas, dont échecs |

Règles de traitement :

- images normales = masque vide ; un masque vide et une carte non vide comptent
  comme faux positifs pixel ;
- redimensionnement des masques en **plus proche voisin** uniquement ;
- les cartes de score sont ramenées à la résolution native avant comparaison ;
- les métriques pixel globales sont complétées par un résumé par type de défaut.

### 2.3 Coût

Temps d'ajustement, d'extraction et de scoring mesurés séparément ; latence par
image (médiane et 95ᵉ percentile sur ≥ 30 images, après échauffement) ; mémoire
maximale estimée ; matériel déclaré. Aucune comparaison de vitesse entre deux
méthodes sans le même matériel et le même protocole.

## 3. Module M2 — segmentation

| Objet mesuré | Métrique | Ce qu'elle révèle |
|---|---|---|
| Qualité de sur-segmentation | ASA (achievable segmentation accuracy), compactness, undersegmentation error | les régions respectent-elles les frontières réelles ? |
| Stabilité de la fusion | $N_{régions}(\lambda)$ | compromis sur-segmentation / fusion excessive |
| Localisation par région | AUROC des scores de région vs pixels de défaut | la segmentation sert-elle à détecter ? |
| Quantification | inertie $J(K)$ ; perte de contraste LAB sur les pixels de défaut | que détruit la quantification ? |
| Coût | temps SLIC + RAG par image | faisabilité |

**Lecture attendue :** une segmentation visuellement propre avec un AUROC région
faible est un résultat instructif, pas un échec à cacher. Le rapport doit montrer
la relation taille de région / taille de défaut.

## 4. Module M3 — OCR

| Métrique | Définition |
|---|---|
| Accuracy globale | caractères correctement classés / total |
| Matrice de confusion 10×10 | confusions chiffre → chiffre |
| Accuracy par classe | expose les classes faibles (1/7, 3/8, 6/5…) |
| Robustesse | accuracy vs niveau de bruit, angle, flou |
| Top-3 | le bon chiffre est-il dans les trois meilleurs ? |
| Latence | ms par caractère |

Protocole : polices de test **disjointes** des polices d'entraînement ; trois
niveaux de bruit et trois angles, chacun avec un seed enregistré ; un seul passage
d'évaluation, sans réglage après lecture des résultats.

## 5. Module M4 — vidéo et mouvement

| Métrique | Définition | Portée |
|---|---|---|
| IoU masque de mouvement | vs vérité terrain par frame | qualité de la détection |
| Précision / rappel | par frame, puis moyenne ± écart-type | nature des erreurs |
| EPE (end-point error) | $\frac1n\sum\lVert \hat{\mathbf{u}}_i-\mathbf{u}_i\rVert$ | qualité du flot sur translation connue |
| Taux de rejet aller-retour | points écartés / points suivis | fiabilité des appariements |
| IoU de suivi | fenêtre suivie vs vérité terrain | MeanShift |
| FPS | images traitées / seconde | faisabilité |

Les trois méthodes de fond (différence simple, MOG2, KNN) sont évaluées sur les
**mêmes** séquences et les **mêmes** paramètres de nettoyage morphologique, afin que
la comparaison isole la méthode de fond.

## 6. Module M5 — vision 3D

| Sous-module | Métrique | Seuil usuel |
|---|---|---|
| Stéréo SGBM | taux de pixels erronés (bad 1 px, bad 3 px), RMSE disparité | standards de la littérature stéréo |
| SfM | erreur de rotation (°), erreur de direction de translation (°), erreur de reprojection (px), taux d'inliers, nombre de points triangulés | pas d'erreur métrique : échelle non observable |
| Lumière structurée | RMSE de hauteur (mm), erreur max | sur carte de hauteur connue |
| ToF | RMSE du nuage (mm), biais par zone | sur profondeur simulée |

Règles : déclarer les zones invalides (disparité nulle) au lieu de les imputer
silencieusement ; rapporter l'erreur en fonction de la distance, puisqu'elle croît
comme $Z^2$ en stéréo.

## 7. Statistiques et honnêteté

- **Intervalles de confiance** par bootstrap sur les images (1000 rééchantillonnages,
  percentiles 2,5–97,5). Avec 20 normales et 63 anomalies, l'IC d'un AUROC avoisine
  typiquement ±0,05 à ±0,10 : deux méthodes à 0,90 et 0,93 ne sont pas
  distinguables.
- **Pas de course au meilleur chiffre.** Un tableau avec IC et tailles
  d'échantillon vaut mieux qu'un classement sans incertitude.
- **Analyse d'erreurs obligatoire** : au moins un faux positif, un défaut manqué et
  un défaut bien localisé par méthode, avec la cause probable (représentation,
  alignement, seuil, granularité d'annotation).
- **Séparation des statuts** : résultat de test, calibration de validation, et
  observation qualitative ne sont jamais mélangés dans la même phrase.

## 8. Format des sorties

Chaque run produit :

```text
metrics.json        # métriques agrégées + IC
per_item.csv        # une ligne par image / frame / paire / région
figures/            # overlays et courbes
summary.md          # table prête à coller dans le rapport
```

Une valeur du rapport doit être retrouvable par : `run_id` → `metrics.json` →
`per_item.csv` → commande documentée.

## 9. Auto-évaluation avant rendu

- [ ] Toutes les métriques du tableau principal ont un IC ou une justification de
      son absence.
- [ ] Le seuil est calibré sur la validation normale et sa valeur est dans la config.
- [ ] Les masques de test n'ont été lus qu'après le gel.
- [ ] Chaque méthode a au moins un cas d'échec analysé.
- [ ] Aucune phrase ne transforme une observation en garantie industrielle.
- [ ] Les figures sont régénérables depuis les sorties sauvegardées.
