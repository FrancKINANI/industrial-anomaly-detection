# ADR-0003 — Trois méthodes de référence pour le cœur

- **Statut :** Accepté — révisé le 2026-12-12 (voir §Révision)
- **Date :** 2026-12-10
- **Portée :** M1
- **Lié à :** ADR-0002, ADR-0006

## Contexte

Il faut comparer des familles de méthodes, pas trois variantes de la même idée. Le
projet doit rester exécutable sur un ordinateur portable, sans entraînement lourd, et
produire à la fois un score image et une localisation pixel.

## Décision

Trois méthodes, dans cet ordre de complexité :

1. **HOG/LBP + One-Class SVM** — descripteurs locaux explicables, décision one-class,
   cartes par tuiles.
2. **ResNet18 gelé (ImageNet) + plus proche voisin de patches** — représentation
   profonde transférée, banque de patches normaux.
3. **PatchCore** — banque de mémoire réduite par coreset, score par distance au plus
   proche voisin, re-pondération pour le score image.

Toutes partagent le même contrat : `fit(normal_fit)`, `score(images)`, `metadata()`.
Le seuillage reste externe.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Autoencodeur convolutif | reconstruction intuitive | entraînement, instable, carte floue | rejeté (hors budget) |
| CNN supervisé from scratch | familier | pas de labels de défaut, coût élevé | rejeté |
| PaDiM / FastFlow | bons résultats publiés | complexité d'implémentation supplémentaire | rejeté (temps) |
| Trois méthodes ci-dessus | progression pédagogique claire, coût maîtrisé | PatchCore à adapter | **retenu** |

## Conséquences

**Positives**

- Le rapport raconte une progression : descripteur conçu → représentation apprise →
  mémoire locale.
- Chaque méthode apporte une réponse différente à « qu'est-ce que le normal ? ».
- Aucune ne nécessite d'entraînement long ni de GPU.

**Négatives et coûts**

- ResNet18 ImageNet n'est pas spécialisé défauts industriels : écart de domaine
  attendu, à analyser.
- PatchCore impose une gestion mémoire et une réduction de banque, donc un risque de
  simplification abusive à documenter.
- Trois implémentations = trois fois plus de surface de bug et de tuning.

**Mitigation**

- Tuning borné et pré-déclaré (2–3 configurations par méthode).
- PatchCore : comparer la version coreset à un sous-échantillonnage aléatoire pour
  mesurer le coût de la simplification.
- Toute déviation à la référence publiée est consignée dans le run.

## Révision — 2026-12-12

La troisième méthode est nommée **PatchCore-lite (ResNet18)** tant que les trois
écarts suivants subsistent : backbone ResNet18 au lieu de WideResNet50, absence de
re-pondération locale du score, et coreset plafonné à 20 000 patches. Ces écarts sont
écrits dans `metadata()` et dans chaque tableau de résultats.

Une **reproduction fidèle de PatchCore** exige le backbone de référence, la
re-pondération et une vérification d'équivalence mesurée ; elle ne peut être déclarée
qu'après ces mesures. Le nom `PatchCore` seul est réservé à cette reproduction.

## Critères de révision

- Si PatchCore ne tient pas dans le budget mémoire, le remplacer par une variante
  documentée plutôt que de le présenter comme conforme.
- Une quatrième méthode n'entre que si les trois premières sont complètes et
  évaluées.

## Références

- Dalal & Triggs, HOG, CVPR 2005 ; Ojala et al., LBP, TPAMI 2002
- He et al., ResNet, CVPR 2016
- Roth et al., PatchCore, CVPR 2022
- `docs/COURSE_MAPPING.md` §7
