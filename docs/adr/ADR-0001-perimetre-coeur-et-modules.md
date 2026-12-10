# ADR-0001 — Périmètre v2 : cœur scientifique et modules de couverture du cours

- **Statut :** Accepté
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

- Ordre de sacrifice explicite dans `ROADMAP.md` §4.
- Contrats stricts (`ARCHITECTURE.md` §3) pour qu'un module ne puisse pas déborder.
- Un module n'est déclaré « livré » que s'il produit métriques + figure + commande.

## Critères de révision

- Le temps disponible tombe sous 8 semaines à 10 h/semaine : repasser au scénario A
  (deux modules seulement).
- Un module exige une dépendance lourde (GPU, dataset volumineux) : le sortir du
  périmètre plutôt que d'affaiblir le cœur.
- Après la soutenance, la phase B peut absorber les modules comme démonstrateurs,
  mais le protocole normal-only reste la référence.

## Références

- `docs/ARCHITECTURE.md`, `docs/COURSE_MAPPING.md`, `docs/ROADMAP.md`
- Cahier des charges Computer Vision (application n°2, parcours IA)
