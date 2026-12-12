# Décisions d'architecture (ADR)

Ce dossier consigne les décisions structurantes du projet, une par fichier, au format
MADR allégé. Il complète `specs/DECISIONS.md` (journal de la phase de spécification
v1.2) : à partir de la v2, toute nouvelle décision vit ici.

## Index

| ADR | Décision | Statut |
|---|---|---|
| [0001](ADR-0001-perimetre-coeur-et-modules.md) | Périmètre : cœur scientifique + modules M2–M5 | Accepté — révisé 2026-12-12 |
| [0002](ADR-0002-normal-only-test-scelle.md) | Protocole normal-only et jeu de test scellé | Accepté — révisé 2026-12-12 |
| [0003](ADR-0003-trois-methodes-coeur.md) | Trois méthodes de référence pour le cœur | Accepté — révisé 2026-12-12 |
| [0004](ADR-0004-split-et-seuil.md) | Split interne déterministe et seuil calibré sur validation normale | Accepté — révisé 2026-12-12 |
| [0005](ADR-0005-evaluation-image-et-pixel.md) | Double évaluation image et pixel | Accepté — révisé 2026-12-12 |
| [0006](ADR-0006-budget-cpu-first.md) | Budget CPU-first, poids gelés, mémoire bornée | Accepté |
| [0007](ADR-0007-slic-rag-fusion.md) | Segmentation SLIC + RAG + fusion par seuil (M2) | Accepté — révisé 2026-12-12 |
| [0008](ADR-0008-quantification-kmeans.md) | K-Means : ablation et visualisation, pas entrée du détecteur | Accepté |
| [0009](ADR-0009-ocr-templates.md) | OCR par templates synthétiques et 1-NN (M3) | Accepté |
| [0010](ADR-0010-pipeline-morphologique.md) | Ordre et paramètres du pipeline de débruitage et de morphologie | Accepté |
| [0011](ADR-0011-comparaison-fond.md) | Détection de mouvement : trois méthodes comparées (M4) | Accepté |
| [0012](ADR-0012-flot-et-suivi.md) | Lucas-Kanade avec validation aller-retour, MeanShift pour le suivi | Accepté |
| [0013](ADR-0013-stereo-sgbm.md) | Stéréo passive StereoSGBM comme référence 3D | Accepté |
| [0014](ADR-0014-sfm-minimal.md) | SfM minimal : SIFT, ratio de Lowe, E, RANSAC, triangulation | Accepté |
| [0015](ADR-0015-lumiere-structuree-tof.md) | Lumière structurée et ToF simulés avec vérité terrain | Accepté — révisé 2026-12-12 |
| [0016](ADR-0016-documentation-francaise.md) | Documentation en français, ADR comme format de décision | Accepté |
| [0017](ADR-0017-isolation-des-modules.md) | Isolation des modules et registre de données | Accepté — révisé 2026-12-12 |
| [0018](ADR-0018-hors-perimetre.md) | Hors périmètre explicite et conditions de réouverture | Accepté |

## Format

```md
# ADR-XXXX — Titre à l'impératif ou nominal

- **Statut :** Proposé | Accepté | Accepté — révisé AAAA-MM-JJ | Remplacé par ADR-YYYY | Abandonné
- **Date :** AAAA-MM-JJ
- **Portée :** module / plan concerné
- **Lié à :** autres ADR

## Contexte
Le problème, les contraintes, ce qui rend la décision nécessaire.

## Décision
Ce qui est décidé, en termes vérifiables.

## Alternatives considérées
| Option | Avantages | Inconvénients | Verdict |

## Conséquences
Positives, négatives, risques et mitigation.

## Critères de révision
Les faits qui rendraient cette décision obsolète.

## Références
```

## Règles

1. Une décision par fichier ; un ADR ne mélange pas deux sujets.
2. Un ADR accepté n'est **pas réécrit** : une révision ajoute une section datée
   `## Révision — AAAA-MM-JJ` qui précise ce qui change, et le statut devient
   « Accepté — révisé AAAA-MM-JJ ». Si la décision est entièrement remplacée, on crée
   un nouvel ADR et l'ancien est marqué « Remplacé par ADR-YYYY ».
3. La conséquence négative est obligatoire : un ADR sans coût est un ADR incomplet.
4. Toute décision qui change une métrique, un protocole de données ou un contrat
   d'API exige un ADR.
5. Le README et les documents de protocole citent l'ADR correspondant ; en cas de
   contradiction, la **section de révision la plus récente** tranche, puis l'ADR le
   plus récent.
6. Une révision ne peut pas contredire silencieusement une décision non citée : elle
   indique explicitement la clause modifiée.
7. Les paramètres expérimentaux (tailles de patch, nombre de franges, seuils
   numériques) vivent dans les configurations et `docs/EXPERIMENT_TRACKER.md`, pas
   dans de nouveaux ADR. Un ADR ne consigne que la décision structurante.
