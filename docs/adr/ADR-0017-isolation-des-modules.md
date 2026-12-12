# ADR-0017 — Isolation des modules et registre de données

- **Statut :** Accepté — révisé le 2026-12-12 (voir §Révision)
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

## Révision — 2026-12-12

« Aucun import croisé » et « aucun partage » étaient trop larges : ils interdisaient
aussi des choses sans danger et rendaient la règle difficile à tenir. La règle est
scindée en trois niveaux.

### 1. Isolation des protocoles (stricte)

Chaque module possède son protocole, ses données d'évaluation, ses seuils, ses
annotations et ses résultats. Sont **jamais partagés** entre modules :

- les seuils et les paramètres calibrés ;
- les annotations ou masques de vérité terrain d'un autre module ;
- les scores, métriques ou features ajustées d'un autre module ;
- le test scellé M1, y compris pour « vérifier » une idée.

Un module peut être supprimé ou laissé incomplet sans modifier les résultats d'un
autre.

### 2. Partage d'utilitaires (autorisé, `shared/` uniquement)

Les fonctions génériques et sans état — chargement d'image, conversions colorimétriques,
métriques mathématiques (AUROC, IoU, EPE, RMSE), journalisation de run, seeds,
visualisation — vivent dans `shared/` et peuvent être importées par tous. Un
utilitaire partagé ne contient **aucun** paramètre, seuil ou résultat propre à un
module.

Un composant non trivial (extracteur de features, par exemple) ne migre dans
`shared/` que par un ADR explicite, jamais par un import croisé opportuniste.

### 3. Partage d'images sources (autorisé sous conditions)

Deux modules peuvent exploiter la **même image source** si les trois conditions
suivantes sont réunies :

1. le partage est déclaré dans `docs/DATA_PROTOCOL.md` (dataset_id et modules
   concernés) ;
2. chaque module applique son propre protocole, ses propres annotations et ses
   propres seuils ;
3. aucun module ne lit les annotations, masques ou résultats produits par l'autre.

Exemple autorisé : M2 et M4 utilisent tous deux des images **normales** de
`train/good` comme matière première, mais M2 génère ses défauts synthétiques et M4
ses séquences ; aucun ne lit les masques officiels de M1.

### 4. Garde-fous outillés

- test d'import : `src/det` ne peut pas importer `src/seg`, etc. ;
- test d'accès : hors `evaluation/`, aucun accès à `test/` ni `ground_truth/` de M1 ;
- test de contrat : `fit()` refuse un chemin hors partition d'ajustement ;
- test de registre : un module ne référence un `dataset_id` que si le registre le
  déclare pour lui ;
- test de résultats : `outputs/runs/<module>/` n'est jamais lu par un autre module.

## Critères de révision

- Si deux modules ont réellement besoin du même composant non trivial (par exemple un
  extracteur de features), le déplacer dans `shared/` avec un ADR, pas par un import
  croisé.
- Si le nombre de modules dépasse cinq, envisager des sous-packages, mais l'isolation
  reste la règle.

## Références

- `docs/ARCHITECTURE.md` §5, `docs/DATA_PROTOCOL.md` §1
