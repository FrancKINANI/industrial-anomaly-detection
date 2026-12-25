# Reproductibilité — versions, tests, CI

Ce dossier conserve les éléments qui encadrent les résultats expérimentaux ;
il ne contient pas de métriques ML (elles sont sous `results/{M1,M2,R1,R1_1}/`).

| Fichier | Contenu |
|---|---|
| `requirements.lock` | Versions exactes de l'environnement local qui a produit les runs M1/M2/R1 v1.0 et R1.1 (`uv pip freeze` du `.venv` du projet, `-e .` pour le projet) |
| `clean-env-freeze.txt` | Versions résolues dans le venv neuf de vérification (`git archive` du commit `9161b31`, `uv` sur Python 3.12) |
| `tests-local.txt` | Sortie de `pytest -o addopts="" -q` dans le `.venv` local (87 tests, R1.1 inclus, 2026-12-25 ; 85 tests au moment de R1 v1.0) |
| `tests-clean-env.txt` | Sortie de `pytest` dans le venv propre du commit `9161b31` (85 tests, historique antérieur à R1.1) |
| `tests-lock-env.txt` | Sortie de `pytest` dans un venv neuf installé avec `requirements.lock` au commit `9161b31` (85 passed in 45.28s, historique) |
| `ci-runs.md` | Runs GitHub Actions vérifiés (IDs, commits, horaires, conclusion) |

## Commandes de vérification

```bash
# Environnement de référence des runs (local)
.venv/bin/python -m pytest -o addopts="" -q

# Vérification en environnement propre depuis un archive du commit
git archive 9161b31 | tar -x -C /tmp/clean-check
cd /tmp/clean-check && uv venv .venv
uv pip install --python .venv/bin/python --extra-index-url https://download.pytorch.org/whl/cpu \
  -r /chemin/vers/results/reproducibility/requirements.lock
.venv/bin/python -m pytest -o addopts="" -q

# CI distante
gh run view 51625331039 --json status,conclusion,headSha
```

Le venv propre et le venv `requirements.lock` installent tous deux le paquet en
mode éditable depuis la racine du dépôt (`-e .` dans `requirements.lock`) ; il
faut donc lancer `uv pip install ... -r requirements.lock` depuis la racine.

## Limites déclarées

- **Reproduction complète des runs ML en environnement propre : non exécutée.**
  La suite de tests a été rejouée en environnement propre et via
  `requirements.lock` (85 tests au commit `9161b31`, avant R1.1) ; les runs
  M1/M2/R1/R1.1 ont été produits dans l'environnement local
  `requirements.lock`. Aucune égalité numérique inter-versions n'est
  revendiquée (les versions propres diffèrent, ex. torch `2.16.0+cpu`).
- **Tests logiciels ≠ expériences ML.** Une CI verte ou 87 tests verts valident
  contrats, non-fuite, formules et déterminisme du code couvert, pas la
  performance de détection ni la robustesse (voir `docs/EVALUATION.md` §11).
- **CI sans dataset MVTec.** La CI ne télécharge pas MVTec (licence
  non-redistribution) et n'exécute ni `data.build_manifest`, ni les runs
  M1/M2/R1/R1.1.
- **Trois répétitions de stabilité** : non exécutées pour M2 et R1/R1.1 (réserve
  déclarée dans `docs/REPRODUCIBILITY.md`, `docs/ROBUSTNESS_RESULTS.md` et
  `docs/ROBUSTNESS_RESULTS_R1_1.md`).
