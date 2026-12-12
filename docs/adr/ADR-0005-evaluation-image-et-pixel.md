# ADR-0005 — Double évaluation image et pixel

- **Statut :** Accepté — révisé le 2026-12-12 (voir §Révision)
- **Date :** 2026-12-10
- **Portée :** M1
- **Lié à :** ADR-0004, `docs/EVALUATION.md`

## Contexte

« Détecter » et « localiser » sont deux tâches différentes. Une méthode peut
signaler correctement une image défectueuse tout en produisant une carte d'anomalie
inutilisable, ou l'inverse. Le cahier des charges et la littérature industrielle
exigent les deux niveaux. Par ailleurs, les métriques pixel sont dominées par le
fond : un AUROC pixel élevé peut cacher une localisation médiocre.

## Décision

1. **Niveau image** : AUROC et AP, plus matrice de confusion, précision, rappel, F1
   au seuil calibré (ADR-0004), et rappel par type de défaut.
2. **Niveau pixel** : AUROC et AP pixel, IoU/Dice au seuil calibré, tailles relatives
   des défauts, overlays qualitatifs.
3. **AP préférée à l'AUROC** pour la comparaison pixel, car le déséquilibre
   fond/défaut biaise l'AUROC en sa faveur.
4. **Traitement explicite des cas limites** : masque vide (image normale) compté
   comme faux positif si la carte dépasse le seuil ; masque redimensionné en plus
   proche voisin ; cartes ramenées à la résolution native.
5. **Pas de score composite** agrégeant image et pixel : les deux restent séparés
   dans tous les tableaux.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Image seulement | simple, une seule table | ignore la localisation, tâche distincte | rejeté |
| Pixel seulement | répond à « où » | ne dit pas si l'image est rejetée | rejeté |
| Score unique pondéré | classement facile | masque les compromis, arbitraire | rejeté |
| Double évaluation séparée | honnête, standard, défendable | deux tableaux à produire | **retenu** |

## Conséquences

**Positives**

- Le rapport montre qu'un score global élevé n'implique pas une bonne carte.
- Les erreurs deviennent attribuables (détection ratée vs localisation imprécise).
- Les métriques sont comparables à la littérature.

**Négatives et coûts**

- Plus de figures et de calculs.
- Les métriques pixel sur 83 images restent bruitées ; l'AP pixel agrégée peut être
  tirée par quelques grands défauts (`broken_large`).
- Risque de surinterprétation des petites différences : les IC bootstrap sont
  obligatoires.

## Révision — 2026-12-12

Le seuil pixel est précisé dans la section « Révision » de l'ADR-0004 : seuil par
image ($Q_{0{,}995}$ de chaque carte normale), puis médiane sur les 42 images, avec
surface de faux positifs mesurée et courbe de sensibilité. Cette définition remplace
le « seuil calibré » non spécifié et le critère de révision ci-dessous est amendé :
tout changement futur de cette définition est tracé dans l'ADR-0004 (propriétaire du
seuil), avec une section datée.

Le traitement du masque vide est également précisé : il contribue aux AUROC/AP pixel
comme négatifs, mais Dice/IoU sont indéfinis et exclus ; la surface de faux positifs
est rapportée séparément (`docs/EVALUATION.md` §3.2).

## Critères de révision

- Si une méthode ne produit pas de carte, le dire et la classer « image seul » :
  ne jamais fabriquer une carte.
- Un changement de définition du seuil pixel (par exemple par image plutôt que
  global) exige un nouvel ADR.

## Références

- `docs/EVALUATION.md` §3
- `specs/EXPERIMENT_PLAN.md` §5
