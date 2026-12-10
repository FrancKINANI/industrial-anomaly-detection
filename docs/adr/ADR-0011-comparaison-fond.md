# ADR-0011 — Détection de mouvement : trois méthodes comparées (M4)

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M4 (chapitre 3)
- **Lié à :** ADR-0012

## Contexte

Le chapitre 3 présente la soustraction de fond simple, puis MOG2 et KNN. Ces
méthodes n'ont pas le même profil d'échec : la différence simple est aveugle au
mouvement de caméra et produit des fantômes ; MOG2 s'adapte lentement et absorbe un
objet immobile ; KNN réagit vite mais au prix du bruit. Une seule implémentation ne
montrerait pas ces différences.

## Décision

Comparer **trois** méthodes sur les **mêmes** séquences et le **même** nettoyage
morphologique :

1. différence temporelle $|I_t - I_{t-\Delta}| > \tau$ ;
2. MOG2 (`createBackgroundSubtractorMOG2`) ;
3. KNN (`createBackgroundSubtractorKNN`).

Protocole :

- séquences synthétiques à vérité terrain (translation connue, illumination constante
  puis variable, arrêt de l'objet, occultation) ;
- paramètres déclarés par méthode ($\Delta$, $\tau$, `history`, `varThreshold`,
  `detectShadows`, $k$) ;
- métriques identiques : IoU du masque, précision, rappel, stabilité, FPS ;
- nettoyage morphologique figé et identique (ouverture puis fermeture, noyau 3×3)
  pour que la comparaison isole la méthode de fond.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Différence simple seule | minimale, rapide | ne montre pas la valeur des modèles statistiques | rejeté |
| MOG2 seul | robuste, standard | ne montre pas les compromis | rejeté |
| Trois méthodes | comparaison réelle, réponses aux questions d'oral | 3× implémentation | **retenu** |
| Deep background subtraction | performant | hors programme, données, calcul | rejeté |

## Conséquences

**Positives**

- Les profils d'échec deviennent mesurables et discutables.
- Le rapport répond directement à « pourquoi pas la différence simple ? ».
- Coût CPU faible sur des séquences courtes.

**Négatives et coûts**

- Trois jeux de paramètres à justifier : risque de tuning inégal.
- MOG2/KNN sont des briques OpenCV opaques : l'oral doit expliquer le principe, pas
  seulement l'appel.
- Les séquences synthétiques ne reproduisent pas les ombres réelles, sauf si on les
  simule.

**Mitigation**

- Même grille de paramètres pour les trois méthodes quand elle a un sens.
- Ajout d'une ombre synthétique simple pour tester `detectShadows`.

## Critères de révision

- Si MOG2 et KNN donnent des résultats indiscernables sur toutes les séquences, le
  dire et réduire à deux méthodes plutôt que d'inventer une différence.
- Une séquence réelle filmée au téléphone peut compléter la démonstration, mais ne
  remplace pas la vérité terrain synthétique.

## Références

- Zivkovic & van der Heijden, MOG2/KNN, *IEEE TPAMI* 28(5), 2006
- `docs/COURSE_MAPPING.md` §4.1–4.3
