# `results/` — preuves versionnées des runs cités

`outputs/` reste ignoré par Git (runs complets, caches, images et masques
régénérables et volumineux). Ce dossier conserve la **preuve minimale** des runs
cités dans la documentation, afin que chaque chiffre publié soit vérifiable
depuis le dépôt sans télécharger MVTec.

## Contenu

```text
results/
  M1/   <run_id>/   # 9 runs M1 cités : 6 exploratory + 3 final
  M2/   <run_id>/   # 5 runs M2 cités : 1 validation (E2) + 4 final (E1, E3, E4, E5)
  R1/   <run_id>/   # 4 runs R1 final : hog-lbp, resnet-nn, patchcore-lite, m2
  reproducibility/  # requirements.lock, versions, sorties pytest, runs CI
  SHA256SUMS        # empreintes de tous les fichiers de results/
  README.md
```

Chaque dossier `<run_id>/` contient une copie exacte de `config.yaml`,
`metadata.json`, `metrics.json`, `per_item.csv`, `summary.md`, `log.txt` et, le
cas échéant, `figures/` issus de `outputs/runs/<module>/<run_id>/`.

## Intégrité

```bash
cd results && sha256sum -c SHA256SUMS
```

Le manifeste `SHA256SUMS` couvre tous les fichiers du dossier (hors lui-même).

## Règles de lecture

- **Aucun chiffre sans `run_id`.** Un résultat de `docs/M1_RESULTS.md`,
  `docs/M2_RESULTS.md` ou `docs/ROBUSTNESS_RESULTS.md` renvoie à un
  `metrics.json` (et à ses `per_item.csv`) présent ici.
- **Exception `final` R1** : un run `final` R1 est l'exécution de la config
  pré-déclarée `configs/robust/r1_config.yaml` sur `synthetic_dataset`
  (`synth-bottle-robust-v1`) ; ce n'est jamais un run final M1 ni une évaluation
  sur le test scellé. Aucun run R1 ne combine ses métriques avec M1/M2.
- **Étiquettes de jeu** : `real_dataset` (MVTec `bottle`) ou `synthetic_dataset`
  (défauts M2, perturbations R1), reportées dans `metrics.json` et
  `metadata.json`.
- **Runs R1** : `git_dirty: false`, `test_split_opened: false`,
  `m1_test_masks_opened: false`, `m1_official_test_used: false`.
- **Tests logiciels ≠ expériences ML** : `reproducibility/` contient les
  résultats `pytest` (85 tests) et les runs CI ; ils ne valident pas les
  performances ML (voir `docs/EVALUATION.md` §11).

## Régénération

Les commandes sont dans `docs/REPRODUCIBILITY.md` §6, `docs/M1_RESULTS.md` §9,
`docs/M2_RESULTS.md` §8 et `docs/ROBUSTNESS_RESULTS.md` §9. Les datasets
(`data/raw/`, `data/synthetic/`) et les sorties complètes (`outputs/`) ne sont
pas versionnés ; les manifestes et splits sont sous `data/manifests/`, les
configs et gels sous `configs/`.
