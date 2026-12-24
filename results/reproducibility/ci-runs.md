# Runs d'intégration continue vérifiés

Workflow : `.github/workflows/ci.yml` (GitHub Actions, `ubuntu-latest`,
Python 3.12, installation CPU-only de torch/torchvision, `pytest` sur fixtures
synthétiques ; aucun téléchargement du dataset MVTec, aucune exécution des runs
M1/M2/R1).

| Run | Commit | Événement | Début (UTC) | Fin (UTC) | Durée | Conclusion | URL |
|---|---|---|---|---|---|---|---|
| `51583645833` | `5bd74bfdabae30071f4dac5ad307ba8368621766` | push | 2026-12-24T12:19:49Z | 2026-12-24T12:21:07Z | 78 s | success | https://github.com/FrancKINANI/industrial-anomaly-detection/actions/runs/51583645833 |
| `51625331039` | `9161b31784d1a38fafcc9cab85fcc5bf37b7f66c` | push | 2026-12-24T16:31:06Z | 2026-12-24T16:32:05Z | 59 s | success | https://github.com/FrancKINANI/industrial-anomaly-detection/actions/runs/51625331039 |

Étapes du job `tests` (toutes `success`, deux runs) : `Set up job`,
`actions/checkout@v4`, `actions/setup-python@v5`, `Install CPU-only torch`,
`Install project and test dependencies`, `Cache torch hub weights`,
`Run test suite`, puis les étapes post.

Commande vérifiée localement : `gh run view <run_id> --json ...` le 2026-12-24.
Ce que la CI valide : la suite `pytest` (85 tests) s'exécute et passe sur un
arbre propre sans dataset MVTec. Ce qu'elle ne valide pas : la régénération des
runs M1/M2/R1 ni aucune performance de détection ou robustesse (voir
`docs/EVALUATION.md` §11).
