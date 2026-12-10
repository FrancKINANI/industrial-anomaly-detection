# Reproductibilité

**Version :** 1.0 · **Statut :** spécifié
**Décisions liées :** [ADR-0006](adr/ADR-0006-budget-cpu-first.md),
[ADR-0016](adr/ADR-0016-documentation-francaise.md)

---

## 1. Définition

Un run est reproductible si une personne disposant du dépôt, du dataset placé
conformément à `DATA_PROTOCOL.md` et des versions déclarées obtient les mêmes
métriques à la tolérance près. « Même » signifie : même split, même config, même
seed, mêmes poids, même matériel ou matériel équivalent déclaré.

## 2. Seeds

| Bibliothèque | Réglage |
|---|---|
| Python `random` | `random.seed(seed)` |
| NumPy | `np.random.default_rng(seed)` (générateur explicite, pas l'état global) |
| PyTorch | `torch.manual_seed(seed)` ; `torch.use_deterministic_algorithms(True)` si disponible |
| OpenCV | `cv2.setRNGSeed(seed)` ; k-means initialisé explicitement (k-means++ avec seed) |

`seed = 20260110` par défaut, surchargeable par config, **toujours** écrit dans le
`env.json` du run.

Limites honnêtes :

- le déterminisme bit-à-bit n'est pas garanti sur tous les backends CPU (threads,
  ordre de sommation flottante) ;
- les algorithmes non déterministes (RANSAC, k-means) sont rendus *reproductibles par
  seed*, pas *invariants* ; on vérifie la stabilité par 3 répétitions et on rapporte
  la variabilité.

## 3. Versions

Environnement cible : Python 3.11, `opencv-contrib-python` (SLIC, SGBM, LK),
`scikit-image` (SLIC de secours, visualisation), `scikit-learn` (OC-SVM, métriques),
`torch` + `torchvision` (ResNet18 pré-entraîné), `numpy`, `pandas`, `matplotlib`.

Règles :

- versions **bornées** dans `pyproject.toml` (pas de `latest`) ;
- `env.json` enregistre les versions réellement installées, le système, le CPU, la
  RAM, et l'identifiant du commit Git ;
- l'identifiant des poids ResNet18 est enregistré (source ImageNet, hash ou URL de
  téléchargement) ;
- toute mise à jour de version majeure invalide les comparaisons précédentes : on le
  signale, on ne mélange pas.

## 4. Run

```text
outputs/runs/<module>/<run_id>/
  config.yaml     # copie bit-à-bit de la config d'entrée
  env.json        # versions, matériel, commit, seeds
  metrics.json
  per_item.csv
  figures/
  log.txt
```

`run_id = <module>-<date>-<hash(config)>` ; un run existant n'est jamais écrasé.
Un run « final » est marqué `frozen: true` dans sa config, et plus aucune modification
n'est acceptée après le début de l'évaluation scellée.

## 5. Commandes prévues

```bash
# une fois
python -m src.data.manifest build mvtec-bottle-v1
python -m src.data.splits build mvtec-bottle-v1 --seed 20260110

# M1
python -m src.det.run --config configs/det/hog_lbp_ocsvm.yaml
python -m src.det.run --config configs/det/resnet18_nn.yaml
python -m src.det.run --config configs/det/patchcore.yaml

# évaluation scellée (une seule fois par config gelée)
python -m src.evaluation.evaluate_det --runs outputs/runs/det/<run_id>

# modules
python -m src.seg.run --config configs/seg/slic_rag.yaml
python -m src.ocr.run --config configs/ocr/templates_1nn.yaml
python -m src.vid.run --config configs/vid/background_compare.yaml
python -m src.three_d.run --config configs/three_d/stereo_sgbm.yaml
```

Ces commandes n'existent pas encore ; elles définissent le contrat d'usage.

## 6. Checklist avant évaluation finale

- [ ] Compteurs du dataset conformes au manifeste.
- [ ] Split régénéré deux fois → listes identiques (test automatisé).
- [ ] Aucun `fit()` n'accepte un chemin de test (test automatisé).
- [ ] Config gelée et hashée ; seuil issu de la validation normale.
- [ ] Trois répétitions d'un run de contrôle donnent des métriques stables à
      $\pm$ la tolérance déclarée.
- [ ] `env.json` complet et relu.
- [ ] Une reproduction en environnement propre a été tentée depuis les instructions.
- [ ] Les figures du rapport se régénèrent depuis `outputs/`.

## 7. Ce qui casse la reproductibilité (à éviter)

- Un notebook qui garde un état entre deux exécutions.
- Un paramètre modifié à la main dans le code plutôt que dans la config.
- Un split dépendant de l'ordre du système de fichiers.
- Un seuil choisi « à l'œil » après avoir vu le test.
- Un résultat copié dans le README sans run associé.
- Un dataset mis à jour sans changer de `dataset_id`.

## 8. Ce que ce document ne prétend pas

La reproductibilité bit-à-bit n'est pas garantie sur CPU multi-thread. La
reproductibilité **scientifique** — mêmes données, mêmes choix, mêmes conclusions à
la variabilité déclarée — est l'objectif.
