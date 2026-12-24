# Architecture

**Version :** 3.1 · **Statut :** spécifié ; M1 et M2 implémentés et mesurés (données, M1, M2, évaluation, démo), M3–M5 non créés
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
| `shared/` | configuration typée, seeds, chemins, journalisation, sauvegarde de runs, visualisation, métriques génériques | aucune dépendance vers un module ; aucun seuil ni résultat de module |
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

## 4. Arborescence cible détaillée

```text
src/
  shared/
    config.py          # chargement + validation du YAML
    seeds.py           # numpy, random, torch, cv2
    paths.py           # résolution des chemins relatifs
    runlog.py          # création de run, metadata.json, horodatage
    metrics.py         # AUROC, AP, IoU, Dice, EPE, RMSE
    viz.py             # overlays, heatmaps, montages
  data/
    registry.py        # dataset_id -> racine, licence, compteurs, modules
    manifest.py        # construction et vérification SHA-256
    splits.py          # split déterministe fit/validation
    synthetic/
      m2_defects.py    # défauts + masques exacts sur images normales
      conveyor.py      # séquences vidéo à vérité terrain
      stereo.py        # paires rectifiées + disparité connue
      fringes.py       # franges sinusoïdales + carte de hauteur
      tof.py           # profondeur + bruit capteur
      glyphs.py        # templates OCR + variantes bruitées
  det/                 # M1 : hog_lbp_ocsvm.py, resnet_nn.py, patchcore.py
  seg/                 # M2 : features.py (SLIC/RAG/fusion/score), quantize.py, run_m2.py, freeze_m2.py, plots.py, common.py
  ocr/                 # M3 : templates.py, denoise.py, morphology.py, nn.py
  vid/                 # M4 : background.py, flow.py, tracking.py
  three_d/             # M5 : stereo.py, sfm.py, structured_light.py, tof.py
  evaluation/
    loaders.py         # accès test scellé (unique)
    evaluate_det.py
    evaluate_modules.py
tests/
  test_splits.py
  test_no_leakage.py
  test_contracts.py
  test_metrics.py
  test_data_integrity.py
  test_isolation.py
  test_reproducibility.py
```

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
| `test_metrics` | AUROC, AP, IoU, Dice, EPE, RMSE sur des cas connus | à chaque modification de `shared/metrics.py` |
| `test_metrics_empty_mask` | masque GT vide : AUROC/AP corrects, Dice exclu, surface FP rapportée | continu |
| `test_isolation` | pas d'import croisé ; pas de lecture des runs d'un autre module | continu |
| `test_reproducibility` | petit run rejoué : métriques identiques à la tolérance déclarée | avant livraison |
| `test_manifest` | hash, version, licence, dataset_id cohérents | avant tout run |

Les tests de non-fuite et de contrats sont écrits **avant** les méthodes, pas après.

## 7. Ce qui est implémenté, ce qui ne l'est pas

Existent aujourd'hui : `src/shared/` (`RunRecord`), `src/data/` (registre, manifeste,
split, accès normal-only, générateurs synthétiques M2), `src/det/` (M1 : HOG/LBP,
ResNet18 1-NN, PatchCore-lite), `src/seg/` (M2 : SLIC/RAG/fusion, features et score
de région, ablation K-Means, runner E1–E5, gel), `src/evaluation/` (métriques M1,
`m2_metrics.py`, gel, évaluation scellée), `src/demo/` (démo hors ligne),
`configs/det/` et `configs/seg/` (configs et gels), `tests/` (78 tests) et
`data/manifests/`.

Restent spécifiés, non créés : `src/ocr/`, `src/vid/`, `src/three_d/` et leurs
configurations. Toute performance concernant ces modules serait inventée, ce que le
projet s'interdit. La construction suit `ROADMAP.md`, et `STATUS.md` dit ce qui
existe réellement.
