# ADR-0013 — Stéréo passive StereoSGBM comme référence 3D

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M5 (chapitre 4)
- **Lié à :** ADR-0015

## Contexte

Le chapitre 4 ouvre sur la stéréoscopie passive. Le projet a besoin d'une méthode 3D
peu coûteuse, mesurable et comparée plus tard à la vision active (lumière
structurée). Le choix de l'algorithme détermine la qualité de la carte de disparité
et le coût CPU.

## Décision

1. Utiliser **StereoSGBM** (`cv2.StereoSGBM_create`) sur des paires rectifiées, avec
   un jeu de paramètres déclaré :
   - `blockSize` 5–11 (impair),
   - `numDisparities` multiple de 16,
   - $P_1 = 8 \cdot 3 \cdot b^2$, $P_2 = 32 \cdot 3 \cdot b^2$,
   - `uniquenessRatio` 10, `disp12MaxDiff` 1, `speckleWindowSize` 100.
2. Convertir la disparité en profondeur par $Z = fB/d$ ; marquer invalides les
   pixels $d \le 0$ et ceux rejetés par le contrôle gauche-droite.
3. **Paramètres issus de la théorie, pas d'une recherche sur le test.** La plage de
   disparité découle de la géométrie de la scène simulée.
4. Évaluation : taux de pixels erronés à 1 px et 3 px, RMSE de disparité, et
   comportement dans une zone volontairement non texturée.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Block matching (BM) | très rapide | bords bruités, moins robuste | rejeté |
| SGBM + filtre WLS | carte plus lisse | dépendance contrib, sur-lissage possible | option |
| Stéréo profonde | performante | hors budget, données, GPU | rejeté |
| SGBM seul | standard, pédagogique, CPU | zones sans texture non résolues | **retenu** |

## Conséquences

**Positives**

- SGBM est dans OpenCV standard (pas de contrib) et documenté.
- La géométrie $Z=fB/d$ se vérifie analytiquement, ce qui rend l'erreur interprétable.
- La comparaison avec la lumière structurée devient possible sur le même principe
  (mesure d'une carte de profondeur connue).

**Négatives et coûts**

- Les zones sans texture restent vides : la vitre d'une bouteille est un cas
  d'échec typique, à montrer.
- L'erreur croît comme $Z^2$ : toute comparaison sans mention de la distance est
  trompeuse.
- SGBM est sensible aux paramètres $P_1/P_2$ : un seul jeu doit être figé.

## Critères de révision

- Si le contrôle gauche-droite rejette plus de 50 % des pixels, revoir la
  rectification ou la plage de disparité avant de toucher aux pénalités.
- L'ajout du filtre WLS est une amélioration mesurable, pas un remplacement
  silencieux.

## Références

- Hirschmüller, Semi-Global Matching, *IEEE TPAMI* 30(2), 2008
- Scharstein & Szeliski, taxonomie stéréo, *IJCV* 2002
- `docs/COURSE_MAPPING.md` §5.1
