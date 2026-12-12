# ADR-0001 — Périmètre v2 : cœur scientifique et modules de couverture du cours

- **Statut :** Accepté — révisé le 2026-12-12 (voir §Révision)
- **Date :** 2026-12-10
- **Portée :** dépôt entier
- **Lié à :** ADR-0017, ADR-0018, `specs/PROJECT_SPEC.md`

## Contexte

La spécification v1.2 décrit un cœur scientifique solide (détection d'anomalies
normal-only sur MVTec AD `bottle`) mais ne couvre qu'une fraction du programme de
Computer Vision : ni segmentation classique, ni OCR, ni vidéo, ni 3D. Le cahier des
charges du module demande pourtant de justifier des opérations de traitement d'image
classique et de couvrir une chaîne complète, tandis que l'évaluation orale porte sur
les quatre chapitres du cours.

Deux exigences entrent en tension :

- la rigueur scientifique du cœur, qui interdit de mélanger des techniques non
  évaluées à une mesure propre ;
- la couverture pédagogique, qui exige précisément ces techniques.

## Décision

Le dépôt héberge **un cœur scientifique et quatre modules pédagogiques**, isolés :

- **M1 (cœur)** : détection d'anomalies normal-only, trois méthodes, test officiel
  scellé. C'est le seul plan qui produit les résultats « scientifiques » du rapport.
- **M2 (segmentation, ch. 1)**, **M3 (formes/OCR, ch. 2)**, **M4 (vidéo, ch. 3)**,
  **M5 (3D, ch. 4)** : chaque module possède son jeu de données, son protocole, ses
  métriques et son dossier de sortie.

Aucun module ne peut lire le test scellé de M1, réutiliser ses features ou son seuil.
Le cœur reste évaluable même si un module est incomplet.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Cœur seul (v1.2) | focalisation, budget tenable | deux chapitres du cours non couverts, note orale dégradée | rejeté |
| Pipeline 100 % classique | couverture homogène, tout explicable | abandonne la contribution ML, moins valorisant en IA | rejeté |
| Modules intégrés au pipeline M1 | une seule démonstration | contamination du protocole, impossible d'attribuer un résultat | rejeté |
| Cœur + modules isolés | rigueur et couverture, attribution claire | charge de travail supérieure (~84 h) | **retenu** |

## Conséquences

**Positives**

- Chaque chapitre du cours a une réalisation concrète et une mesure.
- Une défaillance de module ne compromet pas le livrable scientifique.
- Le rapport peut distinguer explicitement « ce que j'ai mesuré » de « ce que j'ai
  exploré ».

**Négatives et coûts**

- Le budget passe de 40–60 h à ~84 h : la profondeur du cœur doit être bornée
  (tuning réduit, PatchCore éventuellement simplifié).
- Deux fois plus de documentation et de figures à produire.
- Risque de dispersion : chaque module peut dévorer du temps.

**Mitigation**

- Ordre de sacrifice explicite dans `ROADMAP.md` §4 → **remplacé** par les niveaux
  de profondeur de `ROADMAP.md` §6 (voir §Révision du présent ADR).
- Contrats stricts (`ARCHITECTURE.md` §3) pour qu'un module ne puisse pas déborder.
- Un module n'est déclaré « livré » que s'il produit métriques + figure + commande.

## Révision — 2026-12-12

La règle de révision initiale (« si le temps tombe sous 8 semaines, revenir à deux
modules ») est **abrogée** : elle transformait une contrainte de calendrier en
réduction automatique du périmètre, ce qui contredit la stratégie retenue.

**Décision révisée.** Le périmètre cible reste **M1–M5**. Le temps disponible
détermine la **profondeur** et le **niveau d'achèvement** de chaque module, jamais la
définition du périmètre. À la date de rendu, chaque module est présenté à son état
réel, avec le vocabulaire partagé suivant :

| Statut | Signification |
|---|---|
| `not_started` | aucun travail expérimental |
| `in_progress` | travail commencé, critères de sortie non atteints |
| `partially_completed` | certaines expériences validées, d'autres manquantes |
| `completed` | critères de sortie vérifiés, preuves disponibles |
| `blocked` | une dépendance empêche la progression |

L'ordre d'exécution est M1 → M2 → M3 → M4 → M5, chaque module étant time-boxé. Un
module non commencé est déclaré comme tel ; il n'est ni supprimé de la documentation,
ni présenté comme livré. Aucun résultat non obtenu n'est revendiqué.

Les 84–90 h de `ROADMAP.md` sont une **estimation de planification**, pas un
engagement de livraison ni une condition de validité du rendu. L'estimation, le temps
disponible et l'engagement sont trois notions distinctes (`PROJECT_SPEC.md` §12).

**Conséquence sur ce document.** L'alternative « cœur seul » reste rejetée. La
mitigation « ordre de sacrifice » de `ROADMAP.md` est supprimée et remplacée par une
règle de profondeur : on réduit le raffinement d'un module, pas la liste des modules.

## Critères de révision

- Un abandon durable d'un module (matériel indisponible, dataset inaccessible) est
  documenté dans `docs/STATUS.md` avec la raison et le statut `blocked`, puis fait
  l'objet d'un nouvel ADR. Il ne s'agit pas d'une réduction silencieuse du périmètre.
- Une baisse de profondeur n'exige pas d'ADR : elle est visible dans le statut et
  dans les preuves manquantes.
- Après la soutenance, la phase B peut absorber les modules comme démonstrateurs,
  mais le protocole normal-only reste la référence.

## Références

- `docs/ARCHITECTURE.md`, `docs/COURSE_MAPPING.md`, `docs/ROADMAP.md`
- Cahier des charges Computer Vision (application n°2, parcours IA)
