# Architecture

**Version :** 3.4 · **Statut :** spécifié ; M1 et M2 implémentés et mesurés (données, M1, M2, évaluation, démo), R1 implémenté et mesuré dans son périmètre synthétique (banc de robustesse v1.0 archivé et R1.1 de référence à calibration disjointe, 4 + 4 runs, résultats dans `docs/ROBUSTNESS_RESULTS.md` et `docs/ROBUSTNESS_RESULTS_R1_1.md`), M3–M5 non créés
**Décisions liées :** [ADR-0001](adr/ADR-0001-perimetre-coeur-et-modules.md),
[ADR-0017](adr/ADR-0017-isolation-des-modules.md)

---

## 1. Vue d'ensemble

Le dépôt héberge **cinq modules indépendants** partageant une infrastructure mince.
Deux plans coexistent et ne se mélangent pas :

```text
                       ┌──────────────────────────┐
                       │  Données (registre)      │
                       │  MVTec · synthétique ·   │
                       │  jeux publics            │
                       └────────────┬─────────────┘
                                    │ dataset_id
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
 ┌──────▼──────┐            ┌───────▼───────┐           ┌───────▼───────┐
 │  M1  DET    │            │  M2  SEG      │           │  M3  OCR      │
 │  cœur       │            │  ch. 1        │           │  ch. 2        │
 └──────┬──────┘            └───────┬───────┘           └───────┬───────┘
        │                           │                           │
 ┌──────▼──────┐            ┌───────▼───────┐           ┌───────▼───────┐
 │  M4  VID    │            │  M5  3D       │           │  Évaluation   │
 │  ch. 3      │            │  ch. 4        │           │  scellée      │
 └─────────────┘            └───────────────┘           └───────────────┘
                                    │
                       ┌────────────▼─────────────┐
                       │  shared/ : config, io,   │
                       │  seeds, run-log, viz     │
                       └──────────────────────────┘
```

- **Plan scientifique** : M1 uniquement. Il produit les résultats du rapport et
  obéit au protocole normal-only (ADR-0002) et au test scellé (L0/L1/L2).
- **Plan pédagogique** : M2–M5. Chaque module démontre un chapitre du cours sur un
  jeu de données qui lui est propre et rend ses propres métriques.

Aucune flèche ne relie M2–M5 à M1. Ce n'est pas un oubli : c'est la garantie que
l'exploration pédagogique ne contamine jamais la mesure scientifique.

**R1 — robustesse** est un banc transverse, pas un module supplémentaire :
`src/evaluation/run_robust.py` réutilise les détecteurs M1 et les données/défauts
synthétiques M2 (`synth-bottle-robust-v1.1` en R1.1 de référence, `synth-bottle-robust-v1`
en v1.0 archivé) sur 14 bases normales et 42 défauts synthétiques × 7 conditions,
sans jamais ouvrir le test scellé M1. En R1.1, `tau_N3` M2 est calibré uniquement sur
28 images `calibration_bases` disjointes des 14 bases d'évaluation. Ses runs
(`outputs/runs/R1/`) ne modifient ni les seuils ni les résultats officiels M1/M2.

Schéma livré : [station-inspection.svg](figures/station-inspection.svg) — version
interactive [station-inspection.html](figures/station-inspection.html).

## 2. Couches et règles d'isolation

L'isolation a trois niveaux (ADR-0017) :

| Niveau | Règle |
|---|---|
| **Protocoles** | strictement isolés : données d'évaluation, seuils, annotations, scores et résultats ne circulent jamais entre modules |
| **Utilitaires** | partagés uniquement via `shared/` : io, config, seeds, métriques génériques, visualisation ; aucun paramètre propre à un module |
| **Images sources** | partage autorisé si déclaré dans `DATA_PROTOCOL.md`, avec protocoles et annotations indépendants |

| Couche | Responsabilité | Interdits |
|---|---|---|
| `shared/` | runs immuables, hash de config, métadonnées (`run.py`) ; cible : config, seeds, viz | aucune dépendance vers un module ; aucun seuil ni résultat de module |
| `data/` | registre, manifestes, splits déterministes, générateurs synthétiques | ne connaît aucun modèle |
| `det/ seg/ ocr/ vid/ three_d/` | préparation, méthode, scoring du module | ne s'importent pas entre eux |
| `evaluation/` | loaders de test scellés, calcul de métriques, rapports, overlays | seul point d'accès aux masques de test M1 |
| `configs/` | un YAML par run, versionné | aucun chemin absolu machine |
| `tests/` | intégrité, non-fuite, contrats, métriques, reproductibilité | ne contient pas de données |

## 3. Contrats

### 3.1 Méthode de détection (M1)

```python
class Detector(Protocol):
    def fit(self, normal_fit_images: Sequence[Path]) -> None: ...
    def score(self, images: Sequence[Image]) -> list[ImageScore]: ...   # score + carte optionnelle
    def metadata(self) -> dict: ...                                      # nom, version, poids, paramètres
```

Règles :

- `fit` n'accepte **que** des chemins de la partition d'ajustement ; il ne reçoit
  jamais la racine du dataset, ni un label, ni un type de défaut, ni un masque.
- `score` retourne un score orienté « plus grand = plus anormal », documenté.
- La carte, si elle existe, est retournée à la résolution native ou avec une
  résolution déclarée et une méthode de remise à l'échelle déclarée.
- Le seuillage est **hors** du détecteur : il appartient à `evaluation/`.
- `metadata()` enregistre la fidélité : `PatchCore-lite` n'est jamais présenté comme
  la reproduction de PatchCore.

### 3.2 Module pédagogique (M2–M5)

```python
class Experiment(Protocol):
    def build_inputs(self) -> DatasetRef: ...     # dataset_id + manifeste
    def run(self, cfg: dict) -> RunArtifacts: ...  # figures, tables, métriques
    def report(self) -> str: ...                   # section Markdown du rapport
```

Chaque module est autonome : on peut le désactiver sans casser les autres. Son
`DatasetRef` ne peut référencer que les `dataset_id` déclarés pour lui dans le
registre.

### 3.3 Run et classes d'expériences

Un run est un dossier immuable, jamais écrasé :

```text
outputs/runs/<module>/<run_id>/
  config.yaml        # copie exacte de la config utilisée
  metadata.json      # dataset_id, hash du manifeste, seed, split, versions, matériel
  metrics.json       # métriques agrégées + IC
  per_item.csv       # une ligne par image / frame / paire / région / caractère
  maps/              # cartes de score ou masques, si applicable
  figures/           # overlays, courbes
  log.txt            # commandes, avertissements, échecs
  summary.md         # table prête à coller dans le rapport
```

`run_id = <module>-<AAAAMMJJ>-<hash_court_config>`. Chaque run déclare une **classe** :

| Classe | Usage | Peut être citée comme résultat ? |
|---|---|---|
| `exploratory` | exploration libre, essais | non |
| `validation` | choix pré-déclarés, calibration de seuil sur le normal | non comme performance de test |
| `final` | config gelée, test scellé, une exécution | oui |
| `reproduction` | ré-exécution d'un `final` pour mesurer la variabilité | oui, comme contrôle |

Une modification motivée par les résultats de test crée un run `exploratory` ; le
`final` d'origine reste la référence.

**Exception R1.** Les runs R1 déclarent `run_class: final` au sein du benchmark R1
(config pré-déclarée `configs/robust/r1_config.yaml`) ; ce sont des runs finaux R1,
jamais des runs finaux M1, et ils ne sont pas combinés aux métriques officielles
M1/M2 (voir `specs/EXPERIMENT_PLAN.md` §11 et `docs/ROBUSTNESS_PROTOCOL.md`).

## 4. Arborescence actuelle et composants prévus

```text
src/
  shared/
    run.py             # RunRecord : runs immuables, hash de config, métadonnées
  data/
    registry.py        # dataset_id -> racine, licence, compteurs, modules
    manifest.py        # construction et vérification SHA-256
    split.py           # split déterministe fit/validation
    access.py          # accès normal-only, garde-fou anti-fuite
    build_manifest.py
    build_split.py
    synthetic/
      m2_defects.py    # défauts + masques exacts sur images normales (M2)
      geom_shapes.py   # formes géométriques 512x512 + labels exacts (M2)
      robustness.py    # perturbations photométriques et banque augmentée (R1)
      # conveyor.py, stereo.py, fringes.py, tof.py, glyphs.py : M3–M5, non créés
  det/                 # M1 : hog_lbp.py, resnet.py, features.py, base.py, factory.py, run_m1.py
  seg/                 # M2 : features.py (SLIC/RAG/fusion/score), quantize.py, run_m2.py, freeze_m2.py, plots.py, common.py
  ocr/                 # M3 : non créé
  vid/                 # M4 : non créé
  three_d/             # M5 : non créé
  evaluation/
    metrics.py         # métriques M1
    m2_metrics.py      # métriques M2 (ASA, UE, compactness, tables de régions)
    freeze.py          # gel des seuils M1
    sealed_eval.py     # unique point d'accès au test M1
    run_robust.py      # runner R1 : robustesse M1 et M2 (sans le test scellé)
  demo/
    detect.py          # démonstration hors ligne
tests/
  test_contracts.py
  test_data_integrity.py
  test_demo.py
  test_features.py
  test_m2_data.py
  test_m2_quantize.py
  test_manifest.py
  test_metrics.py
  test_no_leakage.py
  test_registry.py
  test_resnet.py
  test_robustness.py
  test_run_record.py
  test_seg_core.py
  test_splits.py
configs/
  det/                 # M1 : configs et gel
  seg/                 # M2 : configs et gel
  robust/              # R1 : config pré-déclarée
```

Légende : tout ce qui n'est pas marqué « non créé » existe dans le dépôt. Les seuls
composants prévus mais absents sont `src/ocr/`, `src/vid/`, `src/three_d/` et
`src/data/synthetic/glyphs.py` (M3–M5).

Les sorties complètes des runs restent sous `outputs/runs/` (ignoré par Git, car
volumineux et régénérables). La preuve minimale des runs cités est copiée et
versionnée sous `results/{M1,M2,R1}/<run_id>/` (`config.yaml`, `metadata.json`,
`metrics.json`, `per_item.csv`, `summary.md`, `log.txt`, figures) ; les versions
d'environnement et résultats de tests sont sous
`results/reproducibility/`. Voir `results/README.md`.

## 5. Règles de dépendance

1. `shared/` ne dépend d'aucun module.
2. `src/<module>/` peut importer `shared/` et `data/`, jamais un autre module.
3. `evaluation/` peut importer tous les modules ; l'inverse est interdit.
4. Aucun module ne lit un fichier sous `data/.../test/` ou `ground_truth/` de M1 en
   dehors de `evaluation/`.
5. Les configurations sont validées au chargement (types, bornes, chemins
   existants) ; une valeur inconnue provoque une erreur explicite.
6. Un module ne lit jamais `outputs/runs/` d'un autre module.

## 6. Stratégie de tests

| Test | Ce qu'il vérifie | Moment |
|---|---|---|
| `test_data_integrity` | compteurs, formats, dimensions, appariement image/masque | avant tout run |
| `test_splits` | deux constructions successives identiques ; seed et listes persistés | à chaque modification du split |
| `test_no_leakage` | `fit()` refuse un chemin de test ; aucun accès `test/` hors `evaluation/` | continu |
| `test_contracts` | `fit()`/`score()`/`metadata()` ; direction du score ; forme des cartes | à chaque méthode |
| `test_metrics` | AUROC, AP, IoU, Dice, EPE, RMSE sur des cas connus ; masque vide : Dice exclu (`test_dice_empty_union_is_undefined`) | à chaque modification de `evaluation/metrics.py` ou `evaluation/m2_metrics.py` |
| `test_m2_data` | isolation M2 : aucune référence au test M1 ni à ses masques ; split et manifestes M2 | continu |
| `test_resnet` | extracteur ResNet18, k-center déterministe, PatchCore-lite, 1-NN | à chaque méthode |
| `test_seg_core` | SLIC, RAG, fusion λ, features et score de région, métriques géométriques | à chaque modification de `seg/` |
| `test_m2_quantize` | ablation K-Means : perte de contraste et ΔE | à chaque modification de `seg/quantize.py` |
| `test_robustness` | déterminisme des conditions/traitements, manifestes v1.0/v1.1, sélection des bases, calibration disjointe (28/14, refus du chevauchement), agrégats R1, aucun accès au test M1 | à chaque modification de `synthetic/robustness.py` ou `evaluation/run_robust.py` |
| `test_manifest` | hash, version, licence, dataset_id cohérents | avant tout run |
| `test_features`, `test_registry`, `test_demo`, `test_run_record` | features M1, registre, démo hors ligne, colonnes hétérogènes de `per_item` | à chaque modification du code correspondant |

**Absents (déclarés, pas encore créés)** : `test_reproducibility` (rejeu d'un petit run
avec métriques identiques à la tolérance) et un fichier `test_isolation` dédié —
l'isolation inter-modules est aujourd'hui couverte par `test_no_leakage` et
`test_m2_data`. Les tests de non-fuite et de contrats sont écrits **avant** les
méthodes, pas après.

La suite `pytest` (87 tests) s'exécute localement et en CI GitHub Actions : le
workflow `.github/workflows/ci.yml` (fixtures synthétiques, sans dataset MVTec) a
terminé avec succès sur `5bd74bf` (run `51583645833`), `9161b31` (run
`51625331039`, 85 tests), `7a97009` (run `51676348017`, 85 tests) et le commit R1.1
`6c0d890` (run `51855193046`, 87 tests, 77 s).

### 6.1 Tests logiciels et expériences ML — deux niveaux distincts

| Objet | Ce qui est vérifié | Ce que cela ne prouve pas | Preuve conservée |
|---|---|---|---|
| **Tests logiciels** (`pytest`, 87 tests) | contrats, intégrité des manifestes, non-fuite, métriques sur cas connus, déterminisme des conditions R1, refus de calibration chevauchante, format des runs | aucune performance de détection, aucune robustesse, aucune généralisation industrielle | `results/reproducibility/tests-*.txt`, runs CI (`results/reproducibility/ci-runs.md`) |
| **Expériences ML** (M1, M2, R1 v1.0/R1.1) | valeurs mesurées sur les jeux déclarés, avec seuils gelés, limites et réserves | la CI verte ne rejoue pas ces runs ; R1/R1.1 ne valident que des perturbations synthétiques sur 14 bases | `results/{M1,M2,R1}/` (M1, M2, R1 v1.0 archive) et `results/R1_1/` (R1.1 référence), `M1_RESULTS.md`, `M2_RESULTS.md`, `ROBUSTNESS_RESULTS.md`, `ROBUSTNESS_RESULTS_R1_1.md` |

Une CI verte signifie que le code couvert se comporte comme prévu ; elle ne signifie
ni que le modèle est robuste ni qu'il est prêt pour une ligne de production. La CI
n'exécute ni les expériences ML (M1/M2/R1) ni la génération des données.

## 7. Ce qui est implémenté, ce qui ne l'est pas

Existent aujourd'hui : `src/shared/` (`RunRecord`), `src/data/` (registre, manifeste,
split, accès normal-only, générateurs synthétiques M2 et R1), `src/det/` (M1 : HOG/LBP,
ResNet18 1-NN, PatchCore-lite), `src/seg/` (M2 : SLIC/RAG/fusion, features et score
de région, ablation K-Means, runner E1–E5, gel), `src/evaluation/` (métriques M1,
`m2_metrics.py`, gel, évaluation scellée, runner R1), `src/demo/` (démo hors ligne),
`configs/det/`, `configs/seg/` et `configs/robust/` (configs et gels), `tests/`
(87 tests), `data/manifests/` et `results/` (copie versionnée des preuves des runs cités).
L'extension R1 (robustesse) est implémentée et mesurée dans son périmètre
synthétique déclaré : voir `docs/ROBUSTNESS_RESULTS_R1_1.md` (R1.1 référence),
`docs/ROBUSTNESS_RESULTS.md` (R1 v1.0 archive), `docs/ROBUSTNESS_PROTOCOL.md` et
`docs/STATUS.md`.

Restent spécifiés, non créés : `src/ocr/`, `src/vid/`, `src/three_d/` et leurs
configurations. Toute performance concernant ces modules serait inventée, ce que le
projet s'interdit. La construction suit `ROADMAP.md`, et `STATUS.md` dit ce qui
existe réellement.

## 8. Choix expérimentaux et limites structurelles

L'architecture ci-dessus ne doit pas être lue comme plus complète que le code. Les
limites suivantes sont assumées et documentées dans les résultats :

- **Une seule catégorie** : `bottle` (MVTec AD), avec 167 images normales `fit`,
  42 `normal_val` et 83 images de test officielles (20 normales, 63 défauts) pour M1.
- **M1 sans entraînement from scratch** : extracteurs pré-entraînés gelés (ResNet18
  ImageNet) ; `PatchCore-lite` n'est pas une reproduction de PatchCore.
- **M2 synthétique** : SLIC/RAG/fusion et localisation mesurés sur GT géométrique et
  défauts synthétiques injectés dans des images normales MVTec, pas sur les défauts
  MVTec réels ; M2 n'a jamais lu le test M1.
- **R1 synthétique et limité** : perturbations photométriques/flou de 14 bases
  sources (392 images d'évaluation, 84 copies augmentées) ; pas de position, rotation,
  zoom, reflets ni compression ; ce ne sont pas de nouveaux échantillons
  indépendants, et les IC par bloc restent indicatifs.
- **M3–M5 non implémentés** : aucun résultat ne leur est attribué.
