# ADR-0009 — OCR par templates synthétiques et 1-NN (M3)

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M3 (chapitre 2)
- **Lié à :** ADR-0010, ADR-0018

## Contexte

Le chapitre 2 couvre la reconnaissance de caractères par génération de templates,
normalisation, filtrage, morphologie et plus proche voisin. Le projet doit montrer
cette chaîne de bout en bout, avec une évaluation honnête. Or MVTec `bottle` ne
contient pas de texte étiqueté : il faut une source de vérité terrain.

## Décision

1. **Templates synthétiques** : chiffres 0–9 rendus avec des polices système
   (`fc-list`), échelles 0,5–1,5, rotations −15° à +15°, bruit contrôlé.
2. **Normalisation 40×40** : recadrage sur la boîte englobante de l'encre,
   redimensionnement conservant le ratio, centrage avec marge fixe.
3. **Classification 1-NN** en distance L2 pixel à pixel, correspondance de la
   distance minimale, tie-break déterministe (index le plus petit).
4. **Polices d'entraînement et de test disjointes.** Sans cela, l'accuracy mesure la
   mémorisation d'un rendu, pas la lecture.
5. **Tesseract** peut servir de référence externe, jamais de méthode évaluée ni de
   solution de secours.
6. Le lien industriel (contrôle de code lot/date) est un **cas d'usage** : le rapport
   précise que l'évaluation porte sur des données synthétiques.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Templates + k-NN | un peu plus robuste | ne change pas la leçon, coût de réglage | rejeté au MVP |
| HOG + SVM | meilleure généralisation | s'éloigne du 1-NN du cours | rejeté |
| CNN OCR | état de l'art | hors programme, données et calcul | rejeté |
| Tesseract | prêt à l'emploi | aucune démonstration du chapitre | rejeté comme méthode |
| Templates + 1-NN | fidèle au cours, explicable, mesurable | sensible à l'alignement | **retenu** |

## Conséquences

**Positives**

- La chaîne complète du chapitre est visible : rendu → normalisation → débruitage →
  morphologie → classification.
- Les faiblesses du 1-NN (alignement, anti-aliasing) deviennent des résultats
  mesurés, exploitables à l'oral.
- Aucun téléchargement de dataset nécessaire.

**Négatives et coûts**

- Résultats non comparables à un OCR réel : à ne pas présenter comme tel.
- 10 classes seulement, sans majuscules ni ponctuation.
- La génération de polices dépend de celles installées sur la machine : la liste
  doit être figée dans le manifeste du run.

## Critères de révision

- Si un jeu de chiffres manuscrits étiqueté est ajouté, il devient le test
  principal et le synthétique un jeu de pré-entraînement — nouvel ADR requis.
- Augmenter à 62 classes ne se justifie que si le temps de génération et la matrice
  de confusion restent lisibles.

## Références

- `docs/COURSE_MAPPING.md` §3, `docs/EVALUATION.md` §4
