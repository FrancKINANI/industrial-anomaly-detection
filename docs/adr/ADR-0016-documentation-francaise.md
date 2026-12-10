# ADR-0016 — Documentation en français, ADR comme format de décision

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** dépôt entier
- **Lié à :** ADR-0001

## Contexte

Les spécifications v1.2 sont rédigées en anglais, pour un usage de portfolio
international. Le projet est cependant évalué en français, dans un cadre académique
francophone, et le jury lira d'abord le README et le rapport. Mélanger les langues
sans règle produit des documents incohérents et des doublons.

## Décision

1. **Documentation projet en français** : `README.md`, `docs/`, rapport, figures et
   commentaires de haut niveau.
2. **Code et identifiants en anglais** : noms de fonctions, variables, modules,
   clés de configuration, messages d'erreur techniques.
3. **Spécifications scientifiques conservées en anglais** (`specs/`) : elles
   constituent l'archive de la phase de planification et ne sont pas traduites.
4. **Les ADR sont le format de décision** : une décision par fichier, contexte,
   alternatives, conséquences, critères de révision. Le journal `DECISIONS.md`
   reste l'index historique de la v1.2.
5. **Un seul point d'entrée** : le README indexe tous les documents ; aucune
   information structurante ne vit uniquement dans un fichier non indexé.
6. Les termes techniques anglais sont conservés tels quels (PatchCore, SLIC, RANSAC,
   SGBM) : les traduire créerait des ambiguïtés.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Tout en anglais | portfolio international | jury francophone, effort de rédaction | rejeté |
| Tout en français, y compris le code | homogène | non idiomatique, illisible pour un recruteur | rejeté |
| Mixte avec règle explicite | lisible par le jury, code standard | deux registres à tenir | **retenu** |
| Tout traduire, y compris `specs/` | un seul corpus | perte de l'archive, travail inutile | rejeté |

## Conséquences

**Positives**

- Le jury lit des documents dans sa langue, sans friction.
- Le code reste réutilisable et lisible par un outil ou un recruteur.
- Les ADR rendent l'historique des décisions explicite et défendable à l'oral.

**Négatives et coûts**

- Deux langues à maintenir : toute décision majeure doit être répercutée dans le
  README et l'ADR, sans duplication de contenu.
- Les spécifications anglaises et la doc française peuvent diverger : l'ADR le plus
  récent tranche, et le README doit pointer vers lui.
- Rédiger des ADR prend du temps : il faut les réserver aux décisions structurantes.

## Critères de révision

- Si le dépôt devient un portfolio public bilingue, produire une version anglaise du
  README et des ADR en traduction, sans réécrire l'original.
- Une décision mineure (nom de variable, choix cosmétique) n'a pas besoin d'ADR.

## Références

- MADR, *Markdown Any Decision Records*
- `docs/adr/README.md` (format et règles)
