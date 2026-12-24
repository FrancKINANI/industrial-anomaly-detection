# État réel du projet

**Dernière mise à jour :** 2026-12-24
**Version documentaire :** 3.1
**Statut global :** **M1 et M2 terminés. M1 : trois méthodes évaluées une fois sur le
test scellé, seuils gelés avant lecture, erreurs analysées. M2 : SLIC/RAG/fusion,
score de région et ablation K-Means mesurés sur données synthétiques.** M3–M5 restent
`not_started`. Les résultats et leurs limites sont dans
[M1_RESULTS.md](M1_RESULTS.md) et [M2_RESULTS.md](M2_RESULTS.md). La suite de tests
(85 tests) s'exécute localement ; le workflow GitHub Actions (`.github/workflows/ci.yml`,
fixtures synthétiques uniquement) est configuré mais pas encore exécuté (non poussé).
Une extension **R1 — robustesse** (jeu
`synth-bottle-robust-v1` et runner) est préparée mais **non exécutée** : voir
[ROBUSTNESS_PROTOCOL.md](ROBUSTNESS_PROTOCOL.md).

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
| **M1 — DET** | 3 méthodes, image/pixel, test scellé | `completed` (réserve §7 de `M1_RESULTS.md`) | 6 `exploratory` + 3 `final` | 60 tests à la clôture M1 (85 aujourd'hui, suite complète) ; seuils gelés (`23603f59…`) ; L2 mesuré (AUROC image 0,940 / 1,000 / 1,000), analyse d'erreurs, démo hors ligne | résultats par catégorie, IC pixel, mémoire dans les runs finaux |
| **M2 — SEG** | SLIC/RAG/fusion, score de région, GT synthétique | `completed` | 1 `validation` (E2) + 4 `final` (E1, E3, E4, E5) | 85 tests verts (suite complète) ; gel λ `a1657a53…` ; E1 GT géométrique, E2 courbe $N(\lambda)$/stabilité, E3 défauts synthétiques et perte par fusion, E4 ablation K-Means, E5 coût ; figures et limites dans `M2_RESULTS.md` | aucune GT objet/part sur MVTec réel : localisation mesurée sur défauts synthétiques seulement |
| **M3 — OCR** | templates, morphologie, 1-NN | `not_started` | aucun | aucune | tout |
| **M4 — VID** | 3 fonds, LK, MeanShift | `not_started` | aucun | aucune | tout |
| **M5 — 3D** | SGBM, SfM, lumière structurée, ToF | `not_started` | aucun | aucune | tout |

**M1 est clos** (avec sa réserve de protocole déclarée) et **M2 est clos** dans son
périmètre déclaré : ses métriques sont mesurées sur des données synthétiques, jamais
sur les défauts MVTec ni sur le test M1. M3 peut démarrer ; aucun module M3–M5 ne
démarre avant que le module précédent ait produit son jeu de métriques, sauf décision
explicite consignée ici.

## 3. Ce qui est spécifié, implémenté, mesuré

Trois colonnes distinctes, trois niveaux de preuve distincts : `spécifié` = écrit dans
la référence normative ; `implémenté` = code et tests présents dans le dépôt ;
`mesuré` = run enregistré et métriques publiées. Une case vide n'est pas un zéro.

| Élément | Référence | Spécifié | Implémenté | Mesuré |
|---|---|---|---|---|
| périmètre M1–M5 | `specs/PROJECT_SPEC.md` §3 | oui | — | — |
| couche données (registre, manifeste, split, accès) | `docs/DATA_PROTOCOL.md` | oui | oui (testé) | audit L0 fait |
| split 167/42 et seuils M1 | ADR-0004, `m1_freeze.json` | oui | oui (gel hashé) | oui (L1) |
| M1 — HOG/LBP + OC-SVM | `specs/EXPERIMENT_PLAN.md` §3 | oui | oui | oui (`M1_RESULTS.md`) |
| M1 — ResNet18 gelé + 1-NN | `specs/EXPERIMENT_PLAN.md` §3 | oui | oui | oui (`M1_RESULTS.md`) |
| M1 — PatchCore-lite | `specs/EXPERIMENT_PLAN.md` §3 | oui | oui | oui (`M1_RESULTS.md`) |
| M2 — split 167/42, données synthétiques et gel λ | `specs/EXPERIMENT_PLAN.md` §4, `m2_freeze.json` | oui | oui (gel hashé `a1657a53…`) | oui (E2) |
| M2 — SLIC + RAG + fusion par seuil λ | `specs/EXPERIMENT_PLAN.md` §7, ADR-0007 | oui | oui (`src/seg/features.py`) | oui (`M2_RESULTS.md` E1/E2/E3) |
| M2 — features et score de région | `specs/EXPERIMENT_PLAN.md` §7 | oui | oui (`src/seg/features.py`) | oui (`M2_RESULTS.md` E3) |
| M2 — ablation K-Means | `specs/EXPERIMENT_PLAN.md` §7, ADR-0008 | oui | oui (`src/seg/quantize.py`) | oui (`M2_RESULTS.md` E4) |
| métriques et conventions | `docs/EVALUATION.md` | oui | oui (`src/evaluation/`, `m2_metrics.py`) | oui (M1 et M2) |
| structure des runs | `docs/REPRODUCIBILITY.md` | oui | oui (`shared/run.py`) | oui (9 runs M1, 5 runs M2) |
| intégration continue | `.github/workflows/ci.yml` | oui | oui (workflow CI) | `pytest` sur fixtures, sans dataset MVTec ; 85 tests verts localement ; workflow configuré, non encore exécuté (non poussé) |
| R1 — robustesse (perturbations + banque augmentée) | `specs/EXPERIMENT_PLAN.md` §14, `docs/ROBUSTNESS_PROTOCOL.md` | oui | oui (générateur, manifeste, runner, 7 tests) | **non** (aucun run R1 exécuté) |
| contrats logiciels | `docs/ARCHITECTURE.md` | oui | partiel (`Detector`, runs, `seg` ; `ocr/vid/three_d` absents) | — |
| M3–M5 (protocoles, données, méthodes) | `specs/EXPERIMENT_PLAN.md` §8–§10 | oui | non | non |
| rapport et soutenance | `docs/REPORT_OUTLINE.md` | oui (plan) | non | — |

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

- La CI n'exécute ni les runs M1/M2 ni la génération de données : le dataset MVTec
  n'est pas dans le dépôt. Elle valide la suite `pytest` sur fixtures synthétiques ;
  une CI verte ne prouve pas la régénération des résultats scientifiques.
- Aucune performance de robustesse R1 n'est revendiquée : les données et le code R1
  existent, mais aucun run R1 n'est enregistré et aucune métrique n'est publiée.
- R1 ne lit jamais le test scellé M1 ni ses masques ; ses images d'évaluation sont
  des perturbations de 14 bases normales et de défauts synthétiques M2, pas un
  échantillon indépendant.
- Aucune performance d'OCR, de suivi ou de 3D : M3–M5 sont `not_started`.
- Pour M1, seules les performances publiées dans `M1_RESULTS.md` sont revendiquées,
  pour `bottle` uniquement (83 images de test, 63 défauts) ; aucune généralisation à
  d'autres catégories, aucun temps réel, aucune validation industrielle.
- Pour M2, les métriques de segmentation (ASA, UE, compactness) sont mesurées sur le
  GT exact du jeu géométrique synthétique (`synthetic_dataset`), et la localisation /
  la fusion sur des défauts synthétiques injectés dans des images normales MVTec
  `bottle` (`synthetic_dataset`) : ce ne sont pas des performances sur les défauts
  MVTec réels. M2 n'a jamais lu le test M1 ni ses masques.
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
| 2026-12-15 | correction des descriptions obsolètes (README, EVALUATION, STATUS §3/§5, TRACKER, REPRODUCIBILITY, ARCHITECTURE, REPORT_OUTLINE, ROADMAP) ; aucun résultat ni décision gelée modifié | ce commit |
| 2026-12-24 | M2 implémenté : SLIC/RAG vectorisé, fusion λ, features de région 18 dims, score k-NN de région, métriques ASA/UE corrigées, ablation K-Means ; générateurs et manifestes de données M2 ; 78 tests verts | commit `bde81f8` ; `pytest` (78 passed) |
| 2026-12-24 | M2 exécuté depuis le commit propre `74fd179` : E2 validation (λ_ref 6,0718), gel `m2_freeze.json` sha256 `a1657a53…`, E1/E3/E4/E5 `final` ; M2 → `completed` dans son périmètre synthétique | 5 runs `outputs/runs/M2/` (git_dirty: false) ; `M2_RESULTS.md` ; 78 tests |
| 2026-12-24 | CI GitHub Actions ajoutée (`.github/workflows/ci.yml` : `pytest` sur Python 3.12, fixtures synthétiques sans dataset MVTec) ; incohérences documentaires corrigées : noms de tests et chemins dans `ARCHITECTURE.md`, effectif historique M1 (60 tests à la clôture, 78 aujourd'hui), mention CI dans `README.md` / `REPRODUCIBILITY.md` | workflow CI ; 78 tests verts localement |
| 2026-12-24 | Extension R1 (robustesse) : générateur `data.synthetic.robustness`, manifeste `synth-bottle-robust-v1` (476 images, 294 masques, 770 fichiers), config `configs/robust/r1_config.yaml`, runner `evaluation.run_robust` et tests `test_robustness.py` présents ; protocole documenté (`docs/ROBUSTNESS_PROTOCOL.md`, `specs/EXPERIMENT_PLAN.md` §14) ; **aucun run R1 exécuté** → statut `in_progress`, non mesuré ; suite complète 84 tests verts | `pytest` (84 passed) ; `docs/ROBUSTNESS_PROTOCOL.md` |
| 2026-12-24 | Audit de cohérence R1 : block bootstrap par image source (14 bases) implémenté dans `evaluation.run_robust` et testé ; exception `final` R1 explicitée (`specs/EXPERIMENT_PLAN.md` §11, `docs/REPRODUCIBILITY.md` §4) ; mentions CI corrigées (workflow configuré, non exécuté tant que non poussé) ; précisions `tau_N3` sur `normal_val` propre et non-comparabilité du pixel M1 R1 ; suite 85 tests verts localement | `pytest` (85 passed) ; `docs/ROBUSTNESS_PROTOCOL.md` |

## 7. Règle d'honnêteté

Une case vide n'est pas un zéro. Un module non commencé n'est pas un échec caché :
c'est un état déclaré. La soutenance présente l'état réel, pas l'ambition.
