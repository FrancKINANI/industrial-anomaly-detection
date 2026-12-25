# Runs d'intégration continue vérifiés

Workflow : `.github/workflows/ci.yml` (GitHub Actions, `ubuntu-latest`,
Python 3.12, installation CPU-only de torch/torchvision, `pytest` sur fixtures
synthétiques ; aucun téléchargement du dataset MVTec, aucune exécution des runs
M1/M2/R1/R1.1).

| Run | Commit | Événement | Début (UTC) | Fin (UTC) | Durée | Conclusion | URL |
|---|---|---|---|---|---|---|---|
| `51583645833` | `5bd74bfdabae30071f4dac5ad307ba8368621766` | push | 2026-12-24T12:19:49Z | 2026-12-24T12:21:07Z | 78 s | success | https://github.com/FrancKINANI/industrial-anomaly-detection/actions/runs/51583645833 |
| `51625331039` | `9161b31784d1a38fafcc9cab85fcc5bf37b7f66c` | push | 2026-12-24T16:31:06Z | 2026-12-24T16:32:05Z | 59 s | success | https://github.com/FrancKINANI/industrial-anomaly-detection/actions/runs/51625331039 |
| `51676348017` | `7a97009bae55d4ca7cda322f67a97347cd0d3730` | push | 2026-12-24T22:13:20Z | 2026-12-24T22:14:18Z | 58 s | success | https://github.com/FrancKINANI/industrial-anomaly-detection/actions/runs/51676348017 |
| `51855193046` | `6c0d8904a0f2a9d5766a008023de08f708f96086` | push | 2026-12-25T22:08:16Z | 2026-12-25T22:09:33Z | 77 s | success | https://github.com/FrancKINANI/industrial-anomaly-detection/actions/runs/51855193046 |

Les deux premiers runs valident 85 tests (avant R1.1) ; le run `51855193046`
valide la suite R1.1 (87 tests) sur le commit qui versionne les résultats et la
documentation R1.1.

Étapes du job `tests` (toutes `success`, quatre runs) : `Set up job`,
`actions/checkout@v4`, `actions/setup-python@v5`, `Install CPU-only torch`,
`Install project and test dependencies`, `Cache torch hub weights`,
`Run test suite`, puis les étapes post.

Commandes vérifiées localement : `gh run view <run_id> --json ...` les
2026-12-24 et 2026-12-25. Ce que la CI valide : la suite `pytest` (87 tests pour
R1.1) s'exécute et passe sur un arbre propre sans dataset MVTec. Ce qu'elle ne
valide pas : la régénération des runs M1/M2/R1/R1.1 ni aucune performance de
détection ou robustesse (voir `docs/EVALUATION.md` §11).
