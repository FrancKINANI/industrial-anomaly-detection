# Registre des expériences

**Version :** 1.7 · **Statut :** M1 : 6 runs `exploratory` + 3 runs `final` (L2) ; M2 : 1 run `validation` (E2) + 4 runs `final` (E1/E3/E4/E5) ; R1 : 4 runs `final` v1.0 (archive) + 4 runs `final` R1.1 (calibration disjointe, référence) ; gels enregistrés avant évaluation
**Rôle :** registre léger, lisible par un humain, de toutes les expériences. La source
de vérité détaillée reste `outputs/runs/<module>/<run_id>/` ; ce fichier en est
l'index. Ce registre est versionné ; les copies minimales des runs cités sont
versionnées dans `results/{M1,M2,R1,R1_1}/<run_id>/`, les dossiers complets restant
dans `outputs/` (ignoré). Voir §3.1.

---

## 1. Règles

1. **Une ligne par run**, dès qu'un run produit des métriques ou une figure.
2. `run_id` est unique et ne change jamais : `<module>-<AAAAMMJJ>-<hash_court_config>`.
3. Une ligne de résultat n'est **jamais modifiée** : on ajoute une ligne pour un
   nouveau run. Une correction se fait par un run `reproduction` et une note.
4. La colonne `classe` utilise exactement : `exploratory`, `validation`, `final`,
   `reproduction`.
5. La colonne `conclusion` dit ce que le run autorise à conclure, pas ce qu'on espère.
6. Un run `exploratory` n'est jamais cité comme résultat dans le rapport.
7. Les paramètres numériques vivent dans la config du run, pas dans ce tableau.

## 2. Colonnes

| Colonne | Contenu |
|---|---|
| `run_id` | identifiant unique |
| `date` | date UTC de fin de run |
| `module` | M1–M5 |
| `classe` | `exploratory` / `validation` / `final` / `reproduction` |
| `méthode` | nom exact, y compris `PatchCore-lite` |
| `dataset_id` | identifiant du registre de données |
| `seed` | seed effectif |
| `config_hash` | hash court de la config |
| `métrique principale` | valeur + unité + effectif, pas un adjectif |
| `conclusion` | ce que le run établit, dans sa limite |
| `statut` | `ok`, `partial`, `failed` |

## 3. Tableau

| run_id | date | module | classe | méthode | dataset_id | seed | config_hash | métrique principale | conclusion | statut |
|---|---|---|---|---|---|---|---|---|---|---|
| `M1-20261214-b74e4576` | 2026-12-14 | M1 | `exploratory` | HOG+LBP + OC-SVM, nu=0,1 | `mvtec-bottle-v1` | 20260110 | `b74e4576` | score image validation : moyenne 1,881, Q0,95 = 4,259 (n = 42 normales) | distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-595447c6` | 2026-12-14 | M1 | `exploratory` | HOG+LBP + OC-SVM, nu=0,05 | `mvtec-bottle-v1` | 20260110 | `595447c6` | score image validation : moyenne 0,589, Q0,95 = 1,674 (n = 42) | distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-8cd03da9` | 2026-12-14 | M1 | `exploratory` | HOG seul + OC-SVM, nu=0,1 | `mvtec-bottle-v1` | 20260110 | `8cd03da9` | score image validation : moyenne 1,577, Q0,95 = 3,402 (n = 42) | ablation : distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-18398413` | 2026-12-14 | M1 | `exploratory` | LBP seul + OC-SVM, nu=0,1 | `mvtec-bottle-v1` | 20260110 | `18398413` | score image validation : moyenne 5,508, Q0,95 = 13,726 (n = 42) | ablation : distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-e58eca85` | 2026-12-14 | M1 | `exploratory` | ResNet18 gelé + banque 1-NN (20 000 patches) | `mvtec-bottle-v1` | 20260110 | `e58eca85` | score image validation : moyenne 0,0505, Q0,95 = 0,0815 (n = 42) | distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-32c8f3cf` | 2026-12-14 | M1 | `exploratory` | PatchCore-lite (ResNet18), coreset 1 % = 1 710 patchs | `mvtec-bottle-v1` | 20260110 | `32c8f3cf` | score image validation : moyenne 0,0586, Q0,95 = 0,0686 (n = 42) | distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-3108dfa4` | 2026-12-14 | M1 | `final` | HOG+LBP + OC-SVM, nu=0,1, gel `23603f59` | `mvtec-bottle-v1` | 20260110 | `3108dfa4` | AUROC image 0,940 [0,872–0,984] ; AP 0,980 ; rappel 49/63 au seuil ; pixel AUROC 0,753, Dice 0,184 | features locales suffisantes pour classer, insuffisantes pour localiser ; 14 défauts manqués (8 `contamination`, 6 `broken_small`) | `ok` |
| `M1-20261214-b7b25d6d` | 2026-12-14 | M1 | `final` | ResNet18 gelé + 1-NN, gel `23603f59` | `mvtec-bottle-v1` | 20260110 | `b7b25d6d` | AUROC image 1,000 ; AP 1,000 ; rappel 63/63 ; 1 fausse alerte ; pixel AUROC 0,980, Dice 0,399 | séparation image quasi parfaite sur `bottle` ; localisation grossière (grille 32×32 interpolée) | `ok` |
| `M1-20261214-8a553e63` | 2026-12-14 | M1 | `final` | PatchCore-lite (ResNet18), coreset 1 %, gel `23603f59` | `mvtec-bottle-v1` | 20260110 | `8a553e63` | AUROC image 1,000 ; AP 1,000 ; rappel 63/63 ; 2 fausses alertes ; pixel AUROC 0,979, Dice 0,379 | non distinguable de la banque complète (Spearman 0,992) ; gain mesuré = latence 231 ms vs 572 ms | `ok` |
| `M2-20261224-c4d0360b` | 2026-12-24 | M2 | `validation` | SLIC + RAG + fusion, courbe λ (42 normales) | `mvtec-bottle-m2-v1` | 20260111 | `c4d0360b` | N2 médian 23,0 régions (moyenne 23,10) ; compactness N2 0,1280 ; stabilité IoU m=9 0,4217 (aire-pondérée 0,6090) ; λ_ref 6,0718 | courbe N(λ) et stabilité sur normales seulement, aucun masque lu ; fixe λ_ref gelé | `ok` |
| `M2-20261224-506cea49` | 2026-12-24 | M2 | `final` | SLIC + RAG + fusion (λ_ref 6,0718), GT géométrique, gel `a1657a53` | `synth-seg-geom-v1` | 20260113 | `506cea49` | ASA N1/N2 0,9999 ; UE 0,0011 ; compactness N1 0,4362 / N2 0,4345 ; 100 images synthétiques | qualité de segmentation sur GT géométrique synthétique uniquement ; aucune conclusion sur MVTec réel | `ok` |
| `M2-20261224-f8c86967` | 2026-12-24 | M2 | `final` | SLIC/RAG/fusion + score de région 18 features k=5, gel `a1657a53` | `mvtec-bottle-m2-v1` | 20260111 / 20260112 | `f8c86967` | 126 défauts synthétiques : AUROC pixel N1 0,9326 vs N2 0,7852 ; AP 0,3785 vs 0,3115 ; N2 propositions précision 0,0546, rappel 0,1032 (13/126) | la fusion dégrade la localisation (ΔAUROC par image −0,2520) ; défauts synthétiques seulement ; τ_N3 calibré avant ouverture des masques | `ok` |
| `M2-20261224-e901076c` | 2026-12-24 | M2 | `final` | Ablation K-Means LAB, K=4/8/16/32, gel `a1657a53` | `mvtec-bottle-m2-v1` | 20260121 | `e901076c` | K=4→32 : ΔE76 moyen 16,76→13,09 ; contraste perdu 12,85→9,10 (126 défauts synthétiques) | ablation de quantification, jamais entrée du détecteur ; perte de contraste mesurée | `ok` |
| `M2-20261224-418ea56e` | 2026-12-24 | M2 | `final` | SLIC + RAG + fusion, coût single-thread, gel `a1657a53` | `mvtec-bottle-m2-v1` | 20260111 | `418ea56e` | 42 normales : médianes SLIC 1490,1 ms, RAG 75,8 ms, coupe 37,5 ms, total 1605,1 ms (p95 1654,4) | coût mesuré sur 4 vCPU, faisabilité seulement | `ok` |
| `R1-20261224-29575262` | 2026-12-24 | R1 | `final` | HOG+LBP + OC-SVM (`hog-lbp`), banques propre/augmentée, 3 traitements | `synth-bottle-robust-v1` | 20260131 | `29575262` | AUROC image (aucun traitement) 0,4388–0,6207 banque propre / 0,3895–0,6224 augmentée (14 normales + 42 défauts × 7 conditions) | diagnostic synthétique : sensibilité élevée aux perturbations ; gain de la banque augmentée non uniforme ; test M1 scellé non ouvert | `ok` |
| `R1-20261224-cf374330` | 2026-12-24 | R1 | `final` | ResNet18 gelé + 1-NN (`resnet-nn`), banques propre/augmentée, 3 traitements | `synth-bottle-robust-v1` | 20260131 | `cf374330` | AUROC image (aucun traitement) 0,5867–0,7832 banque propre / 0,7415–0,8070 augmentée (14 normales + 42 défauts × 7 conditions) | diagnostic synthétique : gains `uneven_light` +0,1480 et `combined` +0,1973 avec la banque augmentée ; test M1 scellé non ouvert | `ok` |
| `R1-20261224-64a73f6e` | 2026-12-24 | R1 | `final` | PatchCore-lite (`patchcore-lite`), banques propre/augmentée, 3 traitements | `synth-bottle-robust-v1` | 20260131 | `64a73f6e` | AUROC image (aucun traitement) 0,5952–0,8214 banque propre / 0,7389–0,8231 augmentée (14 normales + 42 défauts × 7 conditions) | diagnostic synthétique : gain `combined` +0,2143, léger recul `gaussian_noise` −0,0221 ; test M1 scellé non ouvert | `ok` |
| `R1-20261224-b674f3f0` | 2026-12-24 | R1 | `final` | M2 score de région (`m2_region_score`), banques propre/augmentée, gel `a1657a53` | `synth-bottle-robust-v1` | 20260131 | `b674f3f0` | N2 pixel AUROC 0,5118–0,7924 banque propre / 0,6025–0,7895 augmentée ; propositions N3 précision max 0,0575, rappel max 0,1190 (42 défauts/condition) | N1 > N2 dans 12/14 couples condition × banque ; propositions N3 très faibles ; défauts synthétiques seulement | `ok` |
| `R1-20261225-c8f0ba61` | 2026-12-25 | R1 | `final` | HOG+LBP + OC-SVM (`hog-lbp`), R1.1 calibration disjointe, banques propre/augmentée, 3 traitements | `synth-bottle-robust-v1.1` | 20260131 | `c8f0ba61` | AUROC image (aucun traitement) 0,4388–0,6207 banque propre / 0,3895–0,6224 augmentée (identique à v1.0 ; 14 normales + 42 défauts × 7 conditions) | R1.1 : mêmes images, calibration M2 sur 28 bases disjointes ; M1 sans `tau_N3` ; test M1 scellé non ouvert | `ok` |
| `R1-20261225-151832fc` | 2026-12-25 | R1 | `final` | ResNet18 gelé + 1-NN (`resnet-nn`), R1.1 calibration disjointe, banques propre/augmentée, 3 traitements | `synth-bottle-robust-v1.1` | 20260131 | `151832fc` | AUROC image (aucun traitement) 0,5867–0,7832 banque propre / 0,7415–0,8070 augmentée (identique à v1.0 ; 14 normales + 42 défauts × 7 conditions) | R1.1 : mêmes images, calibration M2 sur 28 bases disjointes ; M1 sans `tau_N3` ; test M1 scellé non ouvert | `ok` |
| `R1-20261225-d5a62111` | 2026-12-25 | R1 | `final` | PatchCore-lite (`patchcore-lite`), R1.1 calibration disjointe, banques propre/augmentée, 3 traitements | `synth-bottle-robust-v1.1` | 20260131 | `d5a62111` | AUROC image (aucun traitement) 0,5952–0,8214 banque propre / 0,7389–0,8231 augmentée (identique à v1.0 ; 14 normales + 42 défauts × 7 conditions) | R1.1 : mêmes images, calibration M2 sur 28 bases disjointes ; M1 sans `tau_N3` ; test M1 scellé non ouvert | `ok` |
| `R1-20261225-1824b6f0` | 2026-12-25 | R1 | `final` | M2 score de région (`m2_region_score`), R1.1 calibration disjointe 28 images, gel `a1657a53` | `synth-bottle-robust-v1.1` | 20260131 | `1824b6f0` | `tau_N3` 1,115582 (propre) / 1,034893 (augmentée) sur 647 régions de 28 images ; N2 pixel AUROC 0,5118–0,7924 / 0,6025–0,7895 ; propositions N3 précision max 0,0429, rappel max 0,1190 | seuil disjoint de l'évaluation ; AUROC/AP inchangés vs v1.0 ; N3 restent très faibles et alertes normales élevées (0,929 `clean` propre) ; défauts synthétiques seulement | `ok` |

### 3.1 Registre et disponibilité des preuves

Une ligne de ce tableau est une **déclaration versionnée** : `run_id`, hash court de
config, métrique principale, conclusion. La **preuve minimale** de chaque run cité
(`config.yaml`, `metadata.json`, `metrics.json`, `per_item.csv`, `summary.md`,
`log.txt`, `figures/`) est versionnée dans `results/{M1,M2,R1,R1_1}/<run_id>/` ;
`results/SHA256SUMS` en vérifie l'intégrité. Les dossiers complets restent sous
`outputs/runs/<module>/<run_id>/` (ignoré par Git) et se régénèrent par les
commandes des documents de résultats.

| Élément | Versionné dans Git | Présent localement (sortie de run) | Régénérable par |
|---|---|---|---|
| ligne du registre (ce fichier) | oui | — | — |
| `results/{M1,M2,R1,R1_1}/<run_id>/` (copie minimale des runs cités : 9 M1, 5 M2, 4 R1 v1.0 + 4 R1.1) | **oui** | oui | commandes de `M1_RESULTS.md` §9, `M2_RESULTS.md` §8, `ROBUSTNESS_RESULTS.md` §9 et `ROBUSTNESS_RESULTS_R1_1.md` §7 |
| `results/reproducibility/` (`requirements.lock`, versions propres, sorties pytest, `ci-runs.md`) | **oui** | oui | `pytest`, `uv pip freeze`, `gh run view` (voir `results/reproducibility/README.md`) |
| `configs/`, `configs/det/m1_freeze.json` + `.sha256`, `configs/seg/m2_freeze.json` + `.sha256`, `configs/robust/r1_config.yaml` (archive) et `r1_1_config.yaml` | oui | — | — |
| `docs/M1_RESULTS.md` (tableaux, analyse d'erreurs) | oui | — | — |
| `docs/M2_RESULTS.md` (tableaux E1–E5, limites, commandes) | oui | — | — |
| `docs/ROBUSTNESS_RESULTS.md` (tableaux R1 v1.0, limites, diversité) et `ROBUSTNESS_RESULTS_R1_1.md` (R1.1, référence) | oui | — | — |
| `outputs/runs/M1/<run_id>/`, `outputs/runs/M2/<run_id>/`, `outputs/runs/R1/<run_id>/` (dossiers complets) | **non** (`outputs/` est ignoré) | oui, sur la machine de l'auteur | commandes des documents de résultats |
| figures d'overlays citées dans `M1_RESULTS.md` §5 | **oui** (copie dans `results/M1/`) | oui, sous `outputs/runs/M1/<run_id>/figures/` | `python -m evaluation.sealed_eval` |
| figures M2 citées dans `M2_RESULTS.md` | **oui** (copie dans `results/M2/`) | oui, sous `outputs/runs/M2/<run_id>/figures/` et `outputs/figures_m2/<run_id>/` | `python -m seg.run_m2 --experiment e1` à `e5` |
| figures R1 citées dans `ROBUSTNESS_RESULTS.md` | **oui** (copie dans `results/R1/`) | oui, sous `outputs/runs/R1/<run_id>/figures/` | `python -m evaluation.run_robust --method ...` (commit `9161b31` pour v1.0) |
| figures R1.1 citées dans `ROBUSTNESS_RESULTS_R1_1.md` | **oui** (copie dans `results/R1_1/`) | oui, sous `outputs/runs/R1/<run_id>/figures/` | `python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method ...` |

Conséquence : un chiffre cité dans la documentation est traçable par `run_id` vers
un `metrics.json` et un `per_item.csv` versionnés dans `results/`, régénérables par
les commandes documentées. Les tests logiciels (`pytest`, 87 tests) et les runs CI
sont conservés dans `results/reproducibility/` ; ils valident le comportement du
code, pas les performances ML (voir `docs/EVALUATION.md` §11).

## 4. Exemple de ligne (fictive, à ne pas citer)

> `M1-20260120-a1b2c3d4` · 2026-01-20 · M1 · `validation` · HOG/LBP + OC-SVM ·
> `mvtec-bottle-v1` · 20260110 · `a1b2c3d4` · AUROC image = 0,00 (n = 42 normales,
> validation) · « la configuration A produit des scores séparables sur la validation
> normale ; aucun résultat de test » · `ok`

Cet exemple est **inventé** et ne doit jamais apparaître comme un résultat.

## 5. Liens

- `docs/STATUS.md` — état par module.
- `docs/REPRODUCIBILITY.md` — contenu obligatoire d'un run.
- `docs/EVALUATION.md` — conventions de métriques et de seuils.
- `specs/EXPERIMENT_PLAN.md` — protocoles et classes d'expériences.
