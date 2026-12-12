# ADR-0007 — Segmentation SLIC + RAG + fusion par seuil (M2)

- **Statut :** Accepté — révisé le 2026-12-12 (voir §Révision)
- **Date :** 2026-12-10
- **Portée :** M2 (chapitre 1)
- **Lié à :** ADR-0001, ADR-0008

## Contexte

Le chapitre 1 enseigne la segmentation par régions : sur-segmentation SLIC, graphe
d'adjacence, fusion par seuil. Le projet a besoin d'une segmentation qui serve à
quelque chose d'industriel : proposer des régions suspectes, mesurer leur surface,
expliquer une décision. Une segmentation purement décorative n'apporterait rien.

## Décision

Construire M2 comme une chaîne **SLIC → RAG → fusion par seuil**, avec trois usages :

1. **Propositions de régions** : chaque région reçoit un score d'écart au modèle
   normal (statistiques de couleur/texture des régions normales), produisant une
   carte région-interprétable.
2. **Mesure de taille** : surface de chaque région, comparée à la taille des défauts
   connus, pour exposer la limite structurelle de l'approche.
3. **Explicabilité** : un tableau « région → score → surface → couleur moyenne »
   accompagne chaque image, ce qu'une carte de pixels ne fournit pas.

Paramètres déclarés : $K \approx 300$, $m = 10$, 10 itérations, seuil de
connectivité ; $\lambda$ de fusion choisi sur images **normales** uniquement.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Seuillage global (Otsu) | trivial, rapide | inadapté aux images complexes, pas de régions | rejeté comme méthode principale |
| Watershed | frontières nettes | dépend des marqueurs, instable | rejeté |
| Felzenszwalb | rapide, hiérarchique | moins pédagogique vis-à-vis du cours | rejeté |
| Segmentation profonde | performante | hors programme, données d'entraînement requises | rejeté |
| SLIC + RAG + fusion | couvre exactement le chapitre, paramètres interprétables | sensible au seuil $\lambda$ | **retenu** |

## Conséquences

**Positives**

- Chaque paramètre a un sens géométrique ou colorimétrique explicable à l'oral.
- La courbe $N_{régions}(\lambda)$ documente le compromis sur-segmentation/fusion.
- Le score par région est plus lisible qu'une heatmap de patches.

**Négatives et coûts**

- Un défaut plus petit qu'une région est structurellement invisible après fusion :
  c'est une limite de la méthode, pas un bug.
- SLIC exige `opencv-contrib-python` ou `scikit-image` : dépendance supplémentaire.
- Le score par région nécessite de définir des features de région (moyenne LAB,
  écarts-types, texture LBP) et donc un second modèle statistique normal.

**Mitigation**

- Conserver aussi le score **au niveau superpixel** avant fusion, pour montrer ce
  que la fusion détruit.
- Rapporter systématiquement la distribution taille-région / taille-défaut.
- Ne pas utiliser M2 comme détecteur principal : il illustre, il ne remplace pas M1.

## Révision — 2026-12-12

Le score de région était nommé sans être défini. Il est spécifié ici, avec ses trois
niveaux et sa vérité terrain.

### 1. Trois niveaux à ne pas confondre

| Niveau | Objet | Rôle |
|---|---|---|
| **N1 — superpixel** | sortie SLIC ($K \approx 300$, $m=10$, 10 itérations, connectivité) | unité de calcul, avant fusion |
| **N2 — région fusionnée** | composante connexe après RAG + seuil $\lambda$ | unité d'interprétation et de score |
| **N3 — proposition suspecte** | région N2 dont le score dépasse un seuil calibré sur le normal | sortie d'alarme, surface mesurable |

Les métriques de N1 et N2 ne sont pas interchangeables : N1 montre ce que la fusion
peut détruire, N2 ce que l'opérateur voit.

### 2. Features de région (18 dimensions)

Pour chaque région, sur l'image en CIELAB :

| Groupe | Features | Dimensions |
|---|---|---|
| couleur | moyenne $L,a,b$ | 3 |
| couleur | écart-type $L,a,b$ | 3 |
| contour | moyenne de $\lVert\nabla I\rVert$ (Sobel sur luminance) | 1 |
| texture | histogramme LBP uniforme ($P=8$, $R=1$), 10 classes, normalisé | 10 |
| géométrie | fraction de surface de l'image | 1 |

### 3. Normalisation et référence normale

- Chaque feature est **z-scorée robustement** avec la médiane et l'écart
  interquartile des régions N2 issues des **167 images d'ajustement normales** :
  $z = (x-\mathrm{médiane})/(\mathrm{IQR}/1{,}349)$, puis clipping à $\pm 5$.
- Les paramètres de normalisation sont ajustés sur l'ajustement uniquement et
  appliqués tels quels à la validation et au test M2.
- La **référence normale** est la banque des features z-scorées de ces régions N2.
  Aucune région de validation ni de test n'entre dans la banque.

### 4. Score et agrégation

- **Score de région** : distance euclidienne moyenne aux $k=5$ régions normales les
  plus proches dans l'espace normalisé. $k=5$ est déclaré a priori pour lisser la
  variabilité des petites régions ; $k=1$ et $k=10$ sont rapportés en sensibilité.
- **Score pixel** : chaque pixel reçoit le score de sa région N2 (carte en escalier).
  C'est volontaire : cela rend visible la granularité de la méthode et interdit de
  prétendre à des contours fins.
- **Score image (diagnostic M2 uniquement)** : maximum des scores de région.
- **Seuil de proposition N3** : 95ᵉ percentile des scores de région N2 sur les
  **42 images normales de validation** (même convention d'interpolation et
  d'égalités que l'ADR-0004). Une région au-dessus devient une proposition.

### 5. Vérité terrain et séparation qualité / détection

MVTec AD ne fournit **pas** de segmentation objet/part; on ne peut donc pas calculer
ASA/UE « standards » sur les images réelles. Le protocole sépare explicitement :

1. **Qualité de segmentation** :
   - sur un **jeu synthétique géométrique** (formes et textures dont les frontières
     sont connues), on calcule ASA, compactness et undersegmentation error ;
   - sur les images MVTec normales, on rapporte seulement la **compacité** et la
     **stabilité** (recouvrement des régions entre deux seeds/paramètres voisins),
     faute de vérité terrain de segmentation.
2. **Capacité de détection** :
   - des défauts synthétiques (rayures, taches, variations de teinte) sont collés sur
     les **42 images normales de validation M2** avec masque exact ;
   - ces images et ces masques ne proviennent jamais du test M1 ; les masques M1 ne
     sont jamais lus par M2 ;
   - on calcule l'AUROC/AP pixel contre ces masques, et la précision/rappel des
     propositions N3 à IoU ≥ 0,5.
3. **Ce qui est interdit** : déduire une bonne détection d'une belle segmentation,
   ou choisir $\lambda$ sur les masques de test M2.

### 6. Courbe de fusion et ablation

- $\lambda$ parcourt une grille de 20 valeurs log-espacées entre le plus petit et le
  plus grand poids d'arête observés ; $N_{régions}(\lambda)$ est un livrable.
- L'ablation K-Means teste $K \in \{4, 8, 16, 32\}$ et mesure la perte de contraste
  LAB ($\Delta E_{76}$ moyen) sur les pixels de défaut synthétique, avant/après
  quantification. Elle ne sert jamais d'entrée au détecteur.

## Critères de révision

- Si la fusion dégrade systématiquement le score région, conserver la
  sur-segmentation et requalifier la fusion comme « étape de visualisation ».
- Un $\lambda$ choisi sur les masques de test invaliderait le module.

## Références

- Achanta et al., SLIC, *IEEE TPAMI* 34(11), 2012
- Haris et al., RAG hybrid segmentation, 1998
- `docs/COURSE_MAPPING.md` §2
