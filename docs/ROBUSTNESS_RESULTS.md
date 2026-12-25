# R1 — Résultats de robustesse (extension synthétique)

**Date :** 2026-12-24
**Statut :** `completed` dans le périmètre synthétique déclaré (réserves §6)
**Données :** `synth-bottle-robust-v1` (`synthetic_dataset`) — perturbations
photométriques et flou de 14 bases normales MVTec `real_dataset` (`train/good`) et de
défauts synthétiques M2 ; **476 images, 294 masques, 770 fichiers PNG,
411 352 745 octets** (~392 Mio ; 395 Mo sur disque), manifeste versionné de
356 670 octets (476 entrées, 770 fichiers).
**Configuration pré-déclarée :** `configs/robust/r1_config.yaml`
**Isolation :** aucun accès au test scellé M1 ni à ses masques
(`test_split_opened: false`, `m1_test_masks_opened: false`,
`m1_official_test_used: false`) ; aucune config ni métrique officielle M1/M2 modifiée.

> **Réserve R1 v1.0 et correction R1.1 (ajout 2026-12-25).** En R1 v1.0,
> `tau_N3` était calibré sur les 42 images `normal_val`, dont les 14 bases
> d'évaluation : les taux d'alerte et propositions N3 fondés sur `tau_N3` sont
> entachés de ce chevauchement. Les AUROC/AP, indépendants du seuil, restent
> valides dans le périmètre synthétique déclaré. Les chiffres ci-dessous sont
> conservés tels quels (archive v1.0) ; la référence corrigée est
> [ROBUSTNESS_RESULTS_R1_1.md](ROBUSTNESS_RESULTS_R1_1.md) (`results/R1_1/`,
> 28 images de calibration disjointes des 14 bases d'évaluation).

Ce document accompagne `docs/ROBUSTNESS_PROTOCOL.md` (protocole) et
`docs/EXPERIMENT_TRACKER.md` (registre). Chaque chiffre est issu d'un `metrics.json`
de run `final` R1 copié dans `results/R1/`.

---

## 1. Runs exécutés

| `run_id` | méthode | dataset | seed | git_commit | `git_dirty` | classe | isolation | `cost_seconds` |
|---|---|---|---|---|---|---|---|---|
| `R1-20261224-29575262` | HOG+LBP + OC-SVM (`hog-lbp`) | `synth-bottle-robust-v1` (`synthetic_dataset`) | 20260131 | `9161b317` | `false` | `final` | `test_split_opened: false` ; `m1_test_masks_opened: false` ; `m1_official_test_used: false` ; `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened: false` | 2737.8 s |
| `R1-20261224-cf374330` | ResNet18 gelé + 1-NN (`resnet-nn`) | `synth-bottle-robust-v1` (`synthetic_dataset`) | 20260131 | `9161b317` | `false` | `final` | `test_split_opened: false` ; `m1_test_masks_opened: false` ; `m1_official_test_used: false` ; `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened: false` | 2192.4 s |
| `R1-20261224-64a73f6e` | PatchCore-lite (`patchcore-lite`) | `synth-bottle-robust-v1` (`synthetic_dataset`) | 20260131 | `9161b317` | `false` | `final` | `test_split_opened: false` ; `m1_test_masks_opened: false` ; `m1_official_test_used: false` ; `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened: false` | 2365.5 s |
| `R1-20261224-b674f3f0` | M2 score de région (`m2_region_score`, commande `m2`) | `synth-bottle-robust-v1` (`synthetic_dataset`) | 20260131 | `9161b317` | `false` | `final` | `test_split_opened: false` ; `m1_test_masks_opened: false` ; `m1_official_test_used: false` ; `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened: true` | 1072.2 s |

- **Exécution :** les quatre runs ont été enchaînés séquentiellement le 2026-12-24 de 18:14:50 à 20:34:55 UTC depuis l'arbre Git propre `9161b31784d1a38fafcc9cab85fcc5bf37b7f66c` (`git_dirty: false` sur les quatre `metadata.json` ; `run_class: final`).
- **Même jeu :** `manifest_sha256` = `66f629092d9ee424bb86a02590ee93d17ba8bd126e6f2c40fa815355d1dcc844` pour les quatre runs ; `dataset_counts` = 476 images (`fit_augmented` 84, `eval_normal` 98, `eval_defect` 294), 294 masques, 770 fichiers ; 14 bases d'évaluation.
- **Dossiers complets :** `outputs/runs/R1/<run_id>/` (ignorés par Git) et copies minimales versionnées dans `results/R1/<run_id>/` : `config.yaml`, `metadata.json`, `metrics.json`, `per_item.csv`, `summary.md`, `log.txt`, `figures/` (2 figures par run).
- **`R1-20261224-29575262` — hog-lbp :** `created_utc` = `2026-12-24T19:00:35+00:00`, pic RSS 2863.4 MiB, figures `image_auroc_clean_vs_augmented.png, pixel_auroc_clean_vs_augmented.png` ; 2 404 dimensions HOG+LBP, grille 7×7, agrégation max.
- **`R1-20261224-cf374330` — resnet-nn :** `created_utc` = `2026-12-24T19:37:18+00:00`, pic RSS 3149.2 MiB, figures `image_auroc_clean_vs_augmented.png, pixel_auroc_clean_vs_augmented.png` ; banque de patchs plafonnée à 20000 patchs.
- **`R1-20261224-64a73f6e` — patchcore-lite :** `created_utc` = `2026-12-24T20:16:54+00:00`, pic RSS 2816.9 MiB, figures `image_auroc_clean_vs_augmented.png, pixel_auroc_clean_vs_augmented.png` ; coreset : 1710 patchs (banque propre) / 2570 (augmentée).
- **`R1-20261224-b674f3f0` — m2_region_score :** `created_utc` = `2026-12-24T20:34:53+00:00`, pic RSS 421.8 MiB, figures `N2_image_auroc_clean_vs_augmented.png, N2_pixel_auroc_clean_vs_augmented.png` ; `freeze_sha256` = `a1657a53` (`configs/seg/m2_freeze.json`, `lambda_ref` = 6.0718362638) ; banques N1/N2 : propre 40688/3999 régions, augmentée 56679/5109 régions ; `tau_N3` recalibré sur 970 régions normales propres : 1.171326 (propre), 1.091681 (augmentée).

### 1.1 Temps d'exécution

Les temps sont ceux enregistrés par le runner dans chaque `log.txt`
(`fit on ... in ... s`, `done <méthode> R1 in ... s`) et dans `metrics.json`
(`cost_seconds` pour le run complet) ; ils portent sur la machine locale de l'auteur
(4 vCPU, sans GPU, CPU-only, les quatre runs ont été enchaînés séquentiellement). Ce sont des temps **mesurés à la seconde** dans cet environnement, pas
des garanties de latence industrielle.

| `run_id` | méthode | fit banque `clean` | fit banque `augmented` | total `cost_seconds` | scoring / reste |
|---|---|---|---|---|---|
| `R1-20261224-29575262` | hog-lbp | 126.9 s (167 images) | 270.5 s (251 images) | 2737.8 s | 2340.4 s (dérivé) |
| `R1-20261224-cf374330` | resnet-nn | 20.6 s (167 images) | 22.8 s (251 images) | 2192.4 s | 2149.0 s (dérivé) |
| `R1-20261224-64a73f6e` | patchcore-lite | 261.3 s (167 images) | 462.8 s (251 images) | 2365.5 s | 1641.5 s (dérivé) |
| `R1-20261224-b674f3f0` | `m2_region_score` | extraction des features de fit 167 + 84 images : 313.8 s (non séparée par banque) | banques construites après extraction (N1 40 688/56 679 ; N2 3 999/5 109 régions) ; `tau_N3` calibré sur 970 régions | 1072.2 s | 758.4 s (dérivé, banques + calibration + scoring) |

Somme des `cost_seconds` : 8367.9 s ; enchaînement séquentiel observé (`run_all.log`) : 18:14:50 → 20:34:55 UTC = 8 405 s (2 h 20 min 05 s), incluant les lancements successifs. Le « scoring / reste » des méthodes M1 est obtenu par soustraction (`cost_seconds` − fit propre − fit augmentée) et peut inclure des surcoûts non chronométrés séparément (chargement, calcul des cartes, bootstrap). Pour M2, le log ne sépare que l'extraction des features de fit (313.8 s) ; le reste (construction des banques, calibration `tau_N3`, scoring) n'est pas ventilé. Le pic RSS est de 2 863.4 MiB (hog-lbp), 3 149.2 MiB (resnet-nn), 2 816.9 MiB (patchcore-lite) et 421.8 MiB (m2). Contexte : machine locale 4 vCPU, CPU-only (aucun GPU), Python 3.12.14, torch 2.9.1+cpu ; les temps sont ceux de cette machine, pas une promesse de latence industrielle.

## 2. Rappel du dispositif

- **Banques :** `clean` = 167 images `fit` MVTec ; `augmented` = 167 + 84 copies
  perturbées = 251 images. Les 84 copies viennent de 84 sources `fit` distinctes
  (une copie par source, 14 par perturbation sur 6 perturbations).
- **Évaluation :** 14 bases sources (`normal_val` M2) × 7 conditions = 98 normales
  d'évaluation ; 14 bases × 3 défauts synthétiques × 7 conditions = 294 défauts
  d'évaluation avec masques exacts. Les perturbations sont photométriques/flou, donc
  les masques ne sont pas transformés.
- **Conditions :** `clean`, `dark`, `uneven_light`, `low_contrast`,
  `gaussian_noise`, `blur`, `combined`.
- **Traitements test-time M1 :** `none`, `illum_norm` (normalisation d'illumination
  LAB), `median3` (médian 3×3). **M2 :** `raw`, `feature_illum_norm`.
- **Bootstrap :** block bootstrap par image source (14 bases rééchantillonnées avec
  remise, les 4 images d'une base restant ensemble), uniquement pour l'AUROC image
  brut. Les IC sont donc indicatifs et larges.
- **Pixel M1 R1 :** AUROC/AP poolés sur les 42 images défectueuses seulement (sans
  les 14 normales), donc non comparables à l'AUROC pixel M1 officiel.
- **M2 :** `lambda_ref` reste gelé (`configs/seg/m2_freeze.json`) ; `tau_N3` est
  recalibré par régime sur les 42 `normal_val` propres avant ouverture des masques
  synthétiques.

## 3. Résultats M1 — banque propre vs banque augmentée

Rappel : ces chiffres sont ceux du **diagnostic R1 synthétique**, pas du test officiel M1. L'AUROC/AP pixel est poolé sur les **42 images défectueuses** de chaque condition (sans les 14 normales), donc non comparable aux valeurs pixel du rapport M1 officiel. L'AUROC image est calculé sur 14 normales + 42 défauts par condition ; les IC sont des IC bootstrap par bloc de 14 bases (indicatifs, larges). Le tableau principal utilise le traitement `none` ; les tableaux suivants ventilent les trois traitements déclarés (`none`, `illum_norm`, `median3`).

### 3.1 HOG+LBP + OC-SVM (`hog-lbp`) — `R1-20261224-29575262`

| condition | clean AUROC [IC95] | aug AUROC [IC95] | delta | clean AP | aug AP | clean px AUROC | aug px AUROC | clean px AP | aug px AP |
|---|---|---|---|---|---|---|---|---|---|
| `clean` | 0.5842 [0.5178, 0.6412] | 0.6003 [0.5357, 0.6726] | +0.0162 | 0.8287 | 0.8327 | 0.7432 | 0.6966 | 0.0331 | 0.0175 |
| `dark` | 0.6003 [0.5255, 0.6735] | 0.5876 [0.5230, 0.6531] | -0.0128 | 0.8295 | 0.8253 | 0.8036 | 0.7608 | 0.0161 | 0.0163 |
| `uneven_light` | 0.4906 [0.4694, 0.5000] | 0.4966 [0.4592, 0.5272] | +0.0060 | 0.7404 | 0.7518 | 0.5059 | 0.4931 | 0.0023 | 0.0023 |
| `low_contrast` | 0.5672 [0.4991, 0.6437] | 0.5808 [0.5119, 0.6582] | +0.0136 | 0.7702 | 0.7872 | 0.7809 | 0.7465 | 0.0063 | 0.0060 |
| `gaussian_noise` | 0.4388 [0.3027, 0.5748] | 0.3895 [0.2687, 0.5051] | -0.0493 | 0.7629 | 0.7330 | 0.4528 | 0.4852 | 0.0027 | 0.0023 |
| `blur` | 0.6207 [0.5663, 0.6820] | 0.6224 [0.5612, 0.6828] | +0.0017 | 0.8439 | 0.8430 | 0.5934 | 0.5466 | 0.0170 | 0.0160 |
| `combined` | 0.5816 [0.4217, 0.7058] | 0.5238 [0.3707, 0.6633] | -0.0578 | 0.8507 | 0.7974 | 0.5140 | 0.5396 | 0.0028 | 0.0029 |

Traitements test-time M1 (AUROC image, sans IC ni AP dans ces tableaux) :

| condition | clean none | clean illum_norm | clean median3 | aug none | aug illum_norm | aug median3 |
|---|---|---|---|---|---|---|
| `clean` | 0.5842 | 0.5060 | 0.5995 | 0.6003 | 0.5672 | 0.6097 |
| `dark` | 0.6003 | 0.4983 | 0.6003 | 0.5876 | 0.4983 | 0.5910 |
| `uneven_light` | 0.4906 | 0.4881 | 0.4949 | 0.4966 | 0.5000 | 0.5077 |
| `low_contrast` | 0.5672 | 0.4864 | 0.5408 | 0.5808 | 0.4413 | 0.5595 |
| `gaussian_noise` | 0.4388 | 0.3622 | 0.3163 | 0.3895 | 0.3520 | 0.3095 |
| `blur` | 0.6207 | 0.5204 | 0.6148 | 0.6224 | 0.5085 | 0.6259 |
| `combined` | 0.5816 | 0.7449 | 0.5629 | 0.5238 | 0.7619 | 0.5170 |

Traitements test-time M1 (AUROC pixel) :

| condition | clean none | clean illum_norm | clean median3 | aug none | aug illum_norm | aug median3 |
|---|---|---|---|---|---|---|
| `clean` | 0.7432 | 0.5480 | 0.7486 | 0.6966 | 0.5342 | 0.6941 |
| `dark` | 0.8036 | 0.5264 | 0.7659 | 0.7608 | 0.5186 | 0.7391 |
| `uneven_light` | 0.5059 | 0.5020 | 0.5000 | 0.4931 | 0.4935 | 0.4834 |
| `low_contrast` | 0.7809 | 0.5526 | 0.7210 | 0.7465 | 0.5403 | 0.6977 |
| `gaussian_noise` | 0.4528 | 0.4847 | 0.4993 | 0.4852 | 0.5405 | 0.5283 |
| `blur` | 0.5934 | 0.4951 | 0.5940 | 0.5466 | 0.4903 | 0.5511 |
| `combined` | 0.5140 | 0.4472 | 0.5178 | 0.5396 | 0.4715 | 0.5187 |

### 3.2 ResNet18 gelé + 1-NN (`resnet-nn`) — `R1-20261224-cf374330`

| condition | clean AUROC [IC95] | aug AUROC [IC95] | delta | clean AP | aug AP | clean px AUROC | aug px AUROC | clean px AP | aug px AP |
|---|---|---|---|---|---|---|---|---|---|
| `clean` | 0.7832 [0.7023, 0.8691] | 0.7645 [0.6828, 0.8495] | -0.0187 | 0.9287 | 0.9219 | 0.9676 | 0.9646 | 0.2177 | 0.2187 |
| `dark` | 0.7219 [0.6233, 0.8317] | 0.7594 [0.6871, 0.8478] | +0.0374 | 0.9035 | 0.9192 | 0.8934 | 0.9605 | 0.1399 | 0.2203 |
| `uneven_light` | 0.6590 [0.5935, 0.7202] | 0.8070 [0.7202, 0.8724] | +0.1480 | 0.8707 | 0.9344 | 0.8352 | 0.9760 | 0.0564 | 0.2251 |
| `low_contrast` | 0.7500 [0.6564, 0.8520] | 0.7415 [0.6709, 0.8308] | -0.0085 | 0.9146 | 0.9076 | 0.9003 | 0.9413 | 0.1648 | 0.1915 |
| `gaussian_noise` | 0.7738 [0.6922, 0.8606] | 0.7789 [0.6734, 0.8724] | +0.0051 | 0.9234 | 0.9235 | 0.9460 | 0.9532 | 0.1783 | 0.1895 |
| `blur` | 0.7704 [0.6888, 0.8495] | 0.7653 [0.6854, 0.8512] | -0.0051 | 0.9242 | 0.9230 | 0.9681 | 0.9653 | 0.2302 | 0.2308 |
| `combined` | 0.5867 [0.4388, 0.7025] | 0.7840 [0.7194, 0.8793] | +0.1973 | 0.8475 | 0.9292 | 0.8711 | 0.9592 | 0.0948 | 0.2177 |

Traitements test-time M1 (AUROC image, sans IC ni AP dans ces tableaux) :

| condition | clean none | clean illum_norm | clean median3 | aug none | aug illum_norm | aug median3 |
|---|---|---|---|---|---|---|
| `clean` | 0.7832 | 0.6259 | 0.7517 | 0.7645 | 0.6250 | 0.7457 |
| `dark` | 0.7219 | 0.6071 | 0.7347 | 0.7594 | 0.6088 | 0.7423 |
| `uneven_light` | 0.6590 | 0.6207 | 0.6565 | 0.8070 | 0.6020 | 0.7747 |
| `low_contrast` | 0.7500 | 0.6250 | 0.7304 | 0.7415 | 0.6293 | 0.7296 |
| `gaussian_noise` | 0.7738 | 0.5255 | 0.7585 | 0.7789 | 0.5986 | 0.7942 |
| `blur` | 0.7704 | 0.6259 | 0.7704 | 0.7653 | 0.6412 | 0.7560 |
| `combined` | 0.5867 | 0.6105 | 0.5544 | 0.7840 | 0.6463 | 0.7602 |

Traitements test-time M1 (AUROC pixel) :

| condition | clean none | clean illum_norm | clean median3 | aug none | aug illum_norm | aug median3 |
|---|---|---|---|---|---|---|
| `clean` | 0.9676 | 0.7721 | 0.9675 | 0.9646 | 0.9064 | 0.9642 |
| `dark` | 0.8934 | 0.7259 | 0.8935 | 0.9605 | 0.8335 | 0.9597 |
| `uneven_light` | 0.8352 | 0.7423 | 0.8349 | 0.9760 | 0.8641 | 0.9756 |
| `low_contrast` | 0.9003 | 0.7561 | 0.8982 | 0.9413 | 0.8923 | 0.9411 |
| `gaussian_noise` | 0.9460 | 0.7416 | 0.9387 | 0.9532 | 0.8762 | 0.9488 |
| `blur` | 0.9681 | 0.7712 | 0.9678 | 0.9653 | 0.9058 | 0.9650 |
| `combined` | 0.8711 | 0.7224 | 0.8682 | 0.9592 | 0.8282 | 0.9578 |

### 3.3 PatchCore-lite (`patchcore-lite`) — `R1-20261224-64a73f6e`

| condition | clean AUROC [IC95] | aug AUROC [IC95] | delta | clean AP | aug AP | clean px AUROC | aug px AUROC | clean px AP | aug px AP |
|---|---|---|---|---|---|---|---|---|---|
| `clean` | 0.7976 [0.7415, 0.8614] | 0.8231 [0.7466, 0.9039] | +0.0255 | 0.9358 | 0.9443 | 0.9733 | 0.9644 | 0.2124 | 0.2117 |
| `dark` | 0.7117 [0.6641, 0.7764] | 0.7925 [0.7296, 0.8733] | +0.0808 | 0.8993 | 0.9314 | 0.8807 | 0.9663 | 0.1172 | 0.2192 |
| `uneven_light` | 0.6548 [0.6003, 0.7100] | 0.7900 [0.7159, 0.8725] | +0.1352 | 0.8695 | 0.9316 | 0.8219 | 0.9647 | 0.0463 | 0.2187 |
| `low_contrast` | 0.6981 [0.6377, 0.7696] | 0.7389 [0.6760, 0.8189] | +0.0408 | 0.8960 | 0.9122 | 0.8873 | 0.9583 | 0.1526 | 0.1972 |
| `gaussian_noise` | 0.8214 [0.7364, 0.9133] | 0.7993 [0.7296, 0.8759] | -0.0221 | 0.9346 | 0.9338 | 0.9485 | 0.9597 | 0.1731 | 0.1908 |
| `blur` | 0.7874 [0.7355, 0.8606] | 0.8197 [0.7517, 0.8844] | +0.0323 | 0.9326 | 0.9441 | 0.9719 | 0.9626 | 0.2228 | 0.2241 |
| `combined` | 0.5952 [0.4337, 0.7365] | 0.8095 [0.7160, 0.8878] | +0.2143 | 0.8458 | 0.9395 | 0.8556 | 0.9636 | 0.0825 | 0.2222 |

Traitements test-time M1 (AUROC image, sans IC ni AP dans ces tableaux) :

| condition | clean none | clean illum_norm | clean median3 | aug none | aug illum_norm | aug median3 |
|---|---|---|---|---|---|---|
| `clean` | 0.7976 | 0.6097 | 0.7840 | 0.8231 | 0.6250 | 0.7959 |
| `dark` | 0.7117 | 0.6054 | 0.7100 | 0.7925 | 0.6063 | 0.7704 |
| `uneven_light` | 0.6548 | 0.5969 | 0.6522 | 0.7900 | 0.6012 | 0.7500 |
| `low_contrast` | 0.6981 | 0.6122 | 0.7032 | 0.7389 | 0.6216 | 0.7449 |
| `gaussian_noise` | 0.8214 | 0.5646 | 0.7585 | 0.7993 | 0.6259 | 0.8350 |
| `blur` | 0.7874 | 0.6344 | 0.7874 | 0.8197 | 0.6446 | 0.8189 |
| `combined` | 0.5952 | 0.5170 | 0.5680 | 0.8095 | 0.6701 | 0.7908 |

Traitements test-time M1 (AUROC pixel) :

| condition | clean none | clean illum_norm | clean median3 | aug none | aug illum_norm | aug median3 |
|---|---|---|---|---|---|---|
| `clean` | 0.9733 | 0.7578 | 0.9722 | 0.9644 | 0.8963 | 0.9637 |
| `dark` | 0.8807 | 0.7114 | 0.8801 | 0.9663 | 0.8148 | 0.9657 |
| `uneven_light` | 0.8219 | 0.7286 | 0.8211 | 0.9647 | 0.8493 | 0.9643 |
| `low_contrast` | 0.8873 | 0.7408 | 0.8845 | 0.9583 | 0.8820 | 0.9567 |
| `gaussian_noise` | 0.9485 | 0.7290 | 0.9418 | 0.9597 | 0.8717 | 0.9542 |
| `blur` | 0.9719 | 0.7567 | 0.9714 | 0.9626 | 0.8939 | 0.9619 |
| `combined` | 0.8556 | 0.7087 | 0.8523 | 0.9636 | 0.8177 | 0.9635 |

## 4. Résultats M2 — score de région

Run `R1-20261224-b674f3f0` (`method` = `m2_region_score`, `freeze_sha256` = `a1657a53`) : 14 bases × (1 normale + 3 défauts synthétiques) par condition, masques synthétiques exacts. `tau_N3` est recalibré par régime sur les 970 régions normales propres (`clean` : 1.171326 ; `augmented` : 1.091681). Les métriques N2 ne remplacent pas les résultats officiels M2.

**N1/N2 — pixel et image diagnostic.** `N1` = score pixel direct ; `N2` = score de région fusionné. L'image diagnostic n'est pas la métrique officielle M2.

| condition | clean N1 px | clean N2 px | aug N1 px | aug N2 px | delta N2 | clean N2 img [IC95] | aug N2 img [IC95] | clean N2 AP | aug N2 AP |
|---|---|---|---|---|---|---|---|---|---|
| `clean` | 0.9349 | 0.7924 | 0.9360 | 0.7895 | -0.0028 | 0.6114 [0.5195, 0.7237] | 0.6224 [0.5298, 0.7134] | 0.3454 | 0.3604 |
| `dark` | 0.7993 | 0.5938 | 0.8983 | 0.6962 | +0.1024 | 0.5068 [0.3920, 0.5910] | 0.5476 [0.4226, 0.6608] | 0.1784 | 0.1999 |
| `uneven_light` | 0.8306 | 0.6552 | 0.9308 | 0.6187 | -0.0365 | 0.5561 [0.4617, 0.6505] | 0.5425 [0.4447, 0.6233] | 0.1797 | 0.2511 |
| `low_contrast` | 0.6956 | 0.5711 | 0.8812 | 0.6649 | +0.0938 | 0.4133 [0.3078, 0.5085] | 0.4736 [0.3435, 0.5859] | 0.0431 | 0.0649 |
| `gaussian_noise` | 0.6271 | 0.5717 | 0.5931 | 0.6036 | +0.0320 | 0.5935 [0.4524, 0.7517] | 0.4439 [0.3044, 0.5884] | 0.0371 | 0.0724 |
| `blur` | 0.7841 | 0.6903 | 0.9233 | 0.7179 | +0.0275 | 0.5604 [0.4303, 0.6896] | 0.6752 [0.6012, 0.7662] | 0.2056 | 0.3349 |
| `combined` | 0.4369 | 0.5118 | 0.8033 | 0.6025 | +0.0907 | 0.5578 [0.4133, 0.7143] | 0.4864 [0.3571, 0.6088] | 0.0735 | 0.0987 |

**AP pixel N1/N2 :**

| condition | clean N1 AP | aug N1 AP | clean N2 AP | aug N2 AP |
|---|---|---|---|---|
| `clean` | 0.4329 | 0.4173 | 0.3454 | 0.3604 |
| `dark` | 0.3730 | 0.4027 | 0.1784 | 0.1999 |
| `uneven_light` | 0.2058 | 0.4019 | 0.1797 | 0.2511 |
| `low_contrast` | 0.1027 | 0.3165 | 0.0431 | 0.0649 |
| `gaussian_noise` | 0.0721 | 0.0983 | 0.0371 | 0.0724 |
| `blur` | 0.2599 | 0.2938 | 0.2056 | 0.3349 |
| `combined` | 0.0844 | 0.1062 | 0.0735 | 0.0987 |

**Propositions N3 et alertes au seuil `tau_N3`** (42 défauts par condition ; précision/rappel des propositions N3, taux d'alerte normal/défaut) :

| condition | banque | alerte normale | alerte défaut | propositions N3 (précision) | propositions N3 (rappel) |
|---|---|---|---|---|---|
| `clean` | `clean` | 0.786 | 0.833 | 0.0505 | 0.1190 |
| `clean` | `augmented` | 0.714 | 0.857 | 0.0575 | 0.1190 |
| `dark` | `clean` | 1.000 | 1.000 | 0.0083 | 0.0714 |
| `dark` | `augmented` | 0.786 | 0.810 | 0.0448 | 0.0714 |
| `uneven_light` | `clean` | 1.000 | 1.000 | 0.0105 | 0.0714 |
| `uneven_light` | `augmented` | 1.000 | 1.000 | 0.0246 | 0.0714 |
| `low_contrast` | `clean` | 1.000 | 1.000 | 0.0088 | 0.0238 |
| `low_contrast` | `augmented` | 0.786 | 0.786 | 0.0222 | 0.0238 |
| `gaussian_noise` | `clean` | 1.000 | 1.000 | 0.0016 | 0.0238 |
| `gaussian_noise` | `augmented` | 0.714 | 0.619 | 0.0222 | 0.0238 |
| `blur` | `clean` | 1.000 | 1.000 | 0.0053 | 0.1190 |
| `blur` | `augmented` | 1.000 | 1.000 | 0.0108 | 0.1190 |
| `combined` | `clean` | 1.000 | 1.000 | 0.0017 | 0.0238 |
| `combined` | `augmented` | 0.714 | 0.619 | 0.0222 | 0.0238 |

**Traitement `feature_illum_norm` (N2)** :

| condition | clean N2 px | aug N2 px | clean img | aug img |
|---|---|---|---|---|
| `clean` | 0.7073 | 0.7244 | 0.5026 | 0.5961 |
| `dark` | 0.5949 | 0.6118 | 0.4838 | 0.5043 |
| `uneven_light` | 0.6154 | 0.6519 | 0.5587 | 0.5893 |
| `low_contrast` | 0.5319 | 0.5186 | 0.4983 | 0.4847 |
| `gaussian_noise` | 0.6000 | 0.4584 | 0.4779 | 0.5408 |
| `blur` | 0.6812 | 0.7241 | 0.5349 | 0.6743 |
| `combined` | 0.5384 | 0.5379 | 0.4303 | 0.4456 |

Lecture : les banques N1/N2 contiennent 40 688/3 999 régions (propre) et 56 679/5 109 régions (augmentée). Le score N2 reste inférieur au N1 dans 12 des 14 couples condition × banque ; exceptions : `combined`/banque propre (N1 0.4369 vs N2 0.5118) et `gaussian_noise`/banque augmentée (N1 0.5931 vs N2 0.6036). La banque augmentée améliore le N2 pixel dans 5 conditions sur 7 (delta de -0.0365 à +0.1024 ; reculs `clean` -0.0028 et `uneven_light` -0.0365). Les propositions N3 plafonnent à une précision de 0.0575 et un rappel de 0.1190 (au plus 5 défauts détectés sur 42) ; plusieurs conditions sont à 1.000/1.000 d'alerte sur les normales et les défauts (aucune discrimination). `feature_illum_norm` est majoritairement inférieur ou proche du brut, avec quelques exceptions ponctuelles (`gaussian_noise` et `combined` banque propre, `uneven_light` et `blur` banque augmentée).

## 5. Lecture d'ensemble

1. **M1 sous perturbation synthétique.** Avec le traitement `none`, l'AUROC image varie de 0.4388 à 0.6207 (hog-lbp), de 0.5867 à 0.7832 (resnet-nn) et de 0.5952 à 0.8214 (patchcore-lite) sur la banque propre. Aucune méthode n'est uniformément robuste aux sept conditions ; ces valeurs ne sont pas comparables au test scellé M1 (défauts synthétiques, 14 bases, protocole R1).
2. **Effet de la banque augmentée (84 copies perturbées).** Les deltas par condition sont hétérogènes : hog-lbp positif dans 4 conditions / négatif dans 3 (delta -0.0578 à +0.0162) ; resnet-nn positif dans 4 / négatif dans 3 (delta -0.0187 à +0.1973 ; gains `uneven_light` +0.1480 et `combined` +0.1973) ; patchcore-lite positif dans 6 / négatif dans 1 (delta -0.0221 à +0.2143 ; gain `combined` +0.2143, recul `gaussian_noise` -0.0221). Les IC par bloc se chevauchent largement : aucun écart n'est testé formellement.
3. **Traitements test-time M1.** `illum_norm` abaisse l'AUROC image dans la majorité des conditions ; seules exceptions notables : hog-lbp `combined` (0.5816 → 0.7449 banque propre ; 0.5238 → 0.7619 banque augmentée) et resnet-nn `combined` banque propre (0.5867 → 0.6105). `median3` reste souvent proche de `none` et ne corrige pas le bruit (ex. hog-lbp `gaussian_noise` 0.4388 → 0.3163). Aucun traitement n'est une amélioration générale.
4. **M2 sous perturbation synthétique.** Le score de région N2 reste sous le N1 dans 12 des 14 couples condition × banque (exceptions `combined`/propre et `gaussian_noise`/augmentée) ; la fusion ne restaure donc pas la localisation pixel N1. La banque augmentée améliore le N2 pixel dans 5 conditions sur 7 (deltas -0.0365 à +0.1024). Les propositions N3 sont très faibles (précision maximale 0.0575, rappel maximal 0.1190) et les alertes saturent à 1.000 des deux côtés dans plusieurs conditions.
5. **Portée.** R1 mesure une sensibilité à des perturbations photométriques et au flou sur 14 bases synthétiques ; il ne valide ni la robustesse industrielle, ni les variations géométriques, ni d'autres catégories/caméras (voir §6–8). Les tests logiciels (87 tests ; 85 au moment de R1 v1.0) sont séparés des expériences ML et ne valident pas ces métriques. Conclusion : le système n'est **pas prêt pour une utilisation industrielle réelle** à ce stade.

## 6. Limites et réserves

1. **Périmètre synthétique.** Les 392 images d'évaluation viennent de 14 bases
   sources ; ce ne sont pas 392 observations indépendantes. Les défauts sont
   synthétiques et les perturbations sont ajoutées par le générateur.
2. **IC par bloc indicatifs.** 14 bases seulement : les intervalles sont larges et
   ne permettent pas de conclure sur de petits écarts. Aucun IC n'est fourni pour
   les métriques pixel ni pour les traitements.
3. **Perturbations couvertes limitées.** Photométrie et flou uniquement : pas de
   position, rotation, zoom, cadrage, reflets spéculaires, compression JPEG,
   changement de caméra/résolution ou d'éclairage physique réel.
4. **Augmentation ≠ acquisition.** Les 84 copies perturbées sont des variantes de
   sources `fit` existantes, pas de nouveaux échantillons. Elles ne testent pas une
   distribution industrielle réelle et ne remplacent pas des acquisitions
   supplémentaires (R2).
5. **Traitements test-time déclarés.** `illum_norm`, `median3` et
   `feature_illum_norm` sont évalués dans R1 pour diagnostic ; ils ne modifient pas
   les résultats officiels M1/M2 gelés et ne doivent pas être présentés comme une
   amélioration rétroactive de M1/M2.
6. **Pas de stabilité multi-seeds** des runs R1 (même réserve que M2 E4).
7. **Aucune validation industrielle.** Pas de garantie de production, de temps réel,
   d'autre catégorie que `bottle`, ni de licence pour rediffuser les images MVTec.

## 7. Diversité des données : ce qui est couvert et ce qui ne l'est pas

| Variation | Présente dans le jeu R1 ? | Couverte par R1 ? | Commentaire |
|---|---|---|---|
| Lumière globale plus sombre (`dark`, facteur 0,55) | oui | oui | 14 normales + 42 défauts par condition, banques propre/augmentée |
| Éclairage inégal et vignettage (`uneven_light`) | oui | oui | gradient horizontal + vignettage radial |
| Faible contraste (`low_contrast`, facteur 0,45) | oui | oui | autour de la moyenne de l'image |
| Bruit gaussien additif (`gaussian_noise`, σ = 12) | oui | oui | niveaux 0–255 |
| Flou gaussien (`blur`, σ = 1,5 px) | oui | oui | global |
| Combinaison assombrissement + flou + bruit (`combined`) | oui | oui | une seule combinaison déclarée |
| Position, rotation, zoom, recadrage | non | non | aucune transformation géométrique en v1.0 |
| Reflets spéculaires, reflets de surface | non | non | non simulés |
| Compression JPEG, artefacts de capteur | non | non | non simulés |
| Autre caméra, résolution, objectif, fond | non | non | une seule catégorie et un seul jeu source |
| Éclairages physiques réels, ombres 3D | non | non | perturbations photométriques 2D seulement |
| Défauts MVTec réels sous perturbation | non | non | défauts synthétiques M2 uniquement |
| Autres catégories MVTec | non | non | `bottle` seulement |
| Acquisition de nouvelles images indépendantes | non | non | les 84 copies sont une augmentation, pas 84 nouveaux échantillons |

**Conséquence :** les 476 images de R1 ne constituent pas un dataset plus grand au
sens d'échantillons indépendants. R1 teste une **hypothèse de couverture** par
augmentation synthétique sur 14 bases ; il ne mesure pas la diversité réelle d'une
ligne de production. Une phase R2 (vraies acquisitions multi-éclairages / caméras /
catégories, ou données industrielles autorisées) serait la seule voie de validation
réelle.

## 8. Réponse à la question « volume et diversité des données »

### 8.1 Trois niveaux de preuve

| Niveau | Ce que les résultats établissent | Ce qu'ils n'établissent pas |
|---|---|---|
| **M1** | trois méthodes comparées une fois sur le test officiel `bottle` (83 images : 20 normales, 63 défauts), avec seuils gelés et réserve de protocole déclarée | une généralisation à d'autres catégories, une robustesse industrielle ou un temps réel |
| **M2** | la segmentation en régions réduit le nombre de régions, mais la localisation est mesurée sur défauts synthétiques et la fusion la dégrade dans cette expérience | une localisation sur les défauts MVTec réels |
| **R1** | sensibilité mesurée aux perturbations photométriques/flou déclarées sur 14 bases et effet de la banque augmentée ; courbes et IC par bloc indicatifs | une validation sur données réelles multi-conditions, une variation géométrique/reflet, ou une garantie industrielle |

### 8.2 Décision recommandée

1. **Geler M1 comme baseline** : ne pas rouvrir le test scellé ni refaire M1 pour
   améliorer un score ; les réserves sont déjà documentées.
2. **Terminer et analyser R1** : c'est fait dans ce document ; aucune métrique R1
   n'est combinée aux résultats officiels M1/M2.
3. **Corriger les incohérences documentaires** et conserver les preuves : fait dans
   le même commit que ce document (statuts alignés, `results/` versionné).
4. **Évaluer honnêtement les limites de généralisation** : R1 ne remplace pas de
   nouvelles acquisitions ; la question du volume de données reste ouverte pour une
   cible industrielle.
5. **Décider ensuite de R2 / M3** : ne lancer M3 qu'après l'analyse de M2 et R1
   (condition remplie par ce document, mais M3 reste `not_started`) ; une acquisition
   R2 n'est justifiée que si l'objectif devient une validation réelle multi-conditions,
   pas pour « améliorer » un chiffre sur le test M1.

**Conclusion explicite :** le système n'est **pas prêt pour une utilisation
industrielle réelle** à ce stade. C'est une limite déclarée, pas un échec caché : le
projet distingue ce qui est mesuré (M1, M2 synthétique, R1 synthétique), partiel et
non réalisé (M3–M5, validation industrielle).

## 9. Reproductibilité et fichiers versionnés

- **Runs complets locaux :** `outputs/runs/R1/<run_id>/` (ignoré par Git).
- **Copie versionnée :** `results/R1/<run_id>/` avec `config.yaml`, `metadata.json`,
  `metrics.json`, `per_item.csv`, `summary.md`, `log.txt`, `figures/`.
- **Intégrité :** `cd results && sha256sum -c SHA256SUMS`.
- **Commandes :**

```bash
DATA_ROOT=/chemin/data .venv/bin/python -m data.synthetic.robustness
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --method hog-lbp
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --method resnet-nn
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --method patchcore-lite
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --method m2
```

- **Tests logiciels :** 87 tests verts localement (85 au moment de R1 v1.0) ; ils
  vérifient le code, pas la validité scientifique de R1 (voir
  `docs/EVALUATION.md` §11).
- **Reproduire R1 v1.0 (archive)** : utiliser le commit `9161b31` et
  `configs/robust/r1_config.yaml` (manifeste `synth-bottle-robust-v1`) ; le runner
  actuel refuse par défaut un manifeste sans `calibration_bases` et cible R1.1.
  Les preuves v1.0 restent intactes dans `results/R1/`.
