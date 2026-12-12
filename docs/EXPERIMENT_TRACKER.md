# Registre des expériences

**Version :** 1.0 · **Statut :** vide, aucun run exécuté
**Rôle :** registre léger, lisible par un humain, de toutes les expériences. La source
de vérité détaillée reste `outputs/runs/<module>/<run_id>/` ; ce fichier en est
l'index.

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
| — | — | — | — | — | — | — | — | aucun run | — | — |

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
