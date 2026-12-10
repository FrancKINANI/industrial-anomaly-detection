# Architecture

**Version :** 1.0 · **Statut :** cible documentaire (aucun code écrit)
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
  obéit au protocole normal-only (ADR-0002) et au test scellé.
- **Plan pédagogique** : M2–M5. Chaque module démontre un chapitre du cours sur un
  jeu de données qui lui est propre et rend ses propres métriques.

Aucune flèche ne relie M2–M5 à M1. Ce n'est pas un oubli : c'est la garantie que
l'exploration pédagogique ne contamine jamais la mesure scientifique.

Schéma livré : [station-inspection.svg](figures/station-inspection.svg) — version
interactive [station-inspection.html](figures/station-inspection.html).

## 2. Couches

| Couche | Responsabilité | Interdits |
|---|---|---|
| `shared/` | configuration typée, seeds, chemins, journalisation, sauvegarde de runs, visualisation, métriques génériques | aucune dépendance vers un module |
| `data/` | registre de datasets, manifestes, splits déterministes, générateurs synthétiques | ne connaît aucun modèle |
| `det/ seg/ ocr/ vid/ three_d/` | préparation, méthode, scoring du module | ne s'importent pas entre eux |
| `evaluation/` | loaders de test scellés, calcul de métriques, rapports, overlays | seul point d'accès aux masques de test |
| `configs/` | un YAML par run, versionné | aucun chemin absolu machine |
| `tests/` | intégrité des splits, non-fuite, contrats de forme, déterminisme | ne contient pas de données |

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
- Le seuillage est **hors** du détecteur : il appartient à `evaluation/`.

### 3.2 Module pédagogique (M2–M5)

```python
class Experiment(Protocol):
    def build_inputs(self) -> DatasetRef: ...     # dataset_id + manifeste
    def run(self, cfg: dict) -> RunArtifacts: ...  # figures, tables, métriques
    def report(self) -> str: ...                   # section Markdown du rapport
```

Chaque module est autonome : on peut le désactiver sans casser les autres.

### 3.3 Run

Un run est un dossier immuable :

```text
outputs/runs/<module>/<run_id>/
  config.yaml        # copie exacte de la config utilisée
  env.json           # versions, matériel, commit git
  metrics.json       # métriques agrégées
  per_item.csv       # une ligne par image / frame / paire / région
  figures/           # overlays, courbes
  log.txt
```

## 4. Arborescence cible détaillée

```text
src/
  shared/
    config.py          # chargement + validation du YAML
    seeds.py           # numpy, random, torch, cv2
    paths.py           # résolution des chemins relatifs
    runlog.py          # création de run, env.json, horodatage
    metrics.py         # AUROC, AP, IoU, Dice, EPE, RMSE
    viz.py             # overlays, heatmaps, montages
  data/
    registry.py        # dataset_id -> racine, licence, compteurs
    manifest.py        # construction et vérification SHA-256
    splits.py          # split déterministe train/validation
    synthetic/
      conveyor.py      # séquences vidéo à vérité terrain
      stereo.py        # paires rectifiées + disparité connue
      fringes.py       # franges sinusoïdales + carte de hauteur
      tof.py           # profondeur + bruit capteur
      glyphs.py        # templates OCR + variantes bruitées
  det/                 # M1 : hog_lbp_ocsvm.py, resnet_nn.py, patchcore.py
  seg/                 # M2 : slic.py, rag.py, merge.py, quantize.py
  ocr/                 # M3 : templates.py, denoise.py, morphology.py, nn.py
  vid/                 # M4 : background.py, flow.py, tracking.py
  three_d/             # M5 : stereo.py, sfm.py, structured_light.py, tof.py
  evaluation/
    loaders.py         # accès test scellé (unique)
    evaluate_det.py
    evaluate_modules.py
tests/
  test_splits.py
  test_no_leakage.py   # M1.fit ne reçoit jamais un chemin de test
  test_contracts.py
  test_metrics.py
```

## 5. Règles de dépendance

1. `shared/` ne dépend d'aucun module.
2. `src/<module>/` peut importer `shared/` et `data/`, jamais un autre module.
3. `evaluation/` peut importer tous les modules ; l'inverse est interdit.
4. Aucun module ne lit un fichier sous `data/.../test/` en dehors de `evaluation/`.
   Le contrôle est prévu sous forme de test d'import et d'assertion runtime.
5. Les configurations sont validées au chargement (types, bornes, chemins
   existants) ; une valeur inconnue provoque une erreur explicite, pas un défaut
   silencieux.

## 6. Ce qui n'est pas implémenté

Aucun de ces dossiers n'existe encore. Toute affirmation de résultat, de latence
ou de performance serait donc inventée, ce que le projet s'interdit. La
construction suit `ROADMAP.md`, dans l'ordre des dépendances.
