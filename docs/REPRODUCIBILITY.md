# Reproductibilité

**Version :** 3.1 · **Statut :** spécifié ; commandes M1 et M2 en service (§6), R1 préparé non exécuté, M3–M5 prévues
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
- **Exception R1 :** pour le benchmark de robustesse R1 uniquement, `final` désigne
  une exécution de la config R1 pré-déclarée sur le jeu `synthetic_dataset`
  `synth-bottle-robust-v1` (sans test scellé) ; un run R1 `final` n'est jamais un run
  final M1 et n'est jamais combiné aux métriques officielles M1/M2.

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
versionnés. Une CI verte valide la suite unitaire, pas la régénération des runs M1/M2
qui reste locale avec `DATA_ROOT`. Tant que le workflow n'est pas poussé sur le dépôt
distant, aucune exécution CI n'existe : la validation reste locale.

**R1 — robustesse (préparé, non exécuté).** Le jeu `synth-bottle-robust-v1` et son
manifeste se régénèrent par `DATA_ROOT=/chemin/data python -m data.synthetic.robustness` ;
les runs se lancent par `DATA_ROOT=/chemin/data python -m evaluation.run_robust --method hog-lbp`
(ou `resnet-nn`, `patchcore-lite`, `m2`). Aucun run R1 n'est enregistré à ce jour ;
réserve statistique (pseudo-réplication sur 14 bases) dans `docs/ROBUSTNESS_PROTOCOL.md`.

## 7. Checklist avant évaluation finale

- [ ] Compteurs du dataset conformes au manifeste et hash vérifié.
- [ ] Split régénéré deux fois → listes identiques (test automatisé).
- [ ] Aucun `fit()` n'accepte un chemin de test (test automatisé).
- [ ] Config gelée et hashée ; seuils image et pixel issus de la validation normale.
- [ ] `metadata.json` complet : dataset, seed, split, versions, matériel, commit.
- [ ] Trois répétitions d'un run de contrôle donnent des métriques stables à ± la
      tolérance déclarée.
- [ ] Suite `pytest` verte localement (le workflow CI est configuré ; il ne s'exécute
      qu'après push).
- [ ] Une reproduction en environnement propre a été tentée depuis les instructions.
- [ ] Les figures du rapport se régénèrent depuis `outputs/`.
- [ ] Le run est marqué `final` avant l'ouverture L2 du test.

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
