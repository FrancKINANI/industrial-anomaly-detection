# ADR-0015 — Lumière structurée et ToF simulés avec vérité terrain

- **Statut :** Accepté — révisé le 2026-12-12 (voir §Révision)
- **Date :** 2026-12-10
- **Portée :** M5 (chapitre 4)
- **Lié à :** ADR-0013, ADR-0018

## Contexte

La lumière structurée et le temps de vol exigent du matériel (projecteur de franges,
caméra ToF) que le projet n'a pas. Deux options : acheter, ou simuler. Acheter est
hors budget et hors calendrier ; renoncer laisserait deux sections du chapitre sans
réalisation.

## Décision

Simuler les deux modalités, avec une **vérité terrain exacte** et des modèles de
bruit explicites.

### Lumière structurée (phase-shifting)

1. Projection de $N=4$ franges déphasées
   $I_k = A + B\cos(2\pi f x + \varphi + 2\pi k/N)$.
2. Phase par démodulation :
   $\varphi = \operatorname{atan2}(\sum_k I_k \sin\theta_k, \sum_k I_k \cos\theta_k)$.
3. Déroulement par code de Gray simplifié (ou différence de phase multi-fréquence).
4. Conversion phase → hauteur par calibration sur un plan de référence.
5. Évaluation : RMSE de hauteur (mm) sur une carte analytique
   (marches, rampe, sphère), et dégradation en fonction du nombre de franges et du
   bruit.

### Temps de vol

1. Profondeur $Z$ simulée avec bruit croissant en $Z^2$ et pixels mixtes aux bords.
2. Rétroprojection sténopé :
   $X=(u-c_x)Z/f_x$, $Y=(v-c_y)Z/f_y$.
3. Évaluation : RMSE du nuage (mm), biais par zone, effet des pixels invalides.

**Étiquetage obligatoire** : ces résultats sont des résultats **de simulation**. Ils
valident l'implémentation et la compréhension, pas la performance d'un capteur réel.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Acheter un capteur ToF | données réelles | coût, délai, calibration | rejeté |
| Emprunter du matériel | réel | disponibilité incertaine | option |
| Jeu public ToF | réel, gratuit | licence, taille, calibration inconnue | option |
| Simulation contrôlée | vérité terrain exacte, reproductible, gratuit | pas de validation matérielle | **retenu** |

## Conséquences

**Positives**

- Les formules du cours sont implémentées et vérifiées numériquement.
- L'erreur est mesurable sans ambiguïté (la vérité terrain est connue).
- Aucune dépendance matérielle pour la soutenance.

**Négatives et coûts**

- La simulation ne capture ni le bruit de speckle réel, ni les non-linéarités du
  projecteur, ni la calibration imparfaite.
- Un jury peut objecter « ce n'est pas de la vraie vision active » : la réponse est
  d'assumer le statut de simulation, de montrer les formules et la validation
  numérique.
- Le déroulement de phase est la partie la plus fragile : il doit être testé sur des
  sauts de hauteur supérieurs à $2\pi$.

## Révision — 2026-12-12

Les deux simulateurs sont spécifiés numériquement pour être reproductibles et pour
éviter les énoncés ambigus.

### Lumière structurée

- $N=4$ pas de déphasage, franges sinusoïdales, **3 fréquences** de période 64, 16 et
  4 px. Le déroulement est **multi-fréquences grossier → fin** ; le code de Gray
  initialement évoqué est abandonné pour garder une seule chaîne.
- Hauteur simulée 0–30 mm, calibration phase → hauteur $h=a+b\,\Delta\varphi$ avec
  $a,b$ connus et enregistrés.
- Bruit gaussien $\sigma=2$ niveaux de gris ; la sensibilité au SNR et au nombre de
  fréquences est rapportée comme une courbe.

### Temps de vol

- Le bruit est un **écart-type**, pas une variance :
  $\sigma_Z(Z)=\sigma_0+\alpha Z^2$, avec $\sigma_0=5$ mm et $\alpha=1{,}0$ mm/m²,
  $Z\in[0{,}5;5]$ m.
- Pixels invalides 2 %, pixels mixtes 1 % aux discontinuités, trajets multiples 0,5 %.
- L'unité de $\sigma_0$ et de $\alpha Z^2$ est le millimètre ; le rapport écrit
  l'équation, pas « bruit proportionnel à $Z^2$ ».

## Critères de révision

- Si un capteur réel devient accessible, ajouter un run « réel » distinct, sans
  écraser les résultats simulés.
- Si le déroulement de phase échoue sur les marches, réduire la hauteur des marches
  ou ajouter une fréquence de plus — et le documenter.

## Références

- Geng, structured-light 3D measurement, *Adv. Opt. Photonics* 2011
- Zhang, phase-shifting, 2006
- `docs/COURSE_MAPPING.md` §5.3–5.4
