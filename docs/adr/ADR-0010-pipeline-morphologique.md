# ADR-0010 — Ordre et paramètres du pipeline de débruitage et de morphologie

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M3 (chapitre 2), réutilisé en M4
- **Lié à :** ADR-0009

## Contexte

Le chapitre 2 enchaîne filtre médian, érosion et dilatation sans imposer d'ordre.
Or l'ordre change le résultat : une fermeture appliquée avant l'ouverture peut
fusionner des mouchetures en un objet artificiel, et une ouverture trop agressive
efface les traits fins d'un chiffre. Le cahier des charges exige de justifier chaque
opération et ses paramètres.

## Décision

Pipeline par défaut, appliqué après normalisation :

```text
image bruitée → médian 3×3 → normalisation de contraste → seuillage Otsu
             → ouverture (érosion puis dilatation) → fermeture (dilatation puis érosion)
```

1. **Médian en premier** : il traite le bruit impulsionnel avant que la morphologie
   ne l'amplifie.
2. **Ouverture avant fermeture** : supprimer d'abord les petits objets, combler
   ensuite les trous internes ; l'inverse consolide le bruit.
3. **Élément structurant 1–3 px**, contraint par l'épaisseur des traits après
   normalisation 40×40.
4. **Ordre validé empiriquement** : trois ordres candidats (médian→ouverture→fermeture,
   ouverture→médian→fermeture, fermeture→ouverture→médian) sont comparés sur
   l'accuracy OCR ; le tableau est conservé dans le run.
5. Toute taille d'élément ou de noyau est déclarée dans la config, jamais codée en
   dur.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Aucun filtre | préserve l'information | bruit impulsionnel destructeur pour Otsu | rejeté |
| Moyenneur/gaussien | lisse bien | floute les traits fins, dégrade les contours | rejeté |
| Médian seul | simple | laisse des trous et des ponts | insuffisant |
| Médian + ouverture + fermeture | nettoie sans déformer les traits | paramètres à régler | **retenu** |

## Conséquences

**Positives**

- Chaque étape a une justification causale, pas seulement empirique.
- L'ordre est vérifié, donc défendable si le jury demande « pourquoi dans cet ordre ».
- La même chaîne, avec un élément structurant adapté, sert en M4 sur les masques.

**Négatives et coûts**

- Un noyau trop grand détruit les chiffres fins : il faut borner et mesurer.
- Le seuillage Otsu échoue sur des images à illumination inhomogène ; le cas doit
  être testé, pas supposé absent.
- Trois ordres × trois tailles = neuf runs : coût de calcul faible mais de
  documentation réel.

## Critères de révision

- Si un seuillage adaptatif (moyenne locale, Sauvola) domine nettement Otsu, changer
  de méthode et documenter.
- Si les traits font moins de 2 px après normalisation, augmenter la résolution de la
  tuile plutôt que réduire le noyau.

## Références

- Serra, *Image Analysis and Mathematical Morphology*, 1982
- Otsu, *IEEE Trans. SMC* 1979
- `docs/COURSE_MAPPING.md` §3.3
