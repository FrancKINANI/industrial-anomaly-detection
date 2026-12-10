# ADR-0004 — Split interne déterministe et seuil calibré sur validation normale

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M1
- **Lié à :** ADR-0002, ADR-0005

## Contexte

Le dataset ne fournit que des images normales en entraînement (209). Pour choisir un
seuil opérationnel et comparer un petit nombre d'hyperparamètres sans toucher au
test, il faut une partition de développement. Un split aléatoire non contrôlé rend
les runs incomparables ; un split calibré sur le test rend les résultats optimistes.

## Décision

1. Split **80/20** des 209 images de `train/good` : 167 ajustement, 42 validation.
2. Tirage **sans remise**, noms triés avant tirage, `seed = 20260110`.
3. Listes persistées avec seed et hash ; un test vérifie que deux constructions
   successives sont identiques.
4. La validation sert à : calibrer le seuil, choisir parmi 2–3 configurations
   pré-déclarées, inspecter la distribution des scores normaux.
5. **Seuil image** : 95ᵉ percentile des scores de validation normale.
6. **Seuil pixel** : quantile équivalent des cartes de validation normales, appliqué
   après remise à l'échelle native.
7. Le seuil et son mode de calcul sont écrits dans la config gelée.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Pas de validation, seuil arbitraire | simple | seuil non justifié, F1 non défendable | rejeté |
| Seuil sur le test | optimal apparent | fuite directe | rejeté |
| Cross-validation sur `train/good` | exploite toutes les images | coût ×5, variance des banques de patches | rejeté (budget) |
| Split 80/20 fixe | reproductible, peu coûteux, honnête | 42 images seulement pour calibrer | **retenu** |

## Conséquences

**Positives**

- Le seuil a une justification vérifiable et reproductible.
- Les comparaisons entre méthodes portent sur le même split.
- Le taux de fausses alertes attendu sur le normal est explicite (~5 %).

**Négatives et coûts**

- 42 images donnent une estimation grossière du 95ᵉ percentile : l'incertitude du
  seuil est réelle et doit être mentionnée.
- 167 images au lieu de 209 pour l'ajustement : légère perte de couverture du normal.
- Un seuil à 5 % ne garantit pas 5 % en production : la distribution peut dériver.

## Critères de révision

- Si l'écart-type des scores normaux de validation est très instable entre deux
  splits, documenter la sensibilité plutôt que changer de split.
- Un percentile différent (99ᵉ) ne se justifie que par un coût de faux positif
  argumenté dans le contexte industriel visé.

## Références

- `docs/EVALUATION.md` §2.1, `docs/DATA_PROTOCOL.md` §3.3
- `specs/EXPERIMENT_PLAN.md` §6
