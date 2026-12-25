# Reproductibilité

**Version :** 3.3 · **Statut :** spécifié ; commandes M1, M2 et R1/R1.1 en service (§6), preuves des runs cités copiées dans `results/`, M3–M5 prévues
**Décisions liées :** [ADR-0004](adr/ADR-0004-split-et-seuil.md),
[ADR-0006](adr/ADR-0006-budget-cpu-first.md)

---

## 1. Définition

Un run est reproductible si une personne disposant du dépôt, du dataset placé
conformément à `DATA_PROTOCOL.md` et des versions déclarées obtient **les mêmes
métriques**, à la tolérance près.

Trois niveaux, à ne pas confondre :

| Niveau | Ce qui est identique | Garantie |
|---|---|---|
| **bit-à-bit** | chaque octet de sortie | non garanti sur CPU multi-thread |
| **numérique** | métriques identiques à la tolérance déclarée | objectif des runs finaux |
| **scientifique** | mêmes données, mêmes choix, mêmes conclusions à la variabilité déclarée | objectif minimal |

Le projet vise le niveau **numérique** quand c'est possible, et déclare sinon la
tolérance observée (par exemple ±0,005 sur un AUROC, ±0,1 px sur une EPE).

## 2. Métadonnées minimales d'un run

Chaque run enregistre, sans exception :

| Catégorie | Champs |
|---|---|
| identification | `run_id`, date UTC, module, méthode, classe (`exploratory`/`validation`/`final`/`reproduction`) |
| données | `dataset_id`, version, hash du manifeste, hash du split, seed, compteurs |
| configuration | copie intégrale du YAML, hash de la config, valeurs de seuil et convention |
| environnement | OS, CPU, RAM, Python, versions des bibliothèques, commit Git |
| poids | identifiant ResNet18, source, hash ou URL ; couches utilisées |
| exécution | commande exacte, durée murale, mémoire max, threads |
| résultats | métriques agrégées, IC, effectifs, sorties par échantillon |
| incidents | avertissements, échecs, valeurs non calculées et raison |

Un run sans `metadata.json` complet n'est pas citable dans le rapport.

## 3. Seeds

| Bibliothèque | Réglage |
|---|---|
| Python `random` | `random.seed(seed)` |
| NumPy | `np.random.default_rng(seed)` (générateur explicite, pas l'état global) |
| PyTorch | `torch.manual_seed(seed)` ; `torch.use_deterministic_algorithms(True)` si disponible |
| OpenCV | `cv2.setRNGSeed(seed)` ; k-means initialisé explicitement (k-means++ avec seed) |

`seed = 20260110` par défaut, surchargeable par config, **toujours** écrit dans
`metadata.json`.

Limites honnêtes :

- le déterminisme bit-à-bit n'est pas garanti sur tous les backends CPU (threads,
  ordre de sommation flottante) ;
- les algorithmes non déterministes (RANSAC, k-means) sont rendus *reproductibles par
  seed*, pas *invariants* : on vérifie la stabilité par 3 répétitions et on rapporte
  la variabilité ;
- une différence de version majeure de bibliothèque invalide la comparaison : on
  documente, on ne mélange pas.

## 4. Structure d'un run

```text
outputs/runs/<module>/<run_id>/
  config.yaml        # copie bit-à-bit de la config d'entrée
  metadata.json      # dataset, hash, seed, split, versions, matériel, commit, classe
  metrics.json       # métriques + IC + effectifs
  per_item.csv       # une ligne par image / frame / paire / région / caractère
  maps/              # cartes de score ou masques si applicable
  figures/           # overlays et courbes
  log.txt            # commande, sorties, avertissements
  summary.md         # table prête à coller
```

- `run_id = <module>-<AAAAMMJJ>-<hash_court_config>` ; un run existant n'est jamais
  écrasé.
- Un run `final` est marqué `frozen: true`, avec la date de gel et le hash de la
  config. Après le début de l'évaluation scellée, plus aucune modification n'est
  acceptée dans ce dossier.
- Un run `reproduction` réutilise la config du `final`, avec un `run_id` distinct.
- **Exception R1/R1.1 :** pour le benchmark de robustesse R1 uniquement, `final`
  désigne une exécution de la config R1.1 pré-déclarée
  (`configs/robust/r1_1_config.yaml`) ou, pour l'archive v1.0,
  `configs/robust/r1_config.yaml`, sur le jeu `synthetic_dataset`
  `synth-bottle-robust-v1.1` (ou `synth-bottle-robust-v1`) sans test scellé ; un run
  R1/R1.1 `final` n'est jamais un run final M1 et n'est jamais combiné aux métriques
  officielles M1/M2. En R1.1, `tau_N3` est calibré sur 28 images `calibration_bases`
  disjointes des 14 bases d'évaluation ; en v1.0, la calibration portait sur les 42
  `normal_val` (réserve de chevauchement sur les alertes/propositions N3).
- **Conservation versionnée.** `outputs/` reste ignoré (images, masques, caches et
  runs complets volumineux). Pour chaque run cité, une copie de la preuve minimale
  est versionnée sous `results/{M1,M2,R1,R1_1}/<run_id>/` : `config.yaml`,
  `metadata.json`, `metrics.json`, `per_item.csv`, `summary.md`, `log.txt` et
  `figures/`. Les configurations et gels canoniques restent sous `configs/`, les
  manifestes sous `data/manifests/`. Les versions de dépendances, les preuves de
  tests et les runs CI sont sous `results/reproducibility/` ; l'intégrité de la
  copie est vérifiable avec `results/SHA256SUMS`.

## 5. Determinisme d'un split

- Noms triés avant tirage ; seed enregistré ; listes persistées avec hash.
- Test automatisé : deux constructions successives donnent des listes identiques.
- Toute modification du split crée une nouvelle version de manifeste.

## 6. Commandes

Commandes réelles pour M1 (exécutées le 2026-12-14) et M2 (exécutées le 2026-12-24) ;
M3–M5 n'ont pas encore de commande.

```bash
# dépendances
uv pip install --python .venv/bin/python -e ".[dev,ml,deep]"

# données (déjà gelées pour M1)
DATA_ROOT=/chemin/data python -m data.build_manifest
DATA_ROOT=/chemin/data python -m data.build_split

# M1 — validation normale (écrit outputs/runs/M1/<run_id>/)
DATA_ROOT=/chemin/data python -m det.run_m1 --method hog-lbp --nu 0.1 --run-class exploratory
DATA_ROOT=/chemin/data python -m det.run_m1 --method resnet-nn --run-class exploratory
DATA_ROOT=/chemin/data python -m det.run_m1 --method patchcore-lite --run-class exploratory

# gel des seuils (écrit configs/det/m1_freeze.json et son .sha256)
python -m evaluation.freeze

# évaluation scellée (vérifie le hash du gel avant de lire le test)
DATA_ROOT=/chemin/data python -m evaluation.sealed_eval

# M2 — split, données synthétiques, gel λ, puis E1–E5
DATA_ROOT=/chemin/data python -m data.build_split --dataset mvtec-bottle-m2-v1 --seed 20260111
DATA_ROOT=/chemin/data python -m data.synthetic.m2_defects
python -m data.synthetic.geom_shapes
DATA_ROOT=/chemin/data python -m seg.run_m2 --experiment e2
python -m seg.freeze_m2
DATA_ROOT=/chemin/data python -m seg.run_m2 --experiment e1
DATA_ROOT=/chemin/data python -m seg.run_m2 --experiment e3
DATA_ROOT=/chemin/data python -m seg.run_m2 --experiment e4
DATA_ROOT=/chemin/data python -m seg.run_m2 --experiment e5

# démonstration hors ligne
DATA_ROOT=/chemin/data python -m demo.detect \
  --image /chemin/data/mvtec/bottle/test/broken_large/000.png --method resnet-nn
```

Le détail, les runs cités et les écarts de protocole sont dans `docs/M1_RESULTS.md`
§7–§9 et `docs/M2_RESULTS.md`.

**Intégration continue :** le workflow `.github/workflows/ci.yml` exécute `pytest`
sur Python 3.12 à chaque push et pull request. Il ne télécharge pas le dataset MVTec
(absent du dépôt) : les tests utilisent des fixtures synthétiques et les manifestes
versionnés. Une CI verte valide la suite unitaire, pas la régénération des runs
M1/M2/R1/R1.1 qui reste locale avec `DATA_ROOT`. Exécutions vérifiées sur le dépôt
distant : runs `51583645833` (succès, 2026-12-24, `5bd74bf`, 85 tests),
`51625331039` (succès, 2026-12-24, `9161b31`, 59 s, 85 tests), `51676348017`
(succès, 2026-12-24, `7a97009`, 58 s, 85 tests) et `51855193046` (succès,
2026-12-25, `6c0d890`, 77 s, 87 tests R1.1). Le journal des runs est conservé dans
`results/reproducibility/ci-runs.md`.

**Environnement propre vérifié.** La suite complète a aussi été exécutée dans un
clone propre du commit `9161b31` avec un venv neuf
(`uv venv` + `uv pip install -e ".[dev,ml]"`, torch CPU résolu en `2.16.0+cpu`) :
85 tests verts (version historique antérieure à R1.1). La suite locale R1.1 compte
87 tests verts (`results/reproducibility/tests-local.txt`). Les versions exactes de
l'environnement local des runs sont dans
`results/reproducibility/requirements.lock` ; les versions résolues en environnement
propre et la sortie de test sont dans `results/reproducibility/`. Cette vérification
ne prétend pas réexécuter les expériences ML ni garantir une égalité numérique
inter-versions.

**R1 — robustesse (exécuté, v1.0 archivé et R1.1 référence).** Le jeu
`synth-bottle-robust-v1.1` et son manifeste se régénèrent par
`DATA_ROOT=/chemin/data python -m data.synthetic.robustness --config configs/robust/r1_1_config.yaml` ;
les quatre runs R1.1 se lancent par
`DATA_ROOT=/chemin/data python -m evaluation.run_robust --config configs/robust/r1_1_config.yaml --method hog-lbp`
(ou `resnet-nn`, `patchcore-lite`, `m2`). Les quatre runs `final` R1.1 sont enregistrés
sous `outputs/runs/R1/` et copiés dans `results/R1_1/` avec `git_dirty: false` depuis
l'arbre propre `7e64136` ; résultats, réserves statistiques (14 bases, block
bootstrap), correction de calibration (`tau_N3` sur 28 images disjointes) et limites
dans `docs/ROBUSTNESS_RESULTS_R1_1.md` et `docs/ROBUSTNESS_PROTOCOL.md`. Les quatre
runs R1 v1.0 restent dans `results/R1/` (`docs/ROBUSTNESS_RESULTS.md`) et se
reproduisent à l'ancien commit `9161b31` avec `configs/robust/r1_config.yaml`.

## 7. Checklist avant évaluation finale

- [x] Compteurs du dataset conformes au manifeste et hash vérifié (tests et
      `validate_dataset`).
- [x] Split régénéré deux fois → listes identiques (test automatisé).
- [x] Aucun `fit()` n'accepte un chemin de test (test automatisé).
- [x] Config gelée et hashée ; seuils image et pixel issus de la validation normale.
- [ ] `metadata.json` complet sur **tous** les runs cités : M2 et R1 enregistrent
      `git_commit` et `git_dirty` ; les runs `final` M1 (2026-12-14) sont antérieurs
      à l'ajout de ces champs — limite déclarée, non reconstituée.
- [ ] Trois répétitions d'un run de contrôle : non exécutées pour M2 et R1/R1.1
      (réserve déclarée, aucun invariant de stabilité n'est revendiqué).
- [x] Suite `pytest` verte localement (87 tests pour R1.1 ; 85 au moment de R1 v1.0),
      en environnement propre au commit `9161b31` (85 tests historiques) et sur
      GitHub Actions (`51625331039` pour 85 tests ; `51855193046` pour les 87 tests
      R1.1 sur `6c0d890`).
- [ ] Reproduction complète des runs ML en environnement propre : seule la suite de
      tests y a été rejouée ; les runs M1/M2/R1 ont été exécutés dans l'environnement
      local documenté.
- [x] Les figures citées sont copiées dans `results/` et régénérables depuis les
      runs/`outputs/`.
- [x] Run marqué `final` avant l'ouverture L2 du test M1 ; exception R1 déclarée
      (§4).

## 8. Ce qui casse la reproductibilité

- Un notebook qui garde un état entre deux exécutions.
- Un paramètre modifié à la main dans le code plutôt que dans la config.
- Un split dépendant de l'ordre du système de fichiers.
- Un seuil choisi « à l'œil » après avoir vu le test.
- Un résultat copié dans le README sans `run_id`.
- Un dataset ou un manifeste mis à jour sans changer de version.
- Une figure retouchée hors du run.

## 9. Ce que ce document ne prétend pas

La reproductibilité bit-à-bit n'est pas garantie sur CPU multi-thread. La
reproductibilité **scientifique** — mêmes données, mêmes choix, mêmes conclusions à
la variabilité déclarée — est l'objectif, et elle est vérifiée par un run
`reproduction`, pas supposée.

## Révision — 2026-12-25 (correction R1.1 et preuves de calibration disjointe)

- **Protocole R1.1.** Le jeu `synth-bottle-robust-v1.1` conserve exactement les mêmes
  770 fichiers PNG (476 images, 294 masques, 411 352 745 octets) que la v1.0, mais
  son manifeste déclare 28 `calibration_bases` disjointes des 14 `eval_bases`
  (union = 42 `normal_val`) ; le runner refuse une calibration manquante,
  chevauchante ou de mauvais compte. Le seuil M2 `tau_N3` est recalculé uniquement
  sur ces 28 images (647 régions par régime) : 1,115582 (propre) et 1,034893
  (augmentée), contre 42 `normal_val` en v1.0.
- **Runs R1.1.** Les quatre runs `final` R1.1 (`R1-20261225-c8f0ba61`,
  `R1-20261225-151832fc`, `R1-20261225-d5a62111`, `R1-20261225-1824b6f0`) sont
  enregistrés depuis l'arbre propre `7e64136` (`git_dirty: false`) et copiés dans
  `results/R1_1/` ; les quatre runs R1 v1.0 restent inchangés dans `results/R1/`.
  Les AUROC/AP indépendants du seuil sont strictement identiques entre v1.0 et
  R1.1 ; seules les métriques dérivées de `tau_N3` changent (précision N3 max
  0,0429 en R1.1 contre 0,0575 en v1.0, rappel max 0,1190 inchangé).
- **Tests et CI.** La suite locale compte 87 tests verts (`pytest`, 27,28 s) et sa
  sortie est dans `results/reproducibility/tests-local.txt` ; la vérification en
  environnement propre de `9161b31` (85 tests historiques) est antérieure à R1.1.
  Le commit R1.1 est revalidé par la CI GitHub Actions au push ; le run est
  consigné dans `results/reproducibility/ci-runs.md`.
- **Réserve v1.0 maintenue.** Les résultats R1 v1.0 ne sont ni écrasés ni
  réinterprétés : la réserve de chevauchement porte sur leurs alertes et
  propositions N3, et renvoie à `docs/ROBUSTNESS_RESULTS.md`.

## Révision — 2026-12-24 (conservation des preuves, tests et R1)

- **Artefacts versionnés.** Les runs complets restent dans `outputs/runs/` (ignoré),
  mais la preuve minimale des runs cités est copiée dans `results/{M1,M2,R1}/` :
  configurations, métadonnées, métriques JSON, `per_item.csv`, résumés, logs et
  figures. `results/SHA256SUMS` permet de vérifier l'intégrité de la copie.
- **Environnement de référence.** `results/reproducibility/requirements.lock` fixe
  les versions de l'environnement local qui a produit les runs (notamment
  `torch==2.9.1+cpu`, `torchvision==0.24.1+cpu`, `numpy==2.5.5`,
  `scikit-learn==1.10.0`, `scikit-image==0.26.0`).
- **Tests et CI.** 85 tests verts localement et dans un venv propre construit depuis
  le commit `9161b31` ; CI GitHub Actions verte sur `5bd74bf` (run `51583645833`) et
  `9161b31` (run `51625331039`). Sorties conservées dans
  `results/reproducibility/`.
- **Séparation des preuves.** Un test vert valide le comportement logiciel ; il ne
  valide pas une performance ML. Les métriques M1/M2/R1 restent des résultats
  expérimentaux avec leurs limites propres (`docs/EVALUATION.md`, §11).
- **R1 exécuté.** Les quatre runs R1 `final` sont enregistrés et copiés dans
  `results/R1/` ; résultats et limites dans `docs/ROBUSTNESS_RESULTS.md`. La
  vérification en environnement propre n'a pas rejoué les runs ML complets.

## Révision — 2026-12-24 (exécution M2)

- Les 5 runs M2 (`M2-20261224-c4d0360b`, `506cea49`, `f8c86967`, `e901076c`,
  `418ea56e`) sont exécutés depuis le commit propre `74fd179` (code M2 inchangé
  depuis `bde81f8`), avec `metadata.json` enregistrant `git_dirty: false` et ce
  commit ; `outputs/runs/M2/`
  n'est pas versionné et se régénère par les commandes du §6.
- **Réserve déclarée** : l'ablation K-Means E4 utilise un seul seed (`20260121`) ;
  la vérification de stabilité sur 3 répétitions prévue au §3 n'a pas été exécutée
  pour M2 et aucun invariant n'est revendiqué. Voir `docs/M2_RESULTS.md` §7.
- Les métriques M2 sont attendues identiques à l'arrondi près sur la même
  installation (numpy/scikit-image/scikit-learn épinglées dans l'environnement) ;
  aucun test de tolérance numérique inter-versions n'a été conduit.
