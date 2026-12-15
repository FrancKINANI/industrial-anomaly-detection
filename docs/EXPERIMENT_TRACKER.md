# Registre des expériences

**Version :** 1.4 · **Statut :** 6 runs `exploratory` (validation normale) + 3 runs `final` (L2) ; seuils gelés avant L2
**Rôle :** registre léger, lisible par un humain, de toutes les expériences. La source
de vérité détaillée reste `outputs/runs/<module>/<run_id>/` ; ce fichier en est
l'index. Ce registre est versionné ; les dossiers de runs ne le sont pas — voir §3.1
pour distinguer une ligne du registre de la disponibilité des preuves.

---

## 1. Règles

1. **Une ligne par run**, dès qu'un run produit des métriques ou une figure.
2. `run_id` est unique et ne change jamais : `<module>-<AAAAMMJJ>-<hash_court_config>`.
3. Une ligne de résultat n'est **jamais modifiée** : on ajoute une ligne pour un
   nouveau run. Une correction se fait par un run `reproduction` et une note.
4. La colonne `classe` utilise exactement : `exploratory`, `validation`, `final`,
   `reproduction`.
5. La colonne `conclusion` dit ce que le run autorise à conclure, pas ce qu'on espère.
6. Un run `exploratory` n'est jamais cité comme résultat dans le rapport.
7. Les paramètres numériques vivent dans la config du run, pas dans ce tableau.

## 2. Colonnes

| Colonne | Contenu |
|---|---|
| `run_id` | identifiant unique |
| `date` | date UTC de fin de run |
| `module` | M1–M5 |
| `classe` | `exploratory` / `validation` / `final` / `reproduction` |
| `méthode` | nom exact, y compris `PatchCore-lite` |
| `dataset_id` | identifiant du registre de données |
| `seed` | seed effectif |
| `config_hash` | hash court de la config |
| `métrique principale` | valeur + unité + effectif, pas un adjectif |
| `conclusion` | ce que le run établit, dans sa limite |
| `statut` | `ok`, `partial`, `failed` |

## 3. Tableau

| run_id | date | module | classe | méthode | dataset_id | seed | config_hash | métrique principale | conclusion | statut |
|---|---|---|---|---|---|---|---|---|---|---|
| `M1-20261214-b74e4576` | 2026-12-14 | M1 | `exploratory` | HOG+LBP + OC-SVM, nu=0,1 | `mvtec-bottle-v1` | 20260110 | `b74e4576` | score image validation : moyenne 1,881, Q0,95 = 4,259 (n = 42 normales) | distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-595447c6` | 2026-12-14 | M1 | `exploratory` | HOG+LBP + OC-SVM, nu=0,05 | `mvtec-bottle-v1` | 20260110 | `595447c6` | score image validation : moyenne 0,589, Q0,95 = 1,674 (n = 42) | distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-8cd03da9` | 2026-12-14 | M1 | `exploratory` | HOG seul + OC-SVM, nu=0,1 | `mvtec-bottle-v1` | 20260110 | `8cd03da9` | score image validation : moyenne 1,577, Q0,95 = 3,402 (n = 42) | ablation : distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-18398413` | 2026-12-14 | M1 | `exploratory` | LBP seul + OC-SVM, nu=0,1 | `mvtec-bottle-v1` | 20260110 | `18398413` | score image validation : moyenne 5,508, Q0,95 = 13,726 (n = 42) | ablation : distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-e58eca85` | 2026-12-14 | M1 | `exploratory` | ResNet18 gelé + banque 1-NN (20 000 patches) | `mvtec-bottle-v1` | 20260110 | `e58eca85` | score image validation : moyenne 0,0505, Q0,95 = 0,0815 (n = 42) | distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-32c8f3cf` | 2026-12-14 | M1 | `exploratory` | PatchCore-lite (ResNet18), coreset 1 % = 1 710 patchs | `mvtec-bottle-v1` | 20260110 | `32c8f3cf` | score image validation : moyenne 0,0586, Q0,95 = 0,0686 (n = 42) | distribution normale seulement ; aucun résultat de test | `ok` |
| `M1-20261214-3108dfa4` | 2026-12-14 | M1 | `final` | HOG+LBP + OC-SVM, nu=0,1, gel `23603f59` | `mvtec-bottle-v1` | 20260110 | `3108dfa4` | AUROC image 0,940 [0,872–0,984] ; AP 0,980 ; rappel 49/63 au seuil ; pixel AUROC 0,753, Dice 0,184 | features locales suffisantes pour classer, insuffisantes pour localiser ; 14 défauts manqués (8 `contamination`, 6 `broken_small`) | `ok` |
| `M1-20261214-b7b25d6d` | 2026-12-14 | M1 | `final` | ResNet18 gelé + 1-NN, gel `23603f59` | `mvtec-bottle-v1` | 20260110 | `b7b25d6d` | AUROC image 1,000 ; AP 1,000 ; rappel 63/63 ; 1 fausse alerte ; pixel AUROC 0,980, Dice 0,399 | séparation image quasi parfaite sur `bottle` ; localisation grossière (grille 32×32 interpolée) | `ok` |
| `M1-20261214-8a553e63` | 2026-12-14 | M1 | `final` | PatchCore-lite (ResNet18), coreset 1 %, gel `23603f59` | `mvtec-bottle-v1` | 20260110 | `8a553e63` | AUROC image 1,000 ; AP 1,000 ; rappel 63/63 ; 2 fausses alertes ; pixel AUROC 0,979, Dice 0,379 | non distinguable de la banque complète (Spearman 0,992) ; gain mesuré = latence 231 ms vs 572 ms | `ok` |

### 3.1 Registre et disponibilité des preuves

Une ligne de ce tableau est une **déclaration versionnée** : `run_id`, hash court de
config, métrique principale, conclusion. Elle ne garantit pas que le dossier détaillé
du run est présent dans le dépôt.

| Élément | Versionné dans Git | Présent localement (sortie de run) | Régénérable par |
|---|---|---|---|
| ligne du registre (ce fichier) | oui | — | — |
| `configs/`, `configs/det/m1_freeze.json` + `.sha256` | oui | — | — |
| `docs/M1_RESULTS.md` (tableaux, analyse d'erreurs) | oui | — | — |
| `outputs/runs/M1/<run_id>/` : `config.yaml`, `metadata.json`, `metrics.json`, `per_item.csv`, `summary.md`, `log.txt`, `figures/` | **non** (`outputs/` est ignoré) | oui pour les 9 runs M1, sur la machine de l'auteur | commandes de `docs/M1_RESULTS.md` §9 |
| figures d'overlays citées dans `M1_RESULTS.md` §5 | **non** | oui, sous `outputs/runs/M1/<run_id>/figures/` | `python -m evaluation.sealed_eval` |

Conséquence à écrire partout où un chiffre est cité : le **registre** atteste qu'un
run a été exécuté et ce qu'il a conclu ; la **preuve détaillée** (métriques brutes,
`per_item.csv`, overlays) existe localement et se régénère par le code versionné,
mais n'est pas transportée par le dépôt. Un lecteur du dépôt seul peut rejouer les
commandes pour l'obtenir ; il ne peut pas la consulter sans les rejouer.

## 4. Exemple de ligne (fictive, à ne pas citer)

> `M1-20260120-a1b2c3d4` · 2026-01-20 · M1 · `validation` · HOG/LBP + OC-SVM ·
> `mvtec-bottle-v1` · 20260110 · `a1b2c3d4` · AUROC image = 0,00 (n = 42 normales,
> validation) · « la configuration A produit des scores séparables sur la validation
> normale ; aucun résultat de test » · `ok`

Cet exemple est **inventé** et ne doit jamais apparaître comme un résultat.

## 5. Liens

- `docs/STATUS.md` — état par module.
- `docs/REPRODUCIBILITY.md` — contenu obligatoire d'un run.
- `docs/EVALUATION.md` — conventions de métriques et de seuils.
- `specs/EXPERIMENT_PLAN.md` — protocoles et classes d'expériences.
