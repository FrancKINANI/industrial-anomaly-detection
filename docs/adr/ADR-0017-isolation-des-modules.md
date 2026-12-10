# ADR-0017 — Isolation des modules et registre de données

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** dépôt entier
- **Lié à :** ADR-0001, ADR-0002, `docs/ARCHITECTURE.md`

## Contexte

Cinq modules cohabitent. Sans règle explicite, le premier script écrit importera le
second, un seuil circulera d'un module à l'autre, et un module pédagogique finira par
lire le test scellé « juste pour vérifier ». C'est exactement le type de couplage qui
rend un résultat inattribuable.

## Décision

1. **Aucun import croisé** entre `src/<module>/`. Seuls `shared/` et `data/` sont
   partagés.
2. **Un registre de données** (`data/registry.yaml`) associe chaque `dataset_id` à
   une racine, une licence, des compteurs et un manifeste. Aucun chemin n'est écrit
   en dur dans un module.
3. **Un dossier de sortie par module** (`outputs/runs/<module>/`) : pas de fichier
   partagé, pas d'écrasement.
4. **Le test scellé n'est accessible qu'à `evaluation/`** ; le loader est le seul
   code autorisé à ouvrir `test/` et `ground_truth/`.
5. **Trois garde-fous** :
   - test d'import : `src/det` ne peut pas importer `src/evaluation` ;
   - test de contrat : `fit()` refuse un chemin hors partition d'ajustement ;
   - test de config : un module ne peut pas référencer le `dataset_id` d'un autre
     sans déclaration explicite.
6. **Les métriques ne sont jamais partagées** : un module peut réutiliser une
   fonction de `shared/metrics.py`, jamais un résultat calculé par un autre module.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Monolithe unique | simple à écrire | couplage, résultats inattribuables | rejeté |
| Packages séparés avec dépendances | très propre | sur-ingénierie pour un projet étudiant | rejeté |
| Modules + `shared/` mince | isolation suffisante, coût faible | discipline à tenir | **retenu** |

## Conséquences

**Positives**

- Un module peut être supprimé ou laissé incomplet sans casser le reste.
- L'attribution d'un résultat à une méthode est garantie par construction.
- La fuite de test devient une erreur détectable, pas un risque diffus.

**Négatives et coûts**

- Duplication assumée de petits utilitaires (chargement d'image, affichage).
- Les tests de garde-fou doivent être écrits tôt, avant que la tentation n'apparaisse.
- Un peu plus de fichiers de configuration.

## Critères de révision

- Si deux modules ont réellement besoin du même composant non trivial (par exemple un
  extracteur de features), le déplacer dans `shared/` avec un ADR, pas par un import
  croisé.
- Si le nombre de modules dépasse cinq, envisager des sous-packages, mais l'isolation
  reste la règle.

## Références

- `docs/ARCHITECTURE.md` §5, `docs/DATA_PROTOCOL.md` §1
