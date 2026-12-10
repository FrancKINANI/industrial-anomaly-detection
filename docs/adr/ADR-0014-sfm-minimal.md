# ADR-0014 — SfM minimal : SIFT, ratio de Lowe, E, RANSAC, triangulation

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M5 (chapitre 4)
- **Lié à :** ADR-0013, ADR-0018

## Contexte

Le chapitre 4 présente la Structure from Motion : caractéristiques invariantes,
appariement filtré, géométrie épipolaire, pose, triangulation. Une implémentation
complète (COLMAP, ajustement de faisceaux) est hors budget et hors programme. Il
faut un pipeline minimal mais **correct**, dont les limites soient explicites.

## Décision

Pipeline à deux vues, dans cet ordre :

1. **SIFT** : détection (extrema de différence de gaussiennes), orientation,
   descripteur 128-D.
2. **Appariement** par plus proche voisin, filtré par le **test du ratio de Lowe**
   (seuil 0,75 par défaut).
3. **Matrice essentielle** $E$ par méthode des 5 points + **RANSAC** (seuil de
   reprojection ~1 px), caméra étalonnée.
4. **Pose** par décomposition $E=[t]_\times R$, sélection de la solution par
   **chéirality** (points devant les deux caméras).
5. **Triangulation** par DLT, rejet des points à profondeur négative ou à erreur de
   reprojection excessive.

Ce qui est **explicitement exclu** : ajustement de faisceaux, échelle métrique,
reconstruction dense, plus de deux vues.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| ORB + 8 points | rapide | moins robuste, moins pédagogique | rejeté |
| COLMAP complet | état de l'art | boîte noire, hors programme, lourd | rejeté |
| 5 points + RANSAC + triangulation | correct, explicable | pas d'échelle, pas de BA | **retenu** |
| PnP sur objet connu | échelle métrique possible | suppose un modèle 3D de l'objet | hors périmètre |

## Conséquences

**Positives**

- Chaque étape du chapitre est visible et paramétrable.
- L'erreur angulaire (rotation, direction de translation) est mesurable sans échelle.
- Le rôle du test de Lowe et de RANSAC est quantifiable (taux d'inliers).

**Négatives et coûts**

- Reconstruction définie à un facteur d'échelle près : aucune erreur en mètres ne
  doit être annoncée.
- Sans ajustement de faisceaux, la dérive sur deux vues reste limitée mais réelle.
- SIFT est breveté historiquement ; en pratique OpenCV l'expose, mais la question de
  licence doit être vérifiée avant diffusion.

## Critères de révision

- Si le taux d'inliers RANSAC tombe sous ~30 %, revoir la paire d'images plutôt que
  baisser le seuil.
- Trois vues ou plus exigeraient une triangulation incrémentale et un début de BA :
  nouvel ADR obligatoire.

## Références

- Lowe, SIFT, *IJCV* 60(2), 2004
- Nistér, five-point algorithm, *IEEE TPAMI* 26(6), 2004
- Hartley & Zisserman, *Multiple View Geometry*, 2004
- `docs/COURSE_MAPPING.md` §5.2
