# Protocole de robustesse — R1 v1.1 (`synthetic_dataset`)

**Version :** 1.2 · **Date :** 2026-12-25
**Statut :** **protocole exécuté — R1 v1.0 archivé (`results/R1/`, 4 runs
`final`) et R1.1 de référence exécuté (`results/R1_1/`, 4 runs `final`,
calibration disjointe de l'évaluation) ; métriques, IC et limites dans
`docs/ROBUSTNESS_RESULTS.md` (v1.0) et `docs/ROBUSTNESS_RESULTS_R1_1.md` (R1.1).**
**Référence normative :** `specs/EXPERIMENT_PLAN.md` §14.
**Décisions liées :** [ADR-0002](adr/ADR-0002-normal-only-test-scelle.md),
[ADR-0004](adr/ADR-0004-split-et-seuil.md),
[ADR-0017](adr/ADR-0017-isolation-des-modules.md).

> **Révision 2026-12-25 — correction méthodologique R1.1.** En R1 v1.0,
> `tau_N3` était calibré sur les 42 images `normal_val`, dont les 14 bases
> d'évaluation : les taux d'alerte et propositions N3 fondés sur `tau_N3` étaient
> donc entachés d'un chevauchement calibration/évaluation. R1.1 conserve les
> mêmes images, masques, conditions, traitements et banques, mais déclare
> 28 `calibration_bases` disjointes des 14 `eval_bases` et recalcule `tau_N3`
> uniquement sur ces 28 images. R1 v1.0 n'est pas écrasé : ses preuves restent
> dans `results/R1/` ; le runner actuel exige un manifeste avec
> `calibration_bases` et refuse un chevauchement.
>
> **Révision 2026-12-25 — deux seuils distincts.** Les runs R1.1 archivés dans
> `results/R1_1/` ont utilisé un seul `tau_N3` (Q0.95 des scores de régions
> regroupés) à la fois pour les propositions N3 et pour les alertes image. Ce
> mélange d'échelles statistiques explique une part des taux d'alerte normale
> élevés (jusqu'à 0,929 en `clean`/banque propre) : le maximum de plusieurs
> dizaines de régions dépasse plus souvent un seuil calibré sur des régions
> individuelles. Le runner calcule désormais deux seuils séparés par régime :
> `tau_region` (Q0.95 des scores N2 de régions regroupés, pour les propositions
> N3) et `tau_image` (Q0.95 des maxima N2 par image des 28 images de calibration,
> pour les alertes image). Les résultats R1.1 ne sont pas modifiés ; toute
> réévaluation avec ces seuils séparés relève d'une expérience complémentaire
> distincte (R1.2, non exécutée à ce jour).

---

## 1. Objet, et ce que R1 n'est pas

**Objet.** Mesurer la **robustesse** des méthodes M1 (HOG/LBP + OC-SVM, ResNet18 1-NN,
PatchCore-lite) et du score de région M2 aux dégradations photométriques contrôlées
(luminosité, éclairage inégal, contraste, bruit, flou, combinaison), et mesurer si une
**banque normale augmentée** (ajout de variantes perturbées des images `fit`) améliore
cette robustesse. R1 répond à la limite « couverture du normal » de M1/M2 sans changer
leur évaluation officielle.

**R1 n'est pas :**

- une nouvelle ouverture du test scellé M1 : il ne lit **jamais** `test/` M1 ni ses
  masques (contrôles : `metadata.json` de R1 avec `test_split_opened: false`,
  `m1_test_masks_opened: false`, `m1_official_test_used: false` ; test
  `tests/test_robustness.py::test_robust_code_never_references_m1_test_or_masks`) ;
- un échantillon d'évaluation indépendant plus grand : les 392 images d'évaluation
  proviennent de **14 images sources** MVTec normales et de **14 × 3 = 42** défauts
  synthétiques M2. Perturber les mêmes sources ne crée pas de nouvelles sources ;
- une validation industrielle : aucune condition réelle de ligne de production,
  aucune généralisation à d'autres catégories ;
- une évaluation de la **position**, de la **rotation** ou des **reflets**
  spéculaires : la version 1.0 de R1 ne contient que des perturbations
  photométriques et un flou global. Toute extension géométrique demanderait une
  nouvelle version du jeu et une transformation exacte des masques ;
- un jeu utilisable pour régler un seuil, un hyperparamètre ou une méthode : les
  réglages sont déclarés dans `configs/robust/r1_config.yaml` avant exécution ; toute
  modification motivée par un résultat R1 crée un run `exploratory`.

## 2. Données — `synth-bottle-robust-v1.1` (R1.1) et `synth-bottle-robust-v1` (R1 v1.0 archivé)

| Élément | R1.1 (référence) | R1 v1.0 (archive) |
|---|---|---|
| `dataset_id` | `synth-bottle-robust-v1.1` (version `1.1`) | `synth-bottle-robust-v1` (version `1.0`) |
| Configuration | `configs/robust/r1_1_config.yaml` | `configs/robust/r1_config.yaml` |
| Manifeste versionné | `data/manifests/synth-bottle-robust-v1.1.sha256.json` | `data/manifests/synth-bottle-robust-v1.sha256.json` |
| Sortie générée | `outputs/datasets/synth-bottle-robust-v1.1/` | `outputs/datasets/synth-bottle-robust-v1/` |
| Split de calibration | **28 `calibration_bases`** disjointes des 14 `eval_bases` | 42 `normal_val` (dont les 14 `eval_bases`, chevauchement) |
| Registre | `data/registry.yaml`, `modules: [M1, M2]`, `access: module_eval` | idem (conservé) |
| Source | images normales MVTec `bottle` `train/good` (`real_dataset`) + défauts synthétiques et perturbations (`synthetic_dataset`) | idem |
| Licence | CC-BY-NC-SA-4.0 (images sources non redistribuées) | idem |
| Split de base | `mvtec-bottle-m2-v1` (167 `fit` / 42 `normal_val`, seed `20260111`) | idem |
| Défauts synthétiques | `mvtec-bottle-m2-v1` (seed `20260112`, masques exacts) | idem |
| Seed des conditions | `20260131` | idem |
| Générateur | `src/data/synthetic/robustness.py` (`python -m data.synthetic.robustness`) | idem (comportement de `r1_config.yaml` à l'ancien commit) |
| Volumes | 476 images, 294 masques, 770 fichiers PNG ; 411 352 745 octets (~392 Mio) ; manifeste 357 121 octets | 476 images, 294 masques, 770 PNG ; 411 352 745 octets ; manifeste 356 670 octets |

**Composition (manifestes, compteurs vérifiés par `tests/test_robustness.py`) :**

| Sous-ensemble | Images | Détail |
|---|---|---|
| `fit_augmented` | 84 | 84 sources distinctes tirées des 167 `fit`, **une copie perturbée par source**, 14 par perturbation sur les 6 perturbations ; destinées **uniquement** à la banque augmentée |
| `eval_normal` | 98 | 14 sources `normal_val` × 7 conditions |
| `eval_defect` | 294 | 14 sources × 3 types de défaut M2 (`scratch`, `blob`, `tint`) × 7 conditions |
| **Total** | **476** | 392 images d'évaluation (98 normales + 294 défauts), 294 masques exacts |

- Les 14 bases d'évaluation sont tirées déterministiquement de `normal_val`
  (`seed = 20260131`) et listées dans le manifeste (`eval_bases`) ; ce sont les
  mêmes en v1.0 et v1.1.
- R1.1 déclare en plus `calibration_bases` : les 28 autres images `normal_val`,
  soit exactement `normal_val − eval_bases` (aucune intersection ; union = 42).
  `validate_dataset` et `_calibration_bases` refusent un manifeste sans cette
  liste, avec doublon, chevauchement évaluation ou base hors `normal_val`.
- Les 770 hashes de fichiers du manifeste v1.1 sont identiques à ceux de v1.0 :
  la correction ne change ni image, ni masque, ni défaut synthétique.
- Les sources `fit` et `eval` restent disjointes : aucune image source de `fit`
  n'apparaît dans l'évaluation, et aucune image de `test/` M1 n'est utilisée.
- Les perturbations sont **purement photométriques et flou** : les masques exacts des
  défauts sont conservés sans transformation géométrique.
- Étiquetage : images de base `real_dataset` ; images perturbées et masques
  synthétiques `synthetic_dataset`. Chaque résultat R1 porte les deux étiquettes.

### 2.1 Conditions de perturbation

Paramètres dans `configs/robust/r1_config.yaml` (§ `conditions`), appliqués
identiquement aux images normales et défectueuses, de façon déterministe
(`seed = 20260131`, clé par image et condition) :

| Condition | Définition | Paramètres |
|---|---|---|
| `clean` | image d'origine, aucune perturbation | — |
| `dark` | exposition réduite | `factor = 0.55` |
| `uneven_light` | gradient horizontal gauche/droite + vignettage radial | `left = 0.55`, `right = 1.25`, `vignette = 0.30` |
| `low_contrast` | contraste réduit autour de la moyenne de l'image | `factor = 0.45` |
| `gaussian_noise` | bruit gaussien additif | `sigma = 12.0` (niveaux 0–255) |
| `blur` | flou gaussien | `sigma = 1.5` px |
| `combined` | assombrissement + flou + bruit | `exposure = 0.65`, `blur_sigma = 1.0`, `noise_sigma = 8.0` |

### 2.2 Traitements évalués (test-time, déclarés)

| Module | Traitements | Définition |
|---|---|---|
| M1 | `none`, `illum_norm`, `median3` | `illum_norm` : normalisation d'illumination dans l'espace LAB (soustraction de la composante basse fréquence de $L^*$, $\sigma = 25$ px, $a/b$ conservés) ; `median3` : filtre médian 3×3 |
| M2 | `raw`, `feature_illum_norm` | `raw` : features de région standard ; `feature_illum_norm` : features recalculées avec $L^*$ normalisée à basse fréquence ($\sigma = 25$ px) avant extraction |

Les traitements sont appliqués à l'évaluation, jamais pour ajuster la banque ni le
seuil (sauf la banque augmentée, qui utilise les images `fit_augmented` perturbées).

## 3. Deux régimes de banque normale

Pour chaque méthode M1 et pour M2 :

| Régime | Images d'ajustement | Rôle |
|---|---|---|
| `clean` | 167 images `fit` MVTec non perturbées | référence |
| `augmented` | 167 images `fit` + 84 images `fit_augmented` = 251 images | couverture élargie du normal |

- Les deux régimes sont évalués sur **exactement le même** jeu d'évaluation
  (`eval_normal` + `eval_defect`), avec les mêmes conditions et traitements.
- Pour M2, `lambda_ref` et les features de région restent ceux du gel M2
  (`configs/seg/m2_freeze.json`, sha256 `a1657a53…`) ; en R1.1, le seuil de
  proposition $\tau_{N3}$ est recalibré **par régime** uniquement sur les
  **28 images `calibration_bases`** (non perturbées MVTec, disjointes des 14
  bases d'évaluation ; 647 régions N2 par régime), avant l'ouverture des
  masques synthétiques R1. En R1 v1.0 archivé, il l'était sur les 42
  `normal_val`, dont les 14 bases d'évaluation (réserve de chevauchement).

### 3.1 Deux seuils distincts : région et image

Le score image M2 est le **maximum** des scores de régions N2 de l'image,
$S_{\text{image}} = \max(S_1, \dots, S_n)$. Ce n'est pas la même statistique
qu'un score de région individuel : même si chaque région a une faible
probabilité de dépasser un seuil donné, la probabilité qu'au moins une des $n$
régions le dépasse augmente avec $n$. Comparer le maximum d'une image à un seuil
calibré sur des scores de régions individuels gonfle donc mécaniquement le taux
d'alerte sur images normales, d'autant plus que le nombre de régions est grand.

Par conséquent, le runner sépare conceptuellement et numériquement :

| Seuil | Calibration sur les 28 images `calibration_bases` | Usage |
|---|---|---|
| $\tau_{\text{region}}$ (`tau_region`) | Q0.95 des scores N2 de **toutes les régions regroupées** | sélection d'une région candidate N3 si score $\ge \tau_{\text{region}}$ |
| $\tau_{\text{image}}$ (`tau_image`) | Q0.95 des **maxima par image** des scores N2 (28 maxima) | alerte image si $S_{\text{image}} \ge \tau_{\text{image}}$ |

Les deux seuils sont calculés par régime (`clean`, `augmented`), sur les mêmes
28 images de calibration disjointes de l'évaluation, avec la même convention
d'interpolation linéaire et la même règle de comparaison $\ge$. Les champs
`tau_region`, `tau_image`, `tau_quantile`, `n_regions`,
`n_regions_at_or_above_tau_region`, `n_calibration_images` et
`n_images_at_or_above_tau_image` sont enregistrés dans `metrics.json`.

Les runs R1.1 archivés (`results/R1_1/`) portent encore un unique `tau_N3`
calibré sur les régions et utilisé pour les deux usages ; cette limite
d'interprétation est ajoutée ici sans modifier leurs fichiers de résultats.
- La banque augmentée n'ajoute que des variantes de sources `fit` : elle ne contient
  aucune source d'évaluation.

## 4. Métriques

| Niveau | Métrique | Agrégation | Traitement |
|---|---|---|---|
| M1 image | AUROC, AP | par condition et par traitement : 14 normales + 42 défauts synthétiques | `none`, `illum_norm`, `median3` |
| M1 pixel | AUROC pixel, AP pixel | pool des 42 images défectueuses de la condition (masques exacts) ; les 14 normales ne sont pas dans le pool pixel | `none`, `illum_norm`, `median3` |
| M2 localisation | AUROC pixel, AP pixel (N1 et N2) | tables de régions des 42 défauts synthétiques de la condition | `raw`, `feature_illum_norm` |
| M2 image (diagnostic) | AUROC normal vs défaut, taux d'alerte à $\tau_{\text{image}}$ | score image = max du score de région N2 ; 14 normales vs 42 défauts | `raw`, `feature_illum_norm` |
| M2 propositions | précision, rappel image, propositions correctes | proposition N3 si score $\ge \tau_{\text{region}}$ et IoU avec le masque exact $\ge 0{,}5$ | `raw`, `feature_illum_norm` |

- Les résultats par condition sont des **courbes de dégradation** : on rapporte
  l'AUROC/AP par condition (`clean` → `dark` → … → `combined`), et le delta
  `augmented − clean` par condition pour l'AUROC image brut.
- Un IC bootstrap est calculé uniquement pour l'AUROC image brut
  (`traitement = none` / `raw`) ; il n'y a pas d'IC pour les autres traitements ni
  pour les métriques pixel.
- **Bootstrap par image source (block bootstrap).** Les 14 bases sources sont
  rééchantillonnées avec remise ; toutes les images d'une base (1 normale + 3 défauts
  synthétiques) sont tirées ou écartées ensemble. Le champ `auroc_ci95` est donc un
  intervalle par bloc, pas par image isolée.
- **Réserves statistiques (R1.1, référence ; R1 v1.0 conservé)** : l'échantillon
  ne contient que **14 bases sources**, donc les IC restent larges et indicatifs ;
  il n'y a pas d'IC pour les métriques pixel ni pour les autres traitements ; un
  petit écart entre conditions ou méthodes ne doit pas être sur-interprété. Pour
  M2, `tau_region` et `tau_image` sont calibrés séparément sur les **28 images
  `calibration_bases`**, disjointes des 14 bases d'évaluation : les taux d'alerte
  et propositions sont mesurés hors calibration, mais sur des images normales non
  perturbées et des défauts synthétiques seulement, avec 28 images de calibration
  (soit 28 maxima pour `tau_image`) ; c'est un diagnostic, pas un point de
  fonctionnement industriel. En v1.0, la calibration portait sur
  les 42 `normal_val` (dont les 14 bases d'évaluation) : les alertes/propositions
  v1.0 portent cette réserve, tandis que les AUROC/AP restent valides.

## 5. Classes de runs et intégration

- Les runs R1 sont enregistrés sous `outputs/runs/R1/<run_id>/` (module `R1`,
  `run_id = R1-<AAAAMMJJ>-<hash>`), avec `config.yaml`, `metadata.json`,
  `metrics.json`, `per_item.csv`, `summary.md`, `log.txt` et `figures/`.
- Dans le runner `src/evaluation/run_robust.py`, ils sont marqués
  `run_class: final` **au sein du benchmark R1** (config R1.1 pré-déclarée
  `configs/robust/r1_1_config.yaml` ; exception explicitée dans
  `specs/EXPERIMENT_PLAN.md` §11 et `docs/REPRODUCIBILITY.md` §4). Ils ne sont
  **jamais** des runs finaux M1 : ils portent
  `statement: perturbed normal and synthetic-defect images; not a sealed M1 test
  result`, `experiment: R1.1-M1`/`R1.1-M2`, `protocol_version: "1.1"` et
  `dataset_id: synth-bottle-robust-v1.1`.
- `metadata.json` enregistre l'isolation : `test_split_opened: false`,
  `m1_test_masks_opened: false`, `m1_official_test_used: false`,
  `robust_synthetic_masks_opened: true` ; `m2_synthetic_masks_opened` vaut `false`
  pour les runs M1 R1 et `true` pour le run M2 R1 (les masques M2 sont la source des
  défauts synthétiques R1). Pour le run M2 R1.1, il enregistre aussi
  `calibration_bases` (28), `n_calibration_bases: 28` et
  `calibration_eval_disjoint: true` ; `metrics.json` porte les mêmes champs et
  les compteurs de calibration (`n_regions: 647`, `n_calibration_images: 28`,
  `calibration_eval_overlap: 0`). Pour les runs postérieurs à la révision
  « deux seuils », `metrics.json` sépare `tau_region` et `tau_image` et
  enregistre les taux d'alerte sous `alert_at_tau_image` ; les preuves R1.1
  archivées conservent `tau_N3` et `alert_at_tau_N3`.
- Les figures prévues par le runner sont par méthode : `image_auroc_clean_vs_augmented.png`,
  `pixel_auroc_clean_vs_augmented.png` ; pour M2 :
  `N2_pixel_auroc_clean_vs_augmented.png`, `N2_image_auroc_clean_vs_augmented.png`.

## 6. État réel au 2026-12-25 (après R1.1)

| Élément | État |
|---|---|
| générateur de données `src/data/synthetic/robustness.py` | présent ; produit par défaut `synth-bottle-robust-v1.1` avec `calibration_bases` |
| configuration `configs/robust/r1_1_config.yaml` | présente (référence R1.1) |
| configuration `configs/robust/r1_config.yaml` | présente (archive v1.0, inchangée) |
| registre `data/registry.yaml` (entrées `synth-bottle-robust-v1` et `synth-bottle-robust-v1.1`) | présentes |
| manifeste `data/manifests/synth-bottle-robust-v1.1.sha256.json` (476 entrées, 770 fichiers, 357 121 octets) | présent |
| manifeste `data/manifests/synth-bottle-robust-v1.sha256.json` (archive) | présent |
| dataset généré `outputs/datasets/synth-bottle-robust-v1.1/` (476 images, 294 masques, 770 PNG, 411 352 745 octets) | présent localement (ignoré par Git) |
| dataset v1.0 généré | présent localement (archive, non modifié) |
| runner `src/evaluation/run_robust.py` | présent ; exige `calibration_bases`, refuse chevauchement |
| tests `tests/test_robustness.py` (9 tests) | présents, suite complète 87 tests verts |
| **runs R1.1** (`outputs/runs/R1/`, 4 runs `final`) | **enregistrés** (`hog-lbp`, `resnet-nn`, `patchcore-lite`, `m2`), copies versionnées dans `results/R1_1/` |
| **runs R1 v1.0** (`outputs/runs/R1/`, 4 runs `final`) | **conservés** (archive), copies versionnées dans `results/R1/` |
| **métriques R1.1** | **mesurées** — résultats, IC indicatifs et limites dans `docs/ROBUSTNESS_RESULTS_R1_1.md` |
| **métriques R1 v1.0** | **conservées** dans `docs/ROBUSTNESS_RESULTS.md` avec réserve de chevauchement sur `tau_N3` |

Les quatre runs R1.1 ont été enregistrés avec `git_dirty: false` depuis l'arbre
propre `7e64136d`, sans accès au test scellé M1 (`test_split_opened: false`,
`m1_test_masks_opened: false`, `m1_official_test_used: false`) ; le statut de R1
est `completed` dans son périmètre synthétique déclaré (14 bases, perturbations
photométriques/flou). Toute citation reste soumise aux limites du §8 et de
`docs/ROBUSTNESS_RESULTS_R1_1.md` §6.

## 7. Commandes

```bash
# 1) régénérer le jeu de robustesse R1.1 et son manifeste (ignoré par Git)
DATA_ROOT=/chemin/data .venv/bin/python -m data.synthetic.robustness \
  --config configs/robust/r1_1_config.yaml

# 2) exécuter un run R1.1 par méthode (M1 puis M2)
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method hog-lbp
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method resnet-nn
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method patchcore-lite
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method m2

# 3) tests du protocole R1
.venv/bin/python -m pytest tests/test_robustness.py -q
```

Les runs complets et le dataset généré restent sous `outputs/` (ignoré par Git)
et se régénèrent par ces commandes ; les manifestes, les configs et les copies
minimales des 4 runs R1.1 (`results/R1_1/`) et des 4 runs v1.0 (`results/R1/`)
sont versionnés. Pour reproduire l'archive v1.0 (avec chevauchement), utiliser
le commit `9161b31` et `configs/robust/r1_config.yaml` : le runner actuel refuse
un manifeste sans `calibration_bases`.

## 8. Limites et réserves

1. **Mesuré seulement dans le périmètre synthétique déclaré.** Les métriques R1.1
   de référence sont copiées dans `results/R1_1/` (R1 v1.0 archivé dans
   `results/R1/`), mais elles ne portent que sur des perturbations
   photométriques/flou de 14 bases ; elles ne valident ni des données réelles
   multi-conditions ni une robustesse industrielle. En v1.0, les taux d'alerte et
   propositions N3 fondés sur `tau_N3` portent en plus la réserve de chevauchement
   calibration/évaluation ; cette réserve est levée en R1.1 pour ces métriques,
   sans changer les AUROC/AP.
2. **Puissance limitée et dépendance intra-base.** 392 images d'évaluation issues de
   14 bases ; le block bootstrap rééchantillonne les 14 bases (et non les images
   isolées), mais 14 bases restent un échantillon petit : IC larges et indicatifs,
   pas de conclusion sur de petits écarts.
3. **Traitements ajoutés à l'évaluation.** `illum_norm`, `median3` et
   `feature_illum_norm` sont des traitements test-time déclarés ; ils ne modifient
   pas les résultats officiels M1/M2 et doivent être rapportés comme tels. En
   particulier, un traitement qui améliore R1 ne modifie pas la méthode M1 évaluée
   sur le test scellé.
4. **Périmètre des perturbations.** Pas de position/rotation/zoom, pas de reflets
   spéculaires, pas de JPEG/compression, pas de variation de cadrage ; seulement
   `dark`, `uneven_light`, `low_contrast`, `gaussian_noise`, `blur`, `combined`.
5. **Une seule perturbation par source `fit` augmentée** (84 copies pour 84 sources
   distinctes, 14 par condition) : c'est une couverture, pas une distribution
   exhaustive ; une augmentation multi-copies ou multi-seeds n'est pas testée.
6. **Pas de stabilité multi-seeds** des runs R1 (même réserve que E4 de M2).
7. **Pas de généralisation** au-delà de `bottle` ; les résultats R1 ne sont pas des
   performances industrielles ni des garanties de production.
