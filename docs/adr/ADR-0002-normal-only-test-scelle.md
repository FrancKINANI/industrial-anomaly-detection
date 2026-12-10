# ADR-0002 — Protocole normal-only et jeu de test scellé

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M1 (cœur)
- **Lié à :** ADR-0004, ADR-0017, `docs/DATA_PROTOCOL.md`

## Contexte

Le projet simule une inspection industrielle réelle : on dispose de produits sains
en abondance et de défauts rares, non énumérables. Un protocole supervisé classique
(défauts en entraînement) serait plus facile à évaluer mais répondrait à une autre
question, et donnerait une performance non transposable.

De plus, toute information issue des images défectueuses (étiquette, type, masque,
simple coup d'œil répété) peut influencer à son insu un choix de preprocessing ou de
seuil. C'est la fuite d'information, principale menace de validité du projet.

## Décision

1. **Ajustement normal uniquement** : features, scalers, matrices de mémoire,
   seuils et hyperparamètres ne voient que `train/good`.
2. **Test officiel scellé** : `test/` n'est lu qu'après gel des configurations, une
   seule fois, par `src/evaluation/` uniquement.
3. **Masques réservés** : `ground_truth/` n'est accessible qu'à l'évaluation et à la
   visualisation finale.
4. **Validation normale interne** : un sous-ensemble de `train/good` sert à la
   calibration du seuil et à un tuning borné ; il n'est jamais présenté comme test.
5. **Aucune information nominale en entrée** : nom de dossier, type de défaut et
   masque sont interdits comme features.
6. **Contrôle outillé** : l'API `fit()` n'accepte que des chemins de la partition
   d'ajustement ; un test vérifie ce contrat et l'absence d'import de l'évaluation
   depuis les modules.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Supervisé sur défauts | métriques élevées, facile | change la question, non réaliste | rejeté |
| Normal-only sans test scellé | itérations libres | biais optimiste, résultats invérifiables | rejeté |
| Normal-only + test scellé | validité scientifique, réalisme | moins de liberté de réglage | **retenu** |
| Cross-validation sur le test | exploite mieux 83 images | fuite, interdit méthodologique | rejeté |

## Conséquences

**Positives**

- Le résultat répond à la question industrielle réelle.
- Les métriques sont crédibles et défendables à l'oral.
- La contrainte force des choix justifiés a priori plutôt qu'ajustés aux résultats.

**Négatives et coûts**

- Impossible de « réparer » un mauvais résultat en regardant les défauts.
- Un mauvais choix de preprocessing se paie jusqu'au bout.
- Le test de 83 images ne permet qu'une évaluation finale ; pas de mise au point
  dessus.

**Risques**

- Fuite par les métadonnées (nom de fichier, ordre) : neutralisée par un manifeste
  trié et un loader qui ne transmet que le tenseur image au modèle.
- Fuite par lecture exploratoire répétée du test : interdiction de consulter les
  défauts avant le gel, consignée dans le protocole.

## Critères de révision

- Un changement de question de recherche (par exemple détection supervisée) exige
  un nouvel ADR et une nouvelle évaluation, pas une modification de celui-ci.
- Si un dataset fournissait un vrai split de validation indépendant, la calibration
  pourrait migrer, mais le test resterait scellé.

## Références

- MVTec AD, [article](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf)
- `specs/PROJECT_SPEC.md` §5, `docs/DATA_PROTOCOL.md` §3
