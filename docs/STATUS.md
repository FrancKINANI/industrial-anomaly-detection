# État réel du projet

**Dernière mise à jour :** 2026-12-25
**Version documentaire :** 3.3
**Statut global :** **M1 et M2 terminés. M1 : trois méthodes évaluées une fois sur le
test scellé, seuils gelés avant lecture, erreurs analysées. M2 : SLIC/RAG/fusion,
score de région et ablation K-Means mesurés sur données synthétiques. R1 : banc de
robustesse synthétique exécuté en v1.0 (archive) puis corrigé en R1.1 (4 runs
`final` R1.1, calibration `tau_N3` sur 28 images disjointes des 14 bases
d'évaluation, banques propre/augmentée, IC par bloc indicatifs).** M3–M5 restent
`not_started` ; M3 ne commence qu'après l'analyse de M2 et R1, désormais disponible.
Les résultats et leurs limites sont dans [M1_RESULTS.md](M1_RESULTS.md),
[M2_RESULTS.md](M2_RESULTS.md), [ROBUSTNESS_RESULTS.md](ROBUSTNESS_RESULTS.md)
(R1 v1.0, archive) et [ROBUSTNESS_RESULTS_R1_1.md](ROBUSTNESS_RESULTS_R1_1.md)
(R1.1, référence). La suite de tests (87 tests) est verte localement (36,33 s) et en
CI GitHub Actions ; les preuves des runs cités (9 M1, 5 M2, 4 R1, 4 R1.1) sont
copiées dans `results/`.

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
| **M1 — DET** | 3 méthodes, image/pixel, test scellé | `completed` (réserve §7 de `M1_RESULTS.md`) | 6 `exploratory` + 3 `final` | 60 tests à la clôture M1 (87 aujourd'hui, suite complète) ; seuils gelés (`23603f59…`) ; L2 mesuré (AUROC image 0,940 / 1,000 / 1,000), analyse d'erreurs, démo hors ligne | résultats par catégorie, IC pixel, mémoire dans les runs finaux |
| **M2 — SEG** | SLIC/RAG/fusion, score de région, GT synthétique | `completed` | 1 `validation` (E2) + 4 `final` (E1, E3, E4, E5) | 87 tests verts (suite complète) ; gel λ `a1657a53…` ; E1 GT géométrique, E2 courbe $N(\lambda)$/stabilité, E3 défauts synthétiques et perte par fusion, E4 ablation K-Means, E5 coût ; figures et limites dans `M2_RESULTS.md` | aucune GT objet/part sur MVTec réel : localisation mesurée sur défauts synthétiques seulement |
| **R1 — ROBUSTESSE** | perturbations photométriques/flou, banques propre/augmentée, M1 + score de région M2 | `completed` (périmètre `synthetic_dataset`, 14 bases) | 4 `final` R1 v1.0 (archive) + 4 `final` R1.1 (référence) | `results/R1_1/` (référence) et `results/R1/` (archive) ; `ROBUSTNESS_RESULTS_R1_1.md` ; `git_dirty: false` ; 476 images / 294 masques / 770 PNG ; 28 `calibration_bases` disjointes en R1.1 ; block bootstrap par base ; limites écrites | 14 bases seulement, IC indicatifs, pas de position/rotation/zoom/reflets/compression, 84 copies augmentées non indépendantes ; alertes/propositions N3 v1.0 entachées du chevauchement ; aucune validation industrielle |
| **M3 — OCR** | templates, morphologie, 1-NN | `not_started` | aucun | aucune | tout |
| **M4 — VID** | 3 fonds, LK, MeanShift | `not_started` | aucun | aucune | tout |
| **M5 — 3D** | SGBM, SfM, lumière structurée, ToF | `not_started` | aucun | aucune | tout |

**M1 est clos** (avec sa réserve de protocole déclarée), **M2 est clos** dans son
périmètre déclaré, et **R1 est clos** dans son périmètre synthétique déclaré : les
métriques M2 sont mesurées sur des données synthétiques, jamais sur les défauts
MVTec ni sur le test M1 ; R1 porte sur 14 bases sources et des perturbations
photométriques/flou. La condition d'entrée de M3 (analyse de M2 et R1) est remplie,
mais **M3 n'a pas démarré** : il reste `not_started` et sera le prochain travail si
le temps le permet.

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
| structure des runs | `docs/REPRODUCIBILITY.md` | oui | oui (`shared/run.py`) | oui (9 runs M1, 5 runs M2, 4 runs R1, 4 runs R1.1 ; copies versionnées dans `results/`) |
| intégration continue | `.github/workflows/ci.yml` | oui | oui (workflow CI) | `pytest` sur fixtures, sans dataset MVTec ; 87 tests verts localement ; CI verte sur le commit R1.1 `6c0d890` (run `51855193046`, 2026-12-25, 77 s) et sur `7a97009` (run `51676348017`, 58 s) |
| R1 — robustesse (perturbations + banque augmentée) | `specs/EXPERIMENT_PLAN.md` §14, `docs/ROBUSTNESS_PROTOCOL.md` | oui | oui (générateur, manifestes v1.0/v1.1, runner, 9 tests) | **oui** : 4 runs `final` R1 v1.0 (archive, `results/R1/`) et 4 runs `final` R1.1 (`results/R1_1/`, calibration disjointe) ; résultats et limites dans `ROBUSTNESS_RESULTS.md` et `ROBUSTNESS_RESULTS_R1_1.md` |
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

- La CI n'exécute ni les runs M1/M2/R1 ni la génération de données : le dataset MVTec
  n'est pas dans le dépôt. Elle valide la suite `pytest` sur fixtures synthétiques ;
  une CI verte ne prouve pas la régénération ni la robustesse des résultats
  scientifiques. Les tests logiciels et les expériences ML sont distingués dans
  `docs/EVALUATION.md` §11.
- R1 mesure une robustesse **synthétique limitée** : 4 runs R1.1 de référence sur
  `synth-bottle-robust-v1.1` (14 bases sources, perturbations photométriques/flou,
  banque propre 167 vs augmentée 251 images ; 28 images de calibration disjointes
  des 14 bases d'évaluation) et 4 runs R1 v1.0 archivés sur
  `synth-bottle-robust-v1` (calibration `tau_N3` sur 42 `normal_val` dont les 14
  bases d'évaluation : réserve sur les alertes/propositions N3 v1.0, AUROC/AP
  valides). Les IC par bloc sont indicatifs et aucune robustesse industrielle n'est
  revendiquée. R1 ne lit jamais le test scellé M1 ni ses masques ; ses images
  d'évaluation sont des perturbations de 14 bases normales et de défauts synthétiques
  M2, pas un échantillon indépendant.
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
- **Conclusion déclarée :** le système n'est **pas prêt pour une utilisation
  industrielle réelle** à ce stade. Décision : geler M1 (ne pas refaire le test
  scellé), ne pas chercher immédiatement un dataset plus grand, analyser M2 et R1
  dans leurs limites synthétiques, puis décider d'une éventuelle acquisition de
  données réelles (R2) ; M3 reste `not_started`.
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
| 2026-12-24 | R1 exécuté depuis l'arbre propre `9161b31` : 4 runs `final` R1 (`hog-lbp`, `resnet-nn`, `patchcore-lite`, `m2`), `git_dirty: false` ; dataset 476 images / 294 masques / 770 PNG (411 352 745 octets) ; résultats et limites dans `ROBUSTNESS_RESULTS.md` | `results/R1/` ; `outputs/runs/R1/` ; `EXPERIMENT_TRACKER.md` |
| 2026-12-24 | Réconciliation documentaire (`ARCHITECTURE`, `ROADMAP`, `STATUS`, specs) : M1/M2/R1 statuts alignés, ordre M1 → M2 → R1 → M3 → M4/M5, M3 `not_started` après analyse M2/R1 ; preuves des runs cités versionnées dans `results/` ; dépendances épinglées et tests/CI conservés | `results/README.md`, `results/reproducibility/` ; 85 tests verts localement, en environnement propre et en CI |
| 2026-12-25 | R1.1 (correction chevauchement calibration/évaluation) : manifeste v1.1 avec 28 `calibration_bases` disjointes des 14 `eval_bases`, config `r1_1_config.yaml`, runner exigeant la calibration disjointe, générateur paramétré, 9 tests robustesse ; 87 tests verts | commit `7e64136` ; `data/manifests/synth-bottle-robust-v1.1.sha256.json` ; `pytest` (87 passed) |
| 2026-12-25 | R1.1 exécuté depuis l'arbre propre `7e64136` : 4 runs `final` (`hog-lbp` 2693,4 s ; `resnet-nn` 3079,3 s ; `patchcore-lite` 1972,1 s ; `m2` 1229,5 s), `git_dirty: false` ; `tau_N3` 1,115582/1,034893 sur 647 régions de 28 images ; AUROC/AP identiques à v1.0, alertes/propositions N3 recalculées (précision max 0,0429, rappel 0,1190) | `results/R1_1/` ; `docs/ROBUSTNESS_RESULTS_R1_1.md` ; `EXPERIMENT_TRACKER.md` |
| 2026-12-25 | Documentation R1.1 alignée (STATUS, ROADMAP, ARCHITECTURE, données, reproductibilité, specs, README, preuves) ; R1 v1.0 conservé avec réserve de chevauchement ; suite 87 tests et preuves `results/R1_1/` versionnées | `results/SHA256SUMS` ; `results/reproducibility/tests-local.txt` ; `pytest` (87 passed) ; CI `51855193046` (succès, 77 s) |

## 7. Règle d'honnêteté

Une case vide n'est pas un zéro. Un module non commencé n'est pas un échec caché :
c'est un état déclaré. La soutenance présente l'état réel, pas l'ambition.
