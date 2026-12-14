# État réel du projet

**Dernière mise à jour :** 2026-12-14
**Version documentaire :** 3.0
**Statut global :** **M1 terminé — trois méthodes évaluées une fois sur le test
scellé, seuils gelés avant lecture, erreurs analysées.** M2–M5 restent `not_started`.
Les résultats et leurs limites sont dans [M1_RESULTS.md](M1_RESULTS.md).

Ce fichier est le registre de vérité de l'avancement. Il est mis à jour à chaque
frontière de module, avant toute rédaction de résultat. Le rapport et le README
doivent raconter la même chose que ce tableau.

---

## 1. Statuts

| Statut | Signification | Preuve minimale |
|---|---|---|
| `not_started` | aucun travail expérimental | aucune |
| `in_progress` | travail commencé, critères de sortie non atteints | branche/commit, commande, run partiel |
| `partially_completed` | certaines expériences validées, d'autres manquantes | runs enregistrés + liste des manques |
| `completed` | critères de sortie vérifiés | runs, métriques, figures, limites écrites |
| `blocked` | une dépendance empêche la progression | dépendance nommée et raison |

## 2. Tableau de bord

| Module | Périmètre | Statut | Runs | Preuves disponibles | Manques principaux |
|---|---|---|---|---|---|
| **M1 — DET** | 3 méthodes, image/pixel, test scellé | `completed` (réserve §7 de `M1_RESULTS.md`) | 6 `exploratory` + 3 `final` | 60 tests verts ; seuils gelés (`23603f59…`) ; L2 mesuré (AUROC image 0,940 / 1,000 / 1,000), analyse d'erreurs, démo hors ligne | résultats par catégorie, IC pixel, mémoire dans les runs finaux |
| **M2 — SEG** | SLIC/RAG/fusion, score de région, GT synthétique | `not_started` | aucun | aucune | tout |
| **M3 — OCR** | templates, morphologie, 1-NN | `not_started` | aucun | aucune | tout |
| **M4 — VID** | 3 fonds, LK, MeanShift | `not_started` | aucun | aucune | tout |
| **M5 — 3D** | SGBM, SfM, lumière structurée, ToF | `not_started` | aucun | aucune | tout |

**M1 est prioritaire et désormais clos** (avec sa réserve de protocole déclarée).
M2 peut démarrer ; aucun module M3–M5 ne démarre avant que M2 ait produit son premier
jeu de métriques, sauf décision explicite consignée ici.

## 3. Ce qui est spécifié mais non implémenté

| Élément | Document de référence | Statut |
|---|---|---|
| périmètre M1–M5 | `specs/PROJECT_SPEC.md` §3 | spécifié |
| M1 — trois détecteurs, seuils, évaluation scellée | `specs/EXPERIMENT_PLAN.md` §3 | **implémenté et mesuré** (`M1_RESULTS.md`) |
| couche données (registre, manifeste, split, accès) | `docs/DATA_PROTOCOL.md` | **implémenté et testé** |
| protocole normal-only et L0/L1/L2 | ADR-0002 | spécifié |
| split 167/42 et seuils | ADR-0004 | spécifié |
| protocoles M1–M5 | `specs/EXPERIMENT_PLAN.md` | spécifié |
| données et manifestes | `docs/DATA_PROTOCOL.md` | spécifié |
| métriques et conventions | `docs/EVALUATION.md` | spécifié |
| contrats logiciels | `docs/ARCHITECTURE.md` | spécifié |
| structure des runs | `docs/REPRODUCIBILITY.md` | spécifié |
| rapport et soutenance | `docs/REPORT_OUTLINE.md` | planifié |

Aucune ligne de ce tableau ne vaut « implémenté » ou « mesuré ».

## 4. Critères de sortie (rappel)

Un module passe à `completed` seulement si :

1. ses expériences s'exécutent par une commande documentée ;
2. ses résultats sont enregistrés sous `outputs/runs/<module>/<run_id>/` ;
3. ses métriques sont calculées par du code, pas à la main ;
4. ses limites sont écrites là où le résultat apparaît ;
5. ses conclusions sont soutenues par les valeurs mesurées, avec IC si l'échantillon
   le permet ;
6. `EXPERIMENT_TRACKER.md` contient les runs correspondants.

Le détail par module est dans `specs/PROJECT_SPEC.md` §7 et `docs/ROADMAP.md` §6.

## 5. Ce que le projet ne revendique pas

- Aucune performance de détection, de localisation, d'OCR, de suivi ou de 3D.
- Aucune généralisation au-delà de `bottle` et des données déclarées.
- Aucune validation industrielle, certification, ou fonctionnement temps réel.
- Aucune reproduction fidèle de PatchCore : la cible est **PatchCore-lite**, nommée
  comme telle.

## 6. Journal des mises à jour

| Date | Changement | Preuve |
|---|---|---|
| 2026-12-12 | création du registre ; tous les modules `not_started` | aucun run |
| 2026-12-14 | M1 passe `in_progress` : registre, scan d'intégrité, manifeste SHA-256, split 167/42, garde-fou anti-fuite, CLI ; 34 tests unitaires verts | `pytest` (34 passed), commit |
| 2026-12-14 | MVTec `bottle` placé hors dépôt ; audit L0 (292 images, 63 masques, compteurs conformes) ; manifeste et split générés et validés | `build_manifest`, `build_split` ; split `fit=167 normal_val=42` |
| 2026-12-14 | méthode 1 (HOG/LBP + OC-SVM) implémentée ; 4 runs exploratory sur validation normale (nu 0,05/0,1, ablations HOG/LBP) | `outputs/runs/M1/` ; 43 tests |
| 2026-12-14 | méthodes 2 et 3 (ResNet18 1-NN, PatchCore-lite) ; 2 runs exploratory ; seuils image/pixel gelés (`m1_freeze.json`, sha256 `23603f59…`) | `outputs/runs/M1/` ; 54 tests |
| 2026-12-14 | L2 : 3 runs `final` (AUROC image 0,940 / 1,000 / 1,000 ; pixel 0,753 / 0,980 / 0,979), analyse d'erreurs, démo hors ligne ; M1 → `completed` avec réserve de protocole déclarée | `M1_RESULTS.md` ; 60 tests |

## 7. Règle d'honnêteté

Une case vide n'est pas un zéro. Un module non commencé n'est pas un échec caché :
c'est un état déclaré. La soutenance présente l'état réel, pas l'ambition.
