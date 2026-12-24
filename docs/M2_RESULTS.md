# M2 — Résultats mesurés (segmentation, score par région, fusion)

**Date :** 2026-12-24 · **Statut du module :** `completed` dans son périmètre
synthétique déclaré (réserves et écarts au §7)
**Données :** `real_dataset` = MVTec AD `bottle`, `train/good` seulement (licence
CC BY-NC-SA 4.0, non redistribuée) ; `synthetic_dataset` = jeu géométrique
`synth-seg-geom-v1` (100 images, seed `20260113`) et défauts synthétiques
`mvtec-bottle-m2-v1` (126 images et 126 masques, seed `20260112`).
**Gel :** `configs/seg/m2_freeze.json`, sha256
`a1657a53fdb5ec62df9a1567091af0edc5a3f8f0f9b4f41f5f66a4ca51cbf5d8`
**Split M2 :** 167 images `fit` / 42 `normal_val`, seed `20260111`, fichier
`data/manifests/mvtec-bottle-m2-v1-split.json`.
**Isolation :** M2 ne lit jamais le test M1 ni ses masques ; ses masques de défaut
synthétique sont ouverts seulement après calibration de $\tau_{N3}$ sur les scores
de région des 42 normales de validation.

**Phrase obligatoire :** la localisation est mesurée sur des défauts synthétiques,
pas sur les défauts MVTec.

Ce document ne contient que des chiffres produits par le code des runs listés au §9.
Aucun chiffre n'est arrondi à la main : les valeurs sont celles des `metrics.json`,
arrondies à l'affichage seulement.

---

## 1. Ce qui a été mesuré, et dans quel ordre

| Étape | Run | Ce qui est lu | Ce qui est décidé |
|---|---|---|---|
| E2 — validation | `M2-20261224-c4d0360b` | 42 normales MVTec (`real_dataset`), aucun masque | courbe $N(\lambda)$, compacité, stabilité ; $\lambda_{ref}$ gelé |
| Gel M2 | — | `m2_freeze.json` | $\lambda_{ref}=6{,}0718$, grille de 20 $\lambda$, hash `a1657a53…` |
| E1 — qualité de segmentation | `M2-20261224-506cea49` | 100 images géométriques synthétiques + GT (`synthetic_dataset`) | ASA, UE, compactness sur frontières connues |
| E3 — score de région et localisation | `M2-20261224-f8c86967` | 167 normales `fit` + 42 normales de validation + 126 défauts synthétiques (`synthetic_dataset`) | features 18 dims, banque normale, $\tau_{N3}$ calibré avant ouverture des masques, AUROC/AP, propositions, fusion N1 vs N2 |
| E4 — ablation K-Means | `M2-20261224-e901076c` | 167 normales `fit` + pixels/masques de 126 défauts synthétiques (`synthetic_dataset`) | $\Delta E_{76}$, contraste perdu, inertie $J(K)$ ; jamais entrée du détecteur |
| E5 — coût | `M2-20261224-418ea56e` | 42 normales de validation (`real_dataset`) | temps SLIC, RAG, coupe |

M2 n'utilise que des images normales MVTec `train/good` ; les images sources peuvent
recouper le split M1 (partage d'images normales autorisé et déclaré), jamais ses
annotations, seuils ou résultats. Les 5 runs sont exécutés depuis le commit propre
`74fd179` (code M2 inchangé depuis `bde81f8`), avec `metadata.json` enregistrant
`git_dirty: false`, `git_commit: 74fd179…`, et les drapeaux d'isolation exacts :
`test_split_opened: false` (E2, E3, E4, E5), `m1_test_masks_opened: false` (E3, E4),
`m2_synthetic_masks_opened` ou `m2_synthetic_defect_masks_opened` (`false` pour
E1, E2, E5 ; `true` pour E3 et E4, après calibration de $\tau_{N3}$ pour E3).

### Déroulé opératoire du gel (avant E1/E3/E4)

- **RAG et fusion :** arêtes de voisinage 8 entre régions SLIC ; poids = distance
  euclidienne entre moyennes CIELAB ; fusion union-find des arêtes de poids
  strictement inférieur à $\lambda$.
- **Grille $\lambda$ :** 20 valeurs log-espacées entre le plus petit poids d'arête
  strictement positif et le plus grand poids observés sur les 42 normales de
  validation M2 (aucun masque lu). Poids médian groupé = 4,1592 ; $\lambda_{ref}$ =
  valeur de la grille la plus proche en log = **6,071836** (borne min de grille
  `4.337e-19`, borne max `70,3064`).
- **Features de région (18 dims, N1 et N2) :** moyennes et écarts-types Lab (6),
  gradient Sobel moyen sur la luminance $L$ (1), histogramme LBP uniforme $P=8$,
  $R=1$ sur $L$ en 10 classes normalisé (10), fraction de surface de la région (1).
  Standardisation robuste (médiane, IQR/1,349, clipping $\pm5$) ajustée sur les
  régions des 167 images `fit` ; banque normale = features z-scorées des régions
  `fit` ; score d'une région = distance euclidienne moyenne à ses $k=5$ plus
  proches voisins normaux (sensibilité $k=1$ et $k=10$).
- **Seuil N3 :** $\tau_{N3}=Q_{0{,}95}$ (interpolation linéaire, type 7) des scores
  de région N2 regroupés des 42 normales de validation, calculé avant toute lecture
  des masques synthétiques. Proposition si `score >= tau_N3`.

## 2. E2 — Courbe de fusion et stabilité (`validation`, `real_dataset`)

Run `M2-20261224-c4d0360b` · 42 images normales de validation M2 · aucun masque ·
figure `n_regions_vs_lambda.png`, `compactness_vs_lambda.png`.

| Grandeur | N1 (superpixels SLIC) | N2 (régions fusionnées à $\lambda_{ref}$) |
|---|---|---|
| Nombre de régions par image — moyenne | 243,07 | 23,10 |
| Nombre de régions par image — médiane | 228,0000 | 23,0 |
| Compacité moyenne $4\pi A/P^2$ | 0,3768 | 0,1280 |

Stabilité de la sur-segmentation par rapport au paramètre de compacité SLIC voisin
(meilleur IoU entre régions de l'exécution de référence $m=10$ et de l'exécution
voisine) :

| Voisin $m$ | IoU moyen par région | IoU moyen pondéré par l'aire |
|---|---|---|
| 9 | 0,4217 | 0,6090 |
| 11 | 0,4759 | 0,6444 |

**Lecture.** La fusion réduit le nombre de régions d'un facteur ≈ 10,5 (243 → 23) et
la compacité moyenne chute de 0,377 à 0,128 : les régions fusionnées sont moins
convexes et plus étendues. La stabilité entre paramètres voisins est moyenne en
moyenne par région (IoU 0,42–0,48) mais meilleure en aire pondérée (0,61–0,64) :
les grandes régions sont stables, les petites varient avec le paramètre SLIC.
Cette stabilité porte sur des paramètres voisins, pas sur des seeds (§7).

## 3. E1 — Qualité de segmentation sur GT géométrique (`final`, `synthetic_dataset`)

Run `M2-20261224-506cea49` · 100 images `synth-seg-geom-v1` · 512×512 · masques
exacts connus · figure `segmentation_examples.png`.

| Métrique | N1 | N2 (fusion à $\lambda_{ref}$) |
|---|---|---|
| ASA (IC 95 % bootstrap) | 0,9999 [0,9998–1,0000] | 0,9999 [0,9998–1,0000] |
| Undersegmentation error (IC 95 %) | 0,0011 [0,0003–0,0021] | 0,0011 [0,0003–0,0021] |
| Compacité moyenne (IC 95 %) | 0,4362 [0,4255–0,4470] | 0,4345 [0,4273–0,4414] |
| Nombre de régions — moyenne | 262,89 | 5,61 |
| Nombre de régions — médiane | 264,0000 | 5,0 |

**Lecture.** Sur les formes géométriques synthétiques à frontières lisses, SLIC
épouse presque exactement la vérité terrain (ASA 0,9999, UE 0,0011) et la fusion
ne dégrade pas les frontières (N1 et N2 identiques au pixel près sur ce jeu). E1
valide donc l'implémentation des métriques et la chaîne de segmentation sur un cas
facile, mais **ne discrimine pas** N1 et N2 et ne dit rien de la qualité sur les
textures MVTec réelles. MVTec ne fournit pas de GT objet/part : aucune ASA/UE n'est
revendiquée sur `bottle`.

## 4. E3 — Score de région et localisation (`final`, `real_dataset` + `synthetic_dataset`)

Run `M2-20261224-f8c86967` · modèle normal ajusté sur 167 images `fit`
(40 688 régions N1, 3 999 régions N2 dans les banques) · 42 normales de validation
pour $\tau_{N3}$ (970 régions, 49 au-dessus ou égales au seuil) · 126 défauts
synthétiques (42 `scratch`, 42 `blob`, 42 `tint`) · figures
`fusion_lost_examples.png`, `fusion_preserved_example.png`.

**Phrase obligatoire :** la localisation est mesurée sur des défauts synthétiques,
pas sur les défauts MVTec.

### 4.1 Score pixel : avant (N1) et après fusion (N2)

Scores agrégés sur les 126 images à défaut synthétique (masques exacts) :

| Niveau | AUROC pixel | AP pixel | AUROC par image moyen [IC 95 %] | AP par image moyenne [IC 95 %] |
|---|---|---|---|---|
| N1 — superpixels | 0,9326 | 0,3785 | 0,9049 [0,8820–0,9253] | 0,1990 [0,1549–0,2447] |
| N2 — régions fusionnées | 0,7852 | 0,3115 | 0,6529 [0,6110–0,6981] | 0,1270 [0,0854–0,1691] |

Par type de défaut synthétique (AUROC pixel / AP pixel) :

| Type (42 images) | N1 | N2 |
|---|---|---|
| `scratch` | 0,8583 / 0,0176 | 0,5838 / 0,0003 |
| `blob` | 0,9801 / 0,1214 | 0,7080 / 0,0241 |
| `tint` | 0,9310 / 0,5052 | 0,7922 / 0,3669 |

Sensibilité au nombre de voisins normaux $k$ (AUROC pixel / AP pixel) :

| $k$ | N1 | N2 |
|---|---|---|
| 1 | 0,9330 / 0,3915 | 0,7912 / 0,3132 |
| 5 (principal) | 0,9326 / 0,3785 | 0,7852 / 0,3115 |
| 10 | 0,9299 / 0,3688 | 0,7811 / 0,3111 |

### 4.2 Propositions N3 (région N2 avec score $\ge \tau_{N3}$, IoU $\ge 0{,}5$)

\* Rappel image = fraction d'images de l'ensemble ayant au moins une proposition
correcte (et non rappel au niveau des propositions).

| Sous-ensemble | Propositions | Vraies positives | Fausses positives | Précision | Rappel image* | Images avec une proposition correcte |
|---|---|---|---|---|---|---|
| Global (126 images) | 238 | 13 | 225 | 0,0546 | 0,1032 | 13/126 |
| `scratch` (42) | 62 | 0 | 62 | 0,0000 | 0,0000 | 0/42 |
| `blob` (42) | 65 | 0 | 65 | 0,0000 | 0,0000 | 0/42 |
| `tint` (42) | 111 | 13 | 98 | 0,1171 | 0,3095 | 13/42 |

### 4.3 Ce que la fusion détruit

Comparaison par image du score N2 après fusion par rapport au score N1 avant fusion
(126 défauts synthétiques) :

| Grandeur | Valeur |
|---|---|
| $\Delta$AUROC par image N2 − N1, moyenne [IC 95 %] | −0,2520 [−0,2940 ; −0,2054] |
| $\Delta$AUROC par image N2 − N1, médiane | −0,2195 |
| Plus grandes pertes — `scratch/071.png` | 0,966 → 0,078 |
| Deuxième perte — `scratch/004.png` | 0,972 → 0,132 |
| Meilleur exemple préservé — `blob/039.png` (N2) | 0,9989 |

### 4.4 Diagnostic image et relation taille de défaut / taille de région

Le score image diagnostic (maximum des scores de région N2 d'une image, sans seuil
image calibré) sépare normal-validation et défaut synthétique avec un AUROC de
**0,6699** ; à $\tau_{N3}$ appliqué au maximum, le taux d'alerte est de
0,6429 (27/42) sur les 42 normales de validation et de 0,7857 (99/126) sur
les 126 défauts synthétiques. Ce n'est **pas** une revendication de détecteur image :
aucun seuil image M2 n'est calibré ni revendiqué ; c'est un diagnostic.

| Grandeur | Valeur mesurée |
|---|---|
| Aire du masque de défaut synthétique, médiane [Q25–Q75] | 410,5 px [128,25–3 600,25] |
| Aire des régions N2, médiane [Q25–Q75] | 7 504 px [3 619–18 344] |
| Ratio aire du défaut / aire médiane de région N2 de l'image, médiane | 0,0487 |
| Fraction d'images où le défaut est plus petit que la région N2 médiane | 0,8968 |

**Lecture.** La fusion dégrade la localisation partout (AUROC pixel 0,9326 → 0,7852,
$\Delta$AUROC par image −0,2520 [−0,2940 ; −0,2054]). Les défauts `scratch` et
`blob` perdent presque toute capacité de proposition après fusion (AP 0,0176 → 0,0003
et 0,1214 → 0,0241 ; aucune proposition correcte) : leurs petits masques sont noyés
dans des régions N2 plus grandes, ce que la relation taille de défaut / taille de
région rend explicite. Seuls les défauts `tint`, plus étendus (diamètre de génération 40–120 px ;
aire médiane mesurée 5 301 px contre 115,5 px pour `scratch` et 296 px pour `blob`),
survivent partiellement (rappel N3 0,3095, précision 0,1171). L'AUROC pixel reste élevé pour
N2 (0,7852) alors que l'AP est bas (0,3115) : le fond, majoritaire, est bien classé
et domine l'AUROC ; l'AP sanctionne les régions normales sur-scorées. La carte N2
est une carte en escalier (un score par région), pas une frontière fine. Les
propositions correctes viennent toutes de `tint` : une belle segmentation ne prouve
pas une bonne détection, et la fusion est ici une **perte mesurée**, pas un gain.

## 5. E4 — Ablation K-Means (`final`, `real_dataset` + `synthetic_dataset`)

Run `M2-20261224-e901076c` · K-Means ajusté sur 83 500 pixels LAB échantillonnés
(500 pixels par image `fit` × 167, seed `20260121`, k-means++) · ablation sur les
pixels exacts des 126 défauts synthétiques · jamais utilisée comme entrée du
détecteur · figures `kmeans_delta_e76_vs_k.png`, `kmeans_inertia_vs_k.png`.

| $K$ | Inertie $J(K)$ | $\Delta E_{76}$ moyen (pixels de défaut) | $\Delta E_{76}$ médian | Perte de contraste LAB moyenne |
|---|---|---|---|---|
| 4 | 3 491 663,0 | 16,759 | 15,559 | 12,848 |
| 8 | 1 703 785,1 | 15,837 | 14,312 | 11,496 |
| 16 | 1 039 814,8 | 14,394 | 12,937 | 9,919 |
| 32 | 656 726,8 | 13,094 | 11,883 | 9,096 |

**Lecture.** L'inertie décroît avec $K$, mais même à $K=32$ la quantification
moyenne encore le contraste LAB des pixels de défaut de 9,10 unités et l'écart
$\Delta E_{76}$ moyen reste de 13,09. Ces pertes sont mesurées sur des pixels de
défauts synthétiques : la quantification n'est pas neutre pour l'inspection, ce qui
justifie qu'elle reste une ablation et jamais une entrée du détecteur. Limite :
un seul seed (réserve §7), pas de test de stabilité multi-seeds.

## 6. E5 — Coût SLIC + RAG + coupe (`final`, `real_dataset`)

Run `M2-20261224-418ea56e` · 42 images normales de validation M2 · mesure
single-thread par image, 1 image d'échauffement exclue · machine 4 vCPU, Linux
x86_64, Python 3.12.14 · faisabilité seulement.

| Opération | Médiane (ms) | p95 (ms) |
|---|---|---|
| SLIC | 1 490,1 | 1 536,7 |
| Construction RAG (LAB) | 75,8 | 87,0 |
| Coupe à $\lambda_{ref}$ | 37,5 | 43,0 |
| Total par image | 1 605,1 | 1 654,4 |

Le total est la médiane des sommes par image, pas la somme des médianes
(1 490,1 + 75,8 + 37,5 = 1 603,4 ms). SLIC domine le coût (~93 %).

## 7. Limites, réserves et écarts de protocole déclarés

1. **Périmètre synthétique.** ASA, UE, compactness de E1 sont mesurées sur 100
   formes géométriques lisses (`synthetic_dataset`), pas sur MVTec ; la localisation
   de E3 et l'ablation E4 portent sur 126 défauts synthétiques injectés dans 42
   normales MVTec. Aucune conclusion n'est tirée sur les défauts MVTec réels, ni sur
   d'autres catégories que `bottle`, ni sur le test M1 (jamais lu par M2).
2. **E1 non discriminant.** Sur ces formes lisses, N1 et N2 donnent des frontières
   identiques au pixel ; E1 valide l'implémentation, pas l'effet de la fusion.
3. **AUROC vs AP.** L'AUROC pixel élevé de N2 (0,7852) est dominé par le fond ;
   l'AP bas (0,3115) et le rappel N3 (0,1032) montrent la faiblesse réelle de la
   localisation après fusion. La carte N2 est en escalier.
4. **Stabilité E2.** Mesurée par IoU entre paramètres de compacité SLIC voisins
   ($m=9$ et $m=11$ contre $m=10$), pas entre seeds : écart au libellé du plan
   d'expérience, consigné dans `specs/EXPERIMENT_PLAN.md` (révision du 2026-12-24).
5. **K-Means E4.** Un seul seed (`20260121`) : la vérification de stabilité sur
   3 répétitions prévue par `REPRODUCIBILITY.md` §3 / ADR-0008 n'a pas été executée ;
   c'est une réserve déclarée, pas une preuve d'invariance.
6. **Définitions ASA/UE corrigées.** La version 3.0 de `EVALUATION.md` §4 était
   dégénérée pour UE et instable pour ASA ; les définitions standard ont été
   implémentées dans `src/evaluation/m2_metrics.py` et consignées par révision
   datée du 2026-12-24 avant publication des valeurs E1.
7. **Échantillon.** 42 images normales de base × 3 types = 126 défauts synthétiques ;
   les IC bootstrap (1 000 rééchantillonnages) ne remplacent pas un jeu de test
   indépendant à grande échelle.
8. **Non-usage des masques M1.** Les runs M2 enregistrent les drapeaux d'accès :
   `test_split_opened: false` (E2, E3, E4, E5), `m1_test_masks_opened: false`
   (E3, E4), `m2_synthetic_masks_opened` ou `m2_synthetic_defect_masks_opened`
   (`false` pour E1, E2, E5 ; `true` pour E3 et E4 ; E3 ajoute
   `masks_opened_after_tau_n3_calibration: true`). E1 ne lit que le jeu
   géométrique synthétique. Un test unitaire (`tests/test_m2_data.py`) interdit
   toute référence au test M1 ou à ses masques dans `src/seg`,
   `src/data/synthetic` et `src/evaluation/m2_metrics.py`.
9. **Coût E5.** Mesuré sur 4 vCPU, un thread, une seule exécution après échauffement :
   faisabilité seulement, pas une comparaison matérielle.

## 8. Commandes de reproduction

Depuis la racine du dépôt, avec le dataset MVTec placé sous `$DATA_ROOT` :

```bash
.venv/bin/python -m pytest -q                     # 78 tests M1/M2 (85 avec R1)

# M2 — split, données synthétiques, gel λ, puis E1–E5
DATA_ROOT=/chemin/data .venv/bin/python -m data.build_split --dataset mvtec-bottle-m2-v1 --seed 20260111
DATA_ROOT=/chemin/data .venv/bin/python -m data.synthetic.m2_defects
.venv/bin/python -m data.synthetic.geom_shapes
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e2
.venv/bin/python -m seg.freeze_m2
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e1
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e3
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e4
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e5
```

- Le split et les manifestes M2 sont versionnés ; les images/masques générés
  (`outputs/datasets/mvtec-bottle-m2-v1/`, `data/synthetic/geom/`) et les sorties de
  travail (`outputs/runs/M2/`, `outputs/figures_m2/`) sont ignorés par Git et
  régénérés par ces commandes. La preuve minimale des 5 runs M2 est copiée et
  versionnée dans `results/M2/`.
- Un `run_id` est dérivé de l'expérience, de la config, du hash de gel et de la date
  UTC : le rejouer un autre jour crée un nouveau `run_id` sans écraser le précédent.
- Le gel `configs/seg/m2_freeze.json` versionné n'est pas régénéré : `freeze_m2`
  refuse d'écraser un gel existant. Si on le régénère après E2, les champs
  scientifiques ($\lambda_{ref}$, grille, hashes) sont identiques, mais le champ
  `created_utc` change le sha256 du fichier.

## 9. Runs M2 et figures

| run_id | classe | expérience | dataset(s) et étiquettes | durée | figures |
|---|---|---|---|---|---|
| `M2-20261224-c4d0360b` | `validation` | E2 — courbe de fusion et stabilité | `mvtec-bottle-m2-v1` (`real_dataset`, normales seules) | 280,8 s | `n_regions_vs_lambda.png`, `compactness_vs_lambda.png` |
| `M2-20261224-506cea49` | `final` | E1 — qualité de segmentation | `synth-seg-geom-v1` (`synthetic_dataset`) | 53,6 s | `segmentation_examples.png` |
| `M2-20261224-f8c86967` | `final` | E3 — score de région, localisation, fusion | `mvtec-bottle-m2-v1` (images `real_dataset`, défauts/masques `synthetic_dataset`) | 467,8 s | `fusion_lost_examples.png`, `fusion_preserved_example.png` |
| `M2-20261224-e901076c` | `final` | E4 — ablation K-Means | `mvtec-bottle-m2-v1` (images fit `real_dataset`, pixels/masques `synthetic_dataset`) | 29,4 s | `kmeans_delta_e76_vs_k.png`, `kmeans_inertia_vs_k.png` |
| `M2-20261224-418ea56e` | `final` | E5 — coût SLIC+RAG+coupe | `mvtec-bottle-m2-v1` (`real_dataset`, normales seules) | ≈ 79,9 s (horodatage) | — |

Chaque dossier `outputs/runs/M2/<run_id>/` contient `config.yaml`,
`metadata.json`, `metrics.json`, `per_item.csv`, `summary.md` et `log.txt` ; les
runs E1–E4 contiennent en plus `figures/`, dont les images sont aussi copiées dans
`outputs/figures_m2/<run_id>/`. Les durées E1–E4 sont les durées `done ... in ... s`
des `log.txt` ; celle de E5 est l'intervalle entre la création du dossier et
l'écriture de `metadata.json` (aucune durée n'est écrite dans son `metrics.json`).
`outputs/` n'est pas versionné mais régénérable par le §8 ; la copie minimale
versionnée des runs cités est sous `results/M2/`.
