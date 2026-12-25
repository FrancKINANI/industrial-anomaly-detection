# R1.1 — Résultats de robustesse (correction calibration / évaluation)

**Date :** 2026-12-25  
**Statut :** `completed` dans le périmètre synthétique déclaré ; corrige la réserve de chevauchement de R1 v1.0  
**Données :** `synth-bottle-robust-v1.1` (`synthetic_dataset`) — mêmes 476 images, 294 masques, 770 fichiers PNG, 411 352 745 octets que R1 v1.0, avec 14 bases d'évaluation et 28 bases de calibration disjointes  
**Configuration pré-déclarée :** `configs/robust/r1_1_config.yaml` (version `1.1`)  
**Isolation :** aucun accès au test scellé M1 ni à ses masques (`test_split_opened: false`, `m1_test_masks_opened: false`, `m1_official_test_used: false`) ; aucune config ni métrique officielle M1/M2 modifiée.

Ce document accompagne `docs/ROBUSTNESS_PROTOCOL.md` (protocole) et `docs/ROBUSTNESS_RESULTS.md` (R1 v1.0, conservé sans modification de ses résultats). Chaque chiffre R1.1 est issu d'un `metrics.json` de run `final` R1.1 copié dans `results/R1_1/`.

---

## 1. Runs R1.1 exécutés

| `run_id` | méthode | dataset | seed | git_commit | `git_dirty` | classe | isolation | `cost_seconds` |
|---|---|---|---|---|---|---|---|---|
| `R1-20261225-c8f0ba61` | HOG+LBP + OC-SVM (`hog-lbp`) | `synth-bottle-robust-v1.1` (`synthetic_dataset`) | 20260131 | `7e64136d` | `false` | `final` | `test_split_opened: false` ; `m1_test_masks_opened: false` ; `m1_official_test_used: false` ; `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened: false` | 2693.4 s |
| `R1-20261225-151832fc` | ResNet18 gelé + 1-NN (`resnet-nn`) | `synth-bottle-robust-v1.1` (`synthetic_dataset`) | 20260131 | `7e64136d` | `false` | `final` | `test_split_opened: false` ; `m1_test_masks_opened: false` ; `m1_official_test_used: false` ; `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened: false` | 3079.3 s |
| `R1-20261225-d5a62111` | PatchCore-lite (`patchcore-lite`) | `synth-bottle-robust-v1.1` (`synthetic_dataset`) | 20260131 | `7e64136d` | `false` | `final` | `test_split_opened: false` ; `m1_test_masks_opened: false` ; `m1_official_test_used: false` ; `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened: false` | 1972.1 s |
| `R1-20261225-1824b6f0` | M2 score de région (`m2_region_score`, commande `m2`) | `synth-bottle-robust-v1.1` (`synthetic_dataset`) | 20260131 | `7e64136d` | `false` | `final` | `test_split_opened: false` ; `m1_test_masks_opened: false` ; `m1_official_test_used: false` ; `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened: true` | 1229.5 s |

- **Exécution :** les quatre runs R1.1 ont été enchaînés séquentiellement le 2026-12-25 de 08:38:08 à 11:09:08 UTC (9060 s, soit 2 h 31 min 00 s) depuis l'arbre Git propre `7e64136d4b06936d2200f580f8609b8ddcd3f725` (`git_dirty: false` sur les quatre `metadata.json` ; `run_class: final`).
- **Même jeu :** `manifest_sha256` = `9404aa028f1693f83e2d6fc87747619e705d3f2b53e649d376f817cde7ea5c7b` pour les quatre runs ; `dataset_counts` = 476 images (`fit_augmented` 84, `eval_normal` 98, `eval_defect` 294), 294 masques, 770 fichiers ; 14 bases d'évaluation et 28 bases de calibration disjointes.
- **Dossiers complets :** `outputs/runs/R1/<run_id>/` (ignorés par Git) et copies minimales versionnées dans `results/R1_1/<run_id>/` : `config.yaml`, `metadata.json`, `metrics.json`, `per_item.csv`, `summary.md`, `log.txt`, `figures/` (2 figures par run).
- **`R1-20261225-c8f0ba61` — hog-lbp :** `created_utc` = `2026-12-25T09:23:55+00:00`, pic RSS 2919.6 MiB, figures `image_auroc_clean_vs_augmented.png, pixel_auroc_clean_vs_augmented.png` ; 2 404 dimensions HOG+LBP, grille 7×7, agrégation max.
- **`R1-20261225-151832fc` — resnet-nn :** `created_utc` = `2026-12-25T10:15:28+00:00`, pic RSS 3030.1 MiB, figures `image_auroc_clean_vs_augmented.png, pixel_auroc_clean_vs_augmented.png` ; banque de patchs plafonnée à 20000 patchs.
- **`R1-20261225-d5a62111` — patchcore-lite :** `created_utc` = `2026-12-25T10:48:30+00:00`, pic RSS 2875.8 MiB, figures `image_auroc_clean_vs_augmented.png, pixel_auroc_clean_vs_augmented.png` ; coreset : 1710 patchs (banque propre) / 2570 (augmentée).
- **`R1-20261225-1824b6f0` — m2_region_score :** `created_utc` = `2026-12-25T11:09:07+00:00`, pic RSS 421.0 MiB, figures `N2_image_auroc_clean_vs_augmented.png, N2_pixel_auroc_clean_vs_augmented.png` ; `freeze_sha256` = `a1657a53` (`configs/seg/m2_freeze.json`, `lambda_ref` = 6.0718362638) ; banques N1/N2 : propre 40688/3999 régions, augmentée 56679/5109 régions ; `tau_N3` calibré uniquement sur 28 images (`calibration_bases` disjoint de `eval_bases`) : 1.115582 (propre, 647 régions), 1.034893 (augmentée, 647 régions).

### 1.1 Temps d'exécution

Temps enregistrés dans `log.txt` et `metrics.json` (`cost_seconds`) sur la machine locale (4 vCPU, CPU-only) ; ce sont des mesures de cette machine, pas des garanties industrielles.

| `run_id` | méthode | fit banque `clean` | fit banque `augmented` | total `cost_seconds` | scoring / reste |
|---|---|---|---|---|---|
| `R1-20261225-c8f0ba61` | hog-lbp | 173.4 s (167 images) | 228.0 s (251 images) | 2693.4 s | 2292.0 s (dérivé) |
| `R1-20261225-151832fc` | resnet-nn | 24.9 s (167 images) | 27.6 s (251 images) | 3079.3 s | 3026.8 s (dérivé) |
| `R1-20261225-d5a62111` | patchcore-lite | 190.9 s (167 images) | 402.3 s (251 images) | 1972.1 s | 1378.9 s (dérivé) |
| `R1-20261225-1824b6f0` | `m2_region_score` | extraction des features de fit 167 + 84 images : 344.8 s (non séparée par banque) | banques construites après extraction (N1 40688/56679 ; N2 3999/5109 régions) ; `tau_N3` calibré sur 647 régions de 28 images | 1229.5 s | 884.7 s (dérivé, banques + calibration + scoring) |

Somme des `cost_seconds` : 8974.3 s ; enchaînement séquentiel observé (`run_r1_1.log`) : 08:38:08 → 11:09:08 UTC = 9060 s (2 h 31 min 00 s), incluant les lancements successifs. Le « scoring / reste » des méthodes M1 est obtenu par soustraction (`cost_seconds` − fit propre − fit augmentée) et peut inclure des surcoûts non chronométrés séparément (chargement, calcul des cartes, bootstrap). Pour M2, le log ne sépare que l'extraction des features de fit (344.8 s) ; le reste (construction des banques, calibration `tau_N3`, scoring) n'est pas ventilé. Les pics RSS sont : hog-lbp 2919.6 MiB, resnet-nn 3030.1 MiB, patchcore-lite 2875.8 MiB, m2_region_score 421.0 MiB. Contexte : machine locale 4 vCPU, CPU-only (aucun GPU), Python 3.12.14, torch 2.9.1+cpu ; les temps sont ceux de cette machine, pas une promesse de latence industrielle.

## 2. Correction R1 v1.0 → R1.1

**Problème corrigé.** En R1 v1.0, `tau_N3` était calibré sur les 42 images `normal_val` de M2, alors que 14 d'entre elles sont les bases du jeu d'évaluation R1 : ces 14 images participaient donc à la fois au calcul du seuil et à la mesure des alertes/propositions. Les AUROC ne dépendent pas de ce seuil, mais les taux d'alerte sur images normales et les propositions N3 en dépendent.

**Correction R1.1.** Le nouveau manifeste `synth-bottle-robust-v1.1` déclare explicitement :

- `eval_bases` : les 14 mêmes bases qu'en R1 v1.0 (mêmes images d'évaluation, mêmes défauts synthétiques, même banque augmentée) ;
- `calibration_bases` : les 28 autres images `normal_val`, soit le complément exact des 14 bases d'évaluation dans les 42 images `normal_val` ;
- aucune intersection calibration / évaluation (vérifiée par `validate_dataset`, `_calibration_bases` et les tests) ;
- `tau_N3` est recalculé par régime uniquement sur les features N2 de ces 28 images, avant tout scoring des masques synthétiques R1 ;
- les quatre runs R1.1 sont neufs (`dataset_id` et `manifest_sha256` distincts, `run_id` distincts) et n'écrasent ni `outputs/runs/R1/` ni `results/R1/` de R1 v1.0.

**Ce qui est identique.** Les images générées, les masques, les conditions, les traitements, les banques et les modèles sont inchangés : les hashes des 770 fichiers du manifeste v1.1 sont identiques à ceux de v1.0. La correction est méthodologique, pas un réglage de score.

## 3. Résultats M1 R1.1

Les M1 n'utilisent pas `tau_N3` ; leurs résultats sont réexécutés sur le même jeu et doivent être identiques à R1 v1.0 (hors temps de fit). Écart numérique maximal observé sur les résultats M1 entre v1.0 et v1.1 :

- `hog-lbp` : 0.00e+00 (aucun écart)
- `resnet-nn` : 0.00e+00 (aucun écart)
- `patchcore-lite` : 0.00e+00 (aucun écart)

Rappel : diagnostic synthétique R1, pas le test officiel M1 ; pixel poolé sur 42 défauts seulement ; IC block bootstrap par 14 bases, indicatifs.

### 3.1 HOG+LBP + OC-SVM (`hog-lbp`) — `R1-20261225-c8f0ba61`

| condition | clean AUROC [IC95] | aug AUROC [IC95] | delta | clean AP | aug AP | clean px AUROC | aug px AUROC | clean px AP | aug px AP |
|---|---|---|---|---|---|---|---|---|---|
| `clean` | 0.5842 [0.5178, 0.6412] | 0.6003 [0.5357, 0.6726] | +0.0162 | 0.8287 | 0.8327 | 0.7432 | 0.6966 | 0.0331 | 0.0175 |
| `dark` | 0.6003 [0.5255, 0.6735] | 0.5876 [0.5230, 0.6531] | -0.0128 | 0.8295 | 0.8253 | 0.8036 | 0.7608 | 0.0161 | 0.0163 |
| `uneven_light` | 0.4906 [0.4694, 0.5000] | 0.4966 [0.4592, 0.5272] | +0.0060 | 0.7404 | 0.7518 | 0.5059 | 0.4931 | 0.0023 | 0.0023 |
| `low_contrast` | 0.5672 [0.4991, 0.6437] | 0.5808 [0.5119, 0.6582] | +0.0136 | 0.7702 | 0.7872 | 0.7809 | 0.7465 | 0.0063 | 0.0060 |
| `gaussian_noise` | 0.4388 [0.3027, 0.5748] | 0.3895 [0.2687, 0.5051] | -0.0493 | 0.7629 | 0.7330 | 0.4528 | 0.4852 | 0.0027 | 0.0023 |
| `blur` | 0.6207 [0.5663, 0.6820] | 0.6224 [0.5612, 0.6828] | +0.0017 | 0.8439 | 0.8430 | 0.5934 | 0.5466 | 0.0170 | 0.0160 |
| `combined` | 0.5816 [0.4217, 0.7058] | 0.5238 [0.3707, 0.6633] | -0.0578 | 0.8507 | 0.7974 | 0.5140 | 0.5396 | 0.0028 | 0.0029 |

Traitements test-time M1 (AUROC image) :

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

### 3.2 ResNet18 gelé + 1-NN (`resnet-nn`) — `R1-20261225-151832fc`

| condition | clean AUROC [IC95] | aug AUROC [IC95] | delta | clean AP | aug AP | clean px AUROC | aug px AUROC | clean px AP | aug px AP |
|---|---|---|---|---|---|---|---|---|---|
| `clean` | 0.7832 [0.7023, 0.8691] | 0.7645 [0.6828, 0.8495] | -0.0187 | 0.9287 | 0.9219 | 0.9676 | 0.9646 | 0.2177 | 0.2187 |
| `dark` | 0.7219 [0.6233, 0.8317] | 0.7594 [0.6871, 0.8478] | +0.0374 | 0.9035 | 0.9192 | 0.8934 | 0.9605 | 0.1399 | 0.2203 |
| `uneven_light` | 0.6590 [0.5935, 0.7202] | 0.8070 [0.7202, 0.8724] | +0.1480 | 0.8707 | 0.9344 | 0.8352 | 0.9760 | 0.0564 | 0.2251 |
| `low_contrast` | 0.7500 [0.6564, 0.8520] | 0.7415 [0.6709, 0.8308] | -0.0085 | 0.9146 | 0.9076 | 0.9003 | 0.9413 | 0.1648 | 0.1915 |
| `gaussian_noise` | 0.7738 [0.6922, 0.8606] | 0.7789 [0.6734, 0.8724] | +0.0051 | 0.9234 | 0.9235 | 0.9460 | 0.9532 | 0.1783 | 0.1895 |
| `blur` | 0.7704 [0.6888, 0.8495] | 0.7653 [0.6854, 0.8512] | -0.0051 | 0.9242 | 0.9230 | 0.9681 | 0.9653 | 0.2302 | 0.2308 |
| `combined` | 0.5867 [0.4388, 0.7025] | 0.7840 [0.7194, 0.8793] | +0.1973 | 0.8475 | 0.9292 | 0.8711 | 0.9592 | 0.0948 | 0.2177 |

Traitements test-time M1 (AUROC image) :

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

### 3.3 PatchCore-lite (`patchcore-lite`) — `R1-20261225-d5a62111`

| condition | clean AUROC [IC95] | aug AUROC [IC95] | delta | clean AP | aug AP | clean px AUROC | aug px AUROC | clean px AP | aug px AP |
|---|---|---|---|---|---|---|---|---|---|
| `clean` | 0.7976 [0.7415, 0.8614] | 0.8231 [0.7466, 0.9039] | +0.0255 | 0.9358 | 0.9443 | 0.9733 | 0.9644 | 0.2124 | 0.2117 |
| `dark` | 0.7117 [0.6641, 0.7764] | 0.7925 [0.7296, 0.8733] | +0.0808 | 0.8993 | 0.9314 | 0.8807 | 0.9663 | 0.1172 | 0.2192 |
| `uneven_light` | 0.6548 [0.6003, 0.7100] | 0.7900 [0.7159, 0.8725] | +0.1352 | 0.8695 | 0.9316 | 0.8219 | 0.9647 | 0.0463 | 0.2187 |
| `low_contrast` | 0.6981 [0.6377, 0.7696] | 0.7389 [0.6760, 0.8189] | +0.0408 | 0.8960 | 0.9122 | 0.8873 | 0.9583 | 0.1526 | 0.1972 |
| `gaussian_noise` | 0.8214 [0.7364, 0.9133] | 0.7993 [0.7296, 0.8759] | -0.0221 | 0.9346 | 0.9338 | 0.9485 | 0.9597 | 0.1731 | 0.1908 |
| `blur` | 0.7874 [0.7355, 0.8606] | 0.8197 [0.7517, 0.8844] | +0.0323 | 0.9326 | 0.9441 | 0.9719 | 0.9626 | 0.2228 | 0.2241 |
| `combined` | 0.5952 [0.4337, 0.7365] | 0.8095 [0.7160, 0.8878] | +0.2143 | 0.8458 | 0.9395 | 0.8556 | 0.9636 | 0.0825 | 0.2222 |

Traitements test-time M1 (AUROC image) :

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

## 4. Résultats M2 R1.1 — seuil recalibré sur les 28 images de calibration

Run `R1-20261225-1824b6f0` (`method` = `m2_region_score`, `freeze_sha256` = `a1657a53`) : 14 bases × (1 normale + 3 défauts synthétiques) par condition, masques synthétiques exacts. `tau_N3` est calibré par régime uniquement sur les 28 images de calibration (647 régions N2 par régime) : `clean` : 1.115582 (v1.0 sur 42 images : 1.171326) ; `augmented` : 1.034893 (v1.0 : 1.091681). `calibration_eval_disjoint: true`, overlap = 0.

Les métriques indépendantes du seuil (AUROC/AP pixel N1/N2, AUROC image diagnostic) sont inchangées par rapport à R1 v1.0 (écart numérique maximal : 0.00e+00). Seules les métriques fondées sur `tau_N3` (alertes et propositions N3) changent.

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

**Propositions N3 et alertes au seuil `tau_N3`** (R1.1, 42 défauts par condition) :

| condition | banque | alerte normale | alerte défaut | propositions N3 (précision) | propositions N3 (rappel) |
|---|---|---|---|---|---|
| `clean` | `clean` | 0.929 | 0.905 | 0.0400 | 0.1190 |
| `clean` | `augmented` | 0.857 | 0.881 | 0.0427 | 0.1190 |
| `dark` | `clean` | 1.000 | 1.000 | 0.0074 | 0.0714 |
| `dark` | `augmented` | 0.786 | 0.810 | 0.0429 | 0.0714 |
| `uneven_light` | `clean` | 1.000 | 1.000 | 0.0100 | 0.0714 |
| `uneven_light` | `augmented` | 1.000 | 1.000 | 0.0203 | 0.0714 |
| `low_contrast` | `clean` | 1.000 | 1.000 | 0.0088 | 0.0238 |
| `low_contrast` | `augmented` | 0.929 | 0.833 | 0.0182 | 0.0238 |
| `gaussian_noise` | `clean` | 1.000 | 1.000 | 0.0016 | 0.0238 |
| `gaussian_noise` | `augmented` | 0.786 | 0.643 | 0.0192 | 0.0238 |
| `blur` | `clean` | 1.000 | 1.000 | 0.0053 | 0.1190 |
| `blur` | `augmented` | 1.000 | 1.000 | 0.0099 | 0.1190 |
| `combined` | `clean` | 1.000 | 1.000 | 0.0017 | 0.0238 |
| `combined` | `augmented` | 0.714 | 0.667 | 0.0196 | 0.0238 |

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

**Effet du changement de seuil (v1.0 → v1.1)** — seules les valeurs dépendant de `tau_N3` sont comparées :

| condition | banque | alerte normale v1.0 | alerte normale v1.1 | alerte défaut v1.0 | alerte défaut v1.1 | précision N3 v1.0 | précision N3 v1.1 | rappel N3 v1.0 | rappel N3 v1.1 |
|---|---|---|---|---|---|---|---|---|---|
| `clean` | `clean` | 0.786 | 0.929 | 0.833 | 0.905 | 0.0505 | 0.0400 | 0.1190 | 0.1190 |
| `clean` | `augmented` | 0.714 | 0.857 | 0.857 | 0.881 | 0.0575 | 0.0427 | 0.1190 | 0.1190 |
| `dark` | `clean` | 1.000 | 1.000 | 1.000 | 1.000 | 0.0083 | 0.0074 | 0.0714 | 0.0714 |
| `dark` | `augmented` | 0.786 | 0.786 | 0.810 | 0.810 | 0.0448 | 0.0429 | 0.0714 | 0.0714 |
| `uneven_light` | `clean` | 1.000 | 1.000 | 1.000 | 1.000 | 0.0105 | 0.0100 | 0.0714 | 0.0714 |
| `uneven_light` | `augmented` | 1.000 | 1.000 | 1.000 | 1.000 | 0.0246 | 0.0203 | 0.0714 | 0.0714 |
| `low_contrast` | `clean` | 1.000 | 1.000 | 1.000 | 1.000 | 0.0088 | 0.0088 | 0.0238 | 0.0238 |
| `low_contrast` | `augmented` | 0.786 | 0.929 | 0.786 | 0.833 | 0.0222 | 0.0182 | 0.0238 | 0.0238 |
| `gaussian_noise` | `clean` | 1.000 | 1.000 | 1.000 | 1.000 | 0.0016 | 0.0016 | 0.0238 | 0.0238 |
| `gaussian_noise` | `augmented` | 0.714 | 0.786 | 0.619 | 0.643 | 0.0222 | 0.0192 | 0.0238 | 0.0238 |
| `blur` | `clean` | 1.000 | 1.000 | 1.000 | 1.000 | 0.0053 | 0.0053 | 0.1190 | 0.1190 |
| `blur` | `augmented` | 1.000 | 1.000 | 1.000 | 1.000 | 0.0108 | 0.0099 | 0.1190 | 0.1190 |
| `combined` | `clean` | 1.000 | 1.000 | 1.000 | 1.000 | 0.0017 | 0.0017 | 0.0238 | 0.0238 |
| `combined` | `augmented` | 0.714 | 0.714 | 0.619 | 0.667 | 0.0222 | 0.0196 | 0.0238 | 0.0238 |

En R1.1, les propositions N3 plafonnent à une précision de 0.0429 et un rappel de 0.1190 (R1 v1.0 : précision max 0.0575, rappel max 0.1190). La faiblesse des propositions N3 n'était donc pas un artefact du chevauchement de calibration : elle subsiste avec un seuil calibré sur 28 images indépendantes. Les alertes normales augmentent même dans plusieurs conditions (ex. `clean`/`clean` 0,786 → 0,929 ; `augmented`/`clean` 0,714 → 0,857).

## 5. Lecture d'ensemble

1. **Correction méthodologique, pas amélioration de score.** Les AUROC et AP M1/M2 sont inchangés ; le seuil `tau_N3` change uniquement parce que son ensemble de calibration est maintenant disjoint de l'évaluation. Les alertes et propositions N3 de R1.1 sont les valeurs de référence R1.
2. **M1.** Les résultats M1 R1.1 restent ceux de R1 v1.0 : sensibilité aux perturbations photométriques/flou, effet non uniforme de la banque augmentée, aucun traitement général. Ils ne sont pas comparables au test scellé M1.
3. **M2 / N3.** La correction du seuil ne sauve pas les propositions N3 : précision et rappel restent très faibles, et les alertes normales restent élevées. La fusion N2 reste sous N1 en localisation pixel dans la majorité des couples condition × banque (mêmes valeurs qu'en v1.0).
4. **Portée.** R1.1 reste un diagnostic synthétique sur 14 bases, perturbations photométriques/flou seulement, IC par bloc indicatifs ; il ne valide aucune robustesse industrielle réelle.

## 6. Limites et réserves

1. **Périmètre synthétique.** 392 images d'évaluation issues de 14 bases sources ; ce ne sont pas 392 observations indépendantes.
2. **IC par bloc indicatifs.** 14 bases seulement ; pas d'IC pour les métriques pixel ni pour les traitements.
3. **Perturbations couvertes limitées.** Photométrie et flou uniquement : pas de géométrie, reflets, compression, autre caméra ou catégorie.
4. **Augmentation ≠ acquisition.** Les 84 copies perturbées ne sont pas de nouveaux échantillons ; aucune validation industrielle.
5. **Traitements test-time déclarés.** `illum_norm`, `median3`, `feature_illum_norm` restent des diagnostics ; ils ne modifient pas les résultats officiels M1/M2.
6. **Pas de stabilité multi-seeds** des runs R1.1 (même réserve que R1 v1.0 et M2 E4).
7. **R1 v1.0 archivé.** Ses résultats restent dans `docs/ROBUSTNESS_RESULTS.md` et `results/R1/` ; les métriques dépendant de `tau_N3` (alertes/propositions N3) portent la réserve de chevauchement avec les 14 bases d'évaluation. Les AUROC/AP, indépendants du seuil, restent valides dans ce périmètre.
8. **Aucune validation industrielle.** Pas de garantie de production, de temps réel, d'autre catégorie que `bottle`, ni de licence pour rediffuser les images MVTec.

## 7. Reproductibilité et fichiers versionnés

- **Runs complets locaux :** `outputs/runs/R1/<run_id>/` (ignoré par Git).
- **Copie versionnée R1.1 :** `results/R1_1/<run_id>/` avec `config.yaml`, `metadata.json`, `metrics.json`, `per_item.csv`, `summary.md`, `log.txt`, `figures/`.
- **Copie versionnée R1 v1.0 conservée :** `results/R1/<run_id>/` inchangée.
- **Intégrité :** `cd results && sha256sum -c SHA256SUMS`.
- **Commandes :**

```bash
DATA_ROOT=/chemin/data .venv/bin/python -m data.synthetic.robustness \
  --config configs/robust/r1_1_config.yaml
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method hog-lbp
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method resnet-nn
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method patchcore-lite
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method m2
```

- **R1 v1.0 archivé :** pour reproduire l'ancien protocole (avec chevauchement), utiliser le commit `9161b31` et `configs/robust/r1_config.yaml` ; le runner actuel refuse un manifeste sans `calibration_bases`.
- **Tests logiciels :** suite complète verte le 2026-12-25 (`87 passed in 27.28s` dans le `.venv` local, sortie conservée dans `results/reproducibility/tests-local.txt`) ; la CI GitHub Actions revalide la suite au commit. Ces tests vérifient le code et les invariants de split (manifeste, calibration disjointe, compteurs, refus du chevauchement), pas la validité scientifique des métriques R1.1 (voir `docs/EVALUATION.md` §11).

