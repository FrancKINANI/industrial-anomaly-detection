# ADR-0008 — Quantification K-Means : ablation et visualisation, pas entrée du détecteur

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M2 (chapitre 1)
- **Lié à :** ADR-0007, ADR-0002

## Contexte

Le chapitre 1 présente la quantification par K-Means comme une réduction du nombre
de teintes. Il est tentant de l'insérer dans le pipeline du détecteur pour
« simplifier » les images. Mais une quantification réduit précisément l'information
fine qui distingue une contamination translucide d'un fond normal.

## Décision

1. K-Means est utilisé pour **deux usages seulement** :
   - visualisation et simplification contrôlée (figures, explication du cours) ;
   - **ablation scientifique** : mesurer ce qu'une quantification détruit.
2. Il n'entre **jamais** comme prétraitement de M1.
3. L'ablation mesure, pour $K \in \{4, 8, 16, 32\}$ :
   - l'inertie intra-classe $J(K)$ (courbe du coude) ;
   - l'écart LAB moyen sur les pixels de défaut, avant et après quantification
     (« perte de contraste de défaut »).
4. Initialisation k-means++ avec seed enregistré ; nombre d'itérations et tolérance
   déclarés ; stabilité vérifiée sur 3 seeds.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| K-Means en prétraitement M1 | images plus simples, moins de bruit | détruit les défauts faibles, introduit un biais de seed | rejeté |
| Quantification uniforme | triviale | banding, mêmes pertes | rejeté |
| Median cut | adaptatif | non traité au cours, moins traçable | rejeté |
| K-Means en ablation | répond à une question, illustre le cours | ne « sert » pas au pipeline | **retenu** |

## Conséquences

**Positives**

- Résultat négatif instructif : la quantification n'est pas neutre pour l'inspection.
- La courbe $J(K)$ illustre concrètement le compromis fidélité/compacité.
- Aucun risque de dégrader M1 par une étape cosmétique.

**Négatives et coûts**

- Un résultat « négatif » doit être présenté comme tel, sans le maquiller en succès.
- L'ablation exige des masques, donc elle appartient à l'évaluation finale, pas au
  développement libre.

## Critères de révision

- Si une quantification très fine ($K \geq 64$) préserve le contraste des défauts,
  on peut la reconsiderer comme prétraitement — mais seulement après mesure sur le
  normal et vérification que le gain n'est pas un artefact.

## Références

- Lloyd, k-means, *IEEE Trans. Inf. Theory* 1982 ; Arthur & Vassilvitskii, k-means++,
  SODA 2007
- `docs/COURSE_MAPPING.md` §2.4

## Révision — 2026-12-24

Exécution M2 : K-Means ajusté sur 500 pixels CIELAB tirés par image `fit` (167
images, 83 500 pixels), $K \in \{4,8,16,32\}$, avec un **seul seed** (`20260121`).
La stabilité multi-seeds prévue dans la décision 4 n'a pas été mesurée : c'est une
réserve déclarée dans `docs/M2_RESULTS.md` §7, pas une preuve de stabilité. L'ablation
reste strictement hors du détecteur et mesure $J(K)$, $\Delta E_{76}$ moyen/médian sur
les pixels de défaut synthétique et la perte de contraste LAB.
