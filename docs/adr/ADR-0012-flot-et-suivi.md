# ADR-0012 — Lucas-Kanade avec validation aller-retour, MeanShift pour le suivi

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** M4 (chapitre 3)
- **Lié à :** ADR-0011

## Contexte

Le chapitre 3 associe flot optique de Lucas-Kanade (points d'intérêt Shi-Tomasi,
validation aller-retour) et suivi par densité de couleur MeanShift. Ces deux briques
répondent à des questions différentes : le flot mesure un déplacement local, le suivi
localise une cible dans le temps. Les confondre produirait une démonstration floue.

## Décision

### Flot optique

1. Détection de coins par Shi-Tomasi (`goodFeaturesToTrack`, qualité 0,01, distance
   minimale 7 px, plafond de points déclaré).
2. Lucas-Kanade pyramidal (`winSize` 15–21 px, 3 niveaux), critère d'arrêt déclaré.
3. **Validation aller-retour** : suivi $t\to t+1$ puis $t+1\to t$ ; rejet si
   $\lVert p - p''\rVert > \varepsilon$, avec $\varepsilon = 1$ px par défaut.
4. Évaluation par **EPE** sur translation synthétique connue, plus taux de rejet et
   pourcentage de points conservés.

### Suivi

1. MeanShift sur rétroprojection d'histogramme de teinte HSV, fenêtre initialisée par
   une boîte englobante fournie.
2. Évaluation par IoU de la fenêtre suivie vs vérité terrain, et taux de perte.
3. Limite reconnue : deux objets de même teinte sont indiscernables.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| LK sans validation | plus rapide | points aberrants non détectés | rejeté |
| Flot dense (Farnebäck) | carte complète | hors programme, coût, évaluation différente | rejeté |
| Suivi par centroïde de masque | simple | ne suit pas la couleur, robustesse différente | rejeté comme méthode principale |
| Kalman | prédiction, occlusion | complexité, hors programme | rejeté |
| LK + FB et MeanShift | fidèle au cours, mesurable | deux systèmes à évaluer | **retenu** |

## Conséquences

**Positives**

- La validation aller-retour est justifiée par un chiffre (taux de rejet), pas par
  une intuition.
- L'EPE sur translation connue donne une mesure absolue, rare dans un projet étudiant.
- La séparation flot/suivi clarifie l'exposé.

**Négatives et coûts**

- Le double calcul aller-retour double le coût du flot.
- MeanShift échoue sur fond de teinte proche : il faut une séquence qui le montre.
- Les paramètres LK sont nombreux et sensibles : une grille minimale doit être
  pré-déclarée.

## Critères de révision

- Si l'EPE explose sur les grandes vitesses, activer davantage de niveaux
  pyramidaux et documenter.
- Si MeanShift perd la cible dès la première occultation, ajouter un détecteur de
  perte (score de similarité sous un seuil) plutôt que de masquer l'échec.

## Références

- Lucas & Kanade, *IJCAI* 1981 ; Bouguet, pyramidal LK, 2000
- Shi & Tomasi, *CVPR* 1994
- Comaniciu & Meer, MeanShift, *IEEE TPAMI* 24(5), 2002
- Kalal et al., validation aller-retour, *CVPR* 2010
- `docs/COURSE_MAPPING.md` §4.4–4.5
