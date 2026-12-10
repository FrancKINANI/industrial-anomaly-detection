# ADR-0006 — Budget CPU-first, poids gelés, mémoire bornée

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M1, M5
- **Lié à :** ADR-0003, `docs/REPRODUCIBILITY.md`

## Contexte

Le projet doit tourner sur un ordinateur portable, sans garantie de GPU, dans un
budget de quelques dizaines d'heures. L'entraînement d'un réseau depuis zéro ou
l'optimisation prématurée (ONNX, quantification) consommerait ce budget sans
améliorer la question scientifique.

## Décision

1. **CPU par défaut** ; GPU utilisé seulement s'il est disponible, sans changer le
   protocole ni les comparaisons.
2. **Poids pré-entraînés gelés** : ResNet18 ImageNet, aucune fine-tuning.
3. **Résolution modérée et fixe** (déclarée dans la config) avec redimensionnement
   cohérent entre méthodes profondes ; masques évalués en résolution native.
4. **Banque de patches bornée** : plafond mémoire explicite, coreset déterministe
   pour PatchCore.
5. **Pas d'optimisation avant la baseline correcte** : ONNX et quantification sont
   des options de phase B, mesurées contre la même baseline.
6. **Mesures de coût** : temps d'ajustement, d'extraction et de scoring séparés ;
   latence médiane et 95ᵉ percentile ; mémoire maximale estimée ; matériel déclaré.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Entraîner un CNN | adapté au domaine | données insuffisantes, coût, surapprentissage | rejeté |
| Fine-tuning ResNet18 | meilleure adaptation | temps, risque de fuite par tuning, GPU | rejeté |
| Feature pyramid multi-couches | riche | mémoire et complexité | rejeté au MVP |
| ResNet18 gelé + 1–2 couches | compromis coût/qualité | écart de domaine ImageNet | **retenu** |

## Conséquences

**Positives**

- Budget prévisible, exécution reproductible sur machine modeste.
- Les comparaisons portent sur des méthodes réellement déployables sur CPU.
- Pas de dépendance à une carte graphique pour la soutenance.

**Négatives et coûts**

- Performance inférieure à un modèle spécialisé : à assumer, pas à masquer.
- La résolution réduite peut effacer les petits défauts (`broken_small`) : c'est une
  limite mesurable, à quantifier par une ablation de résolution.
- Le plafond mémoire de PatchCore peut dégrader le rappel.

## Critères de révision

- Un GPU devient disponible et le protocole peut être rejoué à l'identique : on
  documente les deux environnements, on ne mélange pas les tableaux.
- Le plafond mémoire empêche une comparaison honnête : on l'augmente et on
  l'enregistre, plutôt que de réduire silencieusement la banque.

## Références

- `docs/REPRODUCIBILITY.md`, `docs/EVALUATION.md` §2.3
- `specs/PROJECT_SPEC.md` §8
