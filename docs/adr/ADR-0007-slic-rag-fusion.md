# ADR-0007 — Segmentation SLIC + RAG + fusion par seuil (M2)

- **Statut :** Accepté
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

## Critères de révision

- Si la fusion dégrade systématiquement le score région, conserver la
  sur-segmentation et requalifier la fusion comme « étape de visualisation ».
- Un $\lambda$ choisi sur les masques de test invaliderait le module.

## Références

- Achanta et al., SLIC, *IEEE TPAMI* 34(11), 2012
- Haris et al., RAG hybrid segmentation, 1998
- `docs/COURSE_MAPPING.md` §2
