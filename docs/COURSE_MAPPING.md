# Correspondance cours → projet

**But :** montrer où et pourquoi chaque notion des chapitres 1 à 4 est utilisée, avec
le formalisme minimal, les paramètres à justifier et les métriques associées.
**Règle :** aucune technique n'est appliquée « parce qu'elle est au programme ».
Chaque module répond à une question et possède une mesure.

---

## 1. Fil conducteur : les chapitres couvrent la chaîne d'inspection

L'application retenue (cahier des charges, n°2 : *repérer rayures, fissures, défauts
de forme ou anomalies sur des produits*, parcours IA) se décompose naturellement en
quatre questions, qui sont les quatre chapitres :

| Question industrielle | Chapitre | Module | Ce que la méthode apporte |
|---|---|---|---|
| Quelles **régions** de l'image sont suspectes, et de quelle taille ? | 1 — Segmentation | M2 | propositions interprétables, mesure de surface |
| Le **code lot/date** imprimé est-il lisible et correct ? | 2 — Formes et OCR | M3 | lecture de chaîne, contrôle de conformité |
| Que se passe-t-il **dans le temps** (convoyeur, mouvement) ? | 3 — Vidéo | M4 | détection sur séquence, suivi, vitesse |
| Le défaut est-il **géométrique** (bombement, hauteur) ? | 4 — Vision 3D | M5 | profondeur métrique en mm |

Le cœur M1 (détection d'anomalies) reste le sujet principal évalué sur MVTec AD.
Les modules illustrent les chapitres ; ils ne remplacent pas le cœur.

---

## 2. Chapitre 1 — Segmentation d'images → module M2

### 2.1 SLIC : sur-segmentation contrôlée

**Idée.** Regrouper des pixels voisins et de couleur proche en régions compactes, pour
travailler sur ~200–500 objets au lieu de 410 000 pixels.

**Formalisation.** L'image est convertie en CIELAB (distance perceptuelle). On place
$K$ germes sur une grille régulière, d'espacement $S=\sqrt{N/K}$ où $N$ est le nombre
de pixels. Chaque pixel est affecté au centre le plus proche parmi les centres situés
dans un voisinage $2S\times 2S$, selon

$$
D=\sqrt{d_c^2+\left(\frac{m}{S}\right)^2 d_s^2},
$$

où $d_c$ est la distance euclidienne LAB, $d_s$ la distance spatiale, et $m$ le
facteur de compacité (grand $m$ → régions compactes, petit $m$ → régions fidèles à la
couleur). On itère (affectation, recalcul des barycentres) jusqu'à ce que l'erreur
résiduelle $\sum_k \lVert c_k^{new}-c_k^{old}\rVert$ passe sous un seuil. Une passe
finale de **connectivité** réaffecte les composantes trop petites.

**Paramètres à justifier :** $K$ (ou taille moyenne de région), $m$, nombre
d'itérations. Choix par défaut : $K\approx 300$, $m=10$, 10 itérations — à réviser
sur la taille typique des défauts, pas sur le test.

**Ancrage projet.** Un défaut `broken_small` occupe peu de pixels ; si une région SLIC
est plus grande que le défaut, la fusion l'effacera. Le module doit donc rendre
visible la relation **taille de région / taille de défaut**, qui est la vraie
limite de l'approche.

### 2.2 Graphe d'adjacence de régions (RAG)

**Idée.** Passer des pixels aux **relations** entre régions.

**Formalisation.** $G=(V,E)$ : $V$ = superpixels ; une arête relie deux régions qui
partagent une frontière. Poids $w(e)$ = distance de couleur entre les moyennes LAB
(ou distance de Bhattacharyya entre histogrammes, plus robuste aux textures). La
construction se fait par balayage des paires de pixels 4-voisins appartenant à des
régions différentes : complexité $O(N)$ pour $N$ pixels.

**Ancrage projet.** Le RAG rend explicite la notion de « région qui ressemble à son
voisin » : un défaut isolé est une région dont toutes les arêtes sont fortes.

### 2.3 Fusion par seuil (cut threshold)

**Idée.** Supprimer la sur-segmentation sans perdre les frontières réelles.

**Formalisation.** Trier les arêtes par poids croissant ; fusionner toutes les arêtes
de poids $w<\lambda$ (union-find). Quand l'arête minimale restante dépasse $\lambda$,
on s'arrête. Le nombre de régions est une fonction décroissante de $\lambda$ : la
**courbe de fusion** $N_{regions}(\lambda)$ est un livrable en soi, car elle montre
le compromis sur-segmentation / fusion excessive.

**Paramètre à justifier :** $\lambda$, choisi sur des images **normales** uniquement.
Un $\lambda$ trop grand fusionne le défaut dans le fond : c'est un mode de défaillance
à documenter, pas à masquer.

### 2.4 Quantification K-Means

**Idée.** Réduire le nombre de teintes pour simplifier l'image.

**Formalisation.** On minimise l'inertie intra-classe

$$
J=\sum_{k=1}^{K}\sum_{x\in C_k}\lVert x-\mu_k\rVert^2,
$$

par l'algorithme de Lloyd (affectation au centroïde le plus proche, recalcul des
moyennes), initialisé par k-means++ pour réduire la variance du résultat. $J$
décroît avec $K$ ; la « coude » de la courbe donne un $K$ raisonnable pour la
visualisation.

**Décision prise :** K-Means sert d'**outil d'analyse et d'ablation**, jamais d'entrée
du détecteur M1. La raison est mesurable : quantifier détruit le contraste des
défauts faibles (contamination translucide, rayure fine). Le module quantifie cette
perte (écart LAB moyen sur les pixels de défaut, avant/après) et en fait un résultat
négatif assumé. Voir [ADR-0008](adr/ADR-0008-quantification-kmeans.md).

### 2.5 Opérations classiques du cahier des charges rattachées au chapitre 1

| Opération | Où | Justification attendue |
|---|---|---|
| Luminance, contraste, histogramme | M2 (exploration), M3 (binarisation) | vérifier l'exposition des images, choisir un seuillage global ou adaptatif |
| Bruit, échantillonnage, quantification | M2 (K-Means), M3 (poivre et sel) | mesurer l'effet d'une quantification sur la détectabilité |
| Filtrage (moyenneur, gaussien, médian) | M3, M5 | le médian pour le bruit impulsionnel, le gaussien pour le bruit capteur |
| Contours (Sobel, Laplacien, Canny) | M1 (HOG), M2 (frontières), M5 | Sobel alimente les gradients HOG ; Canny donne une lecture des bords de défaut |
| Segmentation (seuillage, couleur, régions) | M2, M3, M4 | c'est l'objet même des modules |

**Métriques M2 :** qualité de sur-segmentation (ASA, compactness, undersegmentation
error) — ASA et UE uniquement sur un jeu synthétique géométrique à frontières
connues, car MVTec ne fournit pas de vérité terrain objet/part ; compacité et
stabilité sur les images normales ; stabilité de la fusion (nombre de régions vs
$\lambda$) ; localisation par région (AUROC/AP pixel de la carte de régions contre
des masques de défauts **synthétiques**). Voir `EVALUATION.md` §4 (révision datée
du 2026-12-24 pour ASA et UE) et ADR-0007. Les valeurs mesurées sont dans
`docs/M2_RESULTS.md` ; la localisation est mesurée sur défauts synthétiques, pas sur
les défauts MVTec.

**Piège à expliquer à l'oral :** une segmentation « propre » n'est pas une preuve de
détection. On peut obtenir de belles régions et rater un défaut de 30 pixels.

---

## 3. Chapitre 2 — Reconnaissance de formes et OCR → module M3

### 3.1 Génération de templates et normalisation

**Idée.** Reconnaître un chiffre en le comparant à une banque de modèles.

**Pipeline.** Rendu des chiffres 0–9 avec plusieurs polices système, des tailles de
24–48 px et des rotations ($-15°$ à $+15°$) ; recadrage sur la boîte englobante
de l'encre ; redimensionnement en conservant le ratio ; centrage dans une tuile
$40\times40$ avec marge fixe. La normalisation est ce qui rend la comparaison pixel à
pixel possible : sans elle, la distance mesure l'alignement, pas la forme.

**Point de rigueur.** Le rendu synthétique donne la vérité terrain gratuitement, mais
introduit un biais : les polices de test doivent être **disjointes** des polices
d'entraînement, sinon l'accuracy mesure la capacité à mémoriser un rendu, pas à lire.

### 3.2 Filtre médian

**Idée.** Supprimer le bruit impulsionnel sans flouter les contours.

**Formalisation.** Chaque pixel prend la médiane de son voisinage $k\times k$ (3×3 ou
5×5). Contrairement à la moyenne, un pixel aberrant isolé ne contamine pas le
résultat ; un bord reste net car la médiane est un sélecteur d'ordre, pas un
lissage. Limite : un trait fin de 1 pixel disparaît si $k$ dépasse son épaisseur.

### 3.3 Morphologie mathématique

**Formalisation.** Avec un élément structurant $B$ :

- érosion : $(A\ominus B)(x)=\min_{b\in B} A(x+b)$ — rétrécit les zones claires,
  élimine les îlots de bruit ;
- dilatation : $(A\oplus B)(x)=\max_{b\in B} A(x-b)$ — épaissit, bouche les trous ;
- ouverture $= (A\ominus B)\oplus B$ — supprime les petits objets, conserve la taille
  des grands ;
- fermeture $= (A\oplus B)\ominus B$ — comble les trous et fissures.

**Ordre et paramètres :** médian → normalisation → seuillage (Otsu) → ouverture →
fermeture. L'ordre est **vérifié empiriquement** (trois ordres candidats, accuracy
mesurée) et non affirmé. Taille de $B$ : 1 à 3 pixels, contrainte par l'épaisseur des
traits après normalisation. Voir [ADR-0010](adr/ADR-0010-pipeline-morphologique.md).

### 3.4 Classification par plus proche voisin

**Formalisation.** Pour un caractère normalisé $q\in\mathbb{R}^{40\times40}$ et une
banque $\{t_i\}$, on prédit la classe de

$$
i^\star=\arg\min_i \lVert q-t_i\rVert_2 .
$$

Aucun apprentissage : c'est un mémoriseur. Ses défauts sont instructifs — sensible à
l'alignement, à l'anti-aliasing et à l'échelle — et doivent être mesurés (accuracy par
chiffre, matrice de confusion 10×10, robustesse au bruit et à la rotation).

**Lien industriel.** Contrôle d'un code lot/date imprimé sur l'étiquette. C'est un
**cas d'usage** : MVTec `bottle` ne fournit pas d'étiquettes textuelles, donc
l'évaluation se fait sur un jeu synthétique dédié, clairement identifié comme tel.

**Métriques M3 :** accuracy globale et par classe, matrice de confusion, accuracy en
fonction du niveau de bruit et de rotation, top-3, taux de rejet, couverture, accuracy
conditionnelle aux acceptés, latence par caractère. Périmètre : chiffres 0–9
uniquement, polices de test disjointes, données synthétiques. Voir `EVALUATION.md` §5.

---

## 4. Chapitre 3 — Traitement vidéo et analyse de mouvement → module M4

### 4.1 Soustraction de fond temporelle simple

**Formalisation.** $M_t = \mathbb{1}\left[\,|I_t-I_{t-\Delta}|>\tau\,\right]$, puis
nettoyage morphologique. Coût minimal, mais trois faillites prévisibles : mouvement
de caméra, changement d'illumination, et **effet fantôme** (le masque reste sur
l'ancienne position de l'objet). $\Delta$ et $\tau$ sont des paramètres à déclarer.

### 4.2 Soustraction de fond statistique : MOG2 et KNN

**MOG2.** Chaque pixel est modélisé par un mélange de $K$ gaussiennes (typiquement
3–5), mis à jour en ligne ; un pixel est « premier plan » si sa valeur est improbable
sous les composantes dominantes. Adaptation lente → robuste aux variations
progressives de lumière, sensible aux arrêts prolongés (l'objet finit par être
absorbé dans le fond).

**KNN.** Variante non paramétrique : on conserve les $k$ dernières valeurs observées
par pixel et on classe selon leur proximité. Plus réactif sur les changements
abrupts, plus sensible au bruit.

**Protocole.** Mêmes séquences, mêmes masques de vérité terrain, mêmes paramètres
déclarés ; on compare IoU, précision, rappel et stabilité sous variation
d'illumination. Le choix final se fait sur ces mesures, pas sur une préférence.

### 4.3 « Filtrage morphologique temporel »

Les masques issus de la soustraction sont bruités : ouverture pour retirer les
mouchetures, fermeture pour combler les trous internes. Il faut être précis à l'oral :
ce sont les **mêmes opérateurs spatiaux** appliqués à des masques issus d'une analyse
temporelle — pas un filtrage le long de l'axe temps.

### 4.4 Flot optique de Lucas-Kanade

**Hypothèse.** Luminance constante au cours du déplacement :
$I(x+u,\,y+v,\,t+1)=I(x,y,t)$, d'où l'équation linéarisée
$I_x u+I_y v+I_t=0$. Sur une fenêtre, on résout au sens des moindres carrés un
système $2\times2$ — inversible seulement si la fenêtre contient du gradient dans deux
directions, d'où la détection préalable de coins par **Shi-Tomasi** (valeur propre
minimale de la matrice de structure au-dessus d'un seuil). La version pyramidale gère
les déplacements supérieurs à la fenêtre.

**Validation aller-retour.** On suit le point de $t$ vers $t+1$, puis de $t+1$ vers
$t$ ; si le retour s'écarte de plus de $\varepsilon$ pixels, le point est écarté. Cela
supprime les appariements instables (occultations, textures répétitives) au prix d'un
double calcul.

### 4.5 Suivi par densité de couleur (MeanShift)

**Formalisation.** On modélise la cible par un histogramme de teinte HSV. La
rétroprojection transforme chaque pixel en probabilité d'appartenir à la cible ; le
MeanShift déplace itérativement la fenêtre vers le mode de cette distribution
(espérance pondérée), jusqu'à convergence. Aucun apprentissage, mais une faiblesse
structurelle : deux objets de même teinte sont indiscernables.

**Métriques M4 :** IoU du masque de mouvement vs vérité terrain, précision/rappel,
erreur d'extrémité du flot (EPE) sur translation synthétique connue, taux de points
rejetés par la validation aller-retour, IoU de suivi, FPS.

**Données.** Séquences synthétiques générées à partir d'images MVTec normales
(translation connue, éclairage contrôlé) : la vérité terrain est exacte, ce qui rend
l'EPE mesurable. Une séquence réelle peut être ajoutée en démonstration, sans
prétendre à une validation.

---

## 5. Chapitre 4 — Vision 3D et reconstruction → module M5

### 5.1 Stéréoscopie passive (StereoSGBM)

**Formalisation.** Pour une paire rectifiée, la disparité $d=x_L-x_R$ donne la
profondeur

$$
Z=\frac{f\,B}{d},
$$

avec $f$ focale en pixels et $B$ base stéréo. SGBM (Semi-Global Matching) agrège un
coût de correspondance le long de plusieurs directions avec des pénalités $P_1$
(écart de 1) et $P_2$ (écart plus grand), ce qui lisse les surfaces tout en préservant
les discontinuités. Paramètres à déclarer : taille de bloc, plage de disparité
(multiple de 16), $P_1=8\cdot3\,b^2$, $P_2=32\cdot3\,b^2$, ratio d'unicité, contrôle
gauche-droite, filtre de mouchetures.

**Limites à mesurer, pas à cacher :** zones sans texture (vitre transparente, fond
uni), occultations, et **erreur proportionnelle au carré de la distance**
($\sigma_Z \approx Z^2\sigma_d/(fB)$).

### 5.2 Structure from Motion (SfM)

**Pipeline minimal.** SIFT (extrema de différence de gaussiennes, orientation
dominante, descripteur 128 dimensions) → appariement → **test du ratio de Lowe**
(le meilleur voisin doit être nettement meilleur que le second, typiquement
$0{,}7$–$0{,}8$) → matrice essentielle $E$ par méthode des 5 points + **RANSAC** →
décomposition $E=[t]_\times R$ → sélection de la solution par chéirality →
**triangulation** des points.

**Point de rigueur.** En monoculaire, l'échelle est **non observable** : la
reconstruction est définie à un facteur d'échelle près. Toute erreur en mètres serait
donc fictive ; on rapporte l'erreur de rotation (degrés), l'erreur de direction de
translation (degrés) et l'erreur de reprojection (pixels). Un ajustement de faisceaux
complet est hors périmètre et doit être dit.

### 5.3 Lumière structurée (vision active)

**Formalisation.** On projette $N$ franges sinusoïdales déphasées :
$I_k(x)=A+B\cos\!\left(2\pi f x+\varphi+\tfrac{2\pi k}{N}\right)$. La phase est
retrouvée par

$$
\varphi=\operatorname{atan2}\!\left(\sum_k I_k\sin\tfrac{2\pi k}{N},\ \sum_k I_k\cos\tfrac{2\pi k}{N}\right),
$$

modulo $2\pi$ ; il faut la **dérouler** (décalage temporel, code de Gray ou
multi-fréquences). La hauteur se déduit de la différence de phase entre la surface et
un plan de référence, via une calibration phase → hauteur.

**Pourquoi c'est le bon endroit pour l'idée « précision micrométrique » :** la
résolution dépend du pas de frange et du rapport signal/bruit, pas de la texture de
l'objet. C'est exactement l'inverse de la stéréo passive.

### 5.4 Caméra temps de vol (ToF)

**Formalisation.** La caméra fournit $Z$ par pixel ; le modèle sténopé permet la
rétroprojection

$$
X=\frac{(u-c_x)\,Z}{f_x},\qquad Y=\frac{(v-c_y)\,Z}{f_y},\qquad Z=Z .
$$

Les erreurs dominantes sont le bruit de mesure (croît avec $Z$), les pixels mixtes
aux bords et les trajets multiples. Le module simule un bruit dont l'**écart-type**
suit $\sigma_Z(Z)=\sigma_0+\alpha Z^2$ (unités : mm et mm/m²), et non un « bruit
proportionnel à $Z^2$ » sans préciser s'il s'agit de la variance ou de l'écart-type.

**Métriques M5 :** taux de pixels erronés en disparité (seuils 1 et 3 px), RMSE de
profondeur ; erreur de rotation/translation et erreur de reprojection pour le SfM ;
RMSE de hauteur (mm) pour la lumière structurée ; RMSE du nuage (mm) pour le ToF.

**Données.** Paires stéréo et franges synthétiques à vérité terrain exacte, plus un
jeu stéréo public léger pour confronter au réel. Le choix définitif du jeu public est
repoussé à l'implémentation (voir `DATA_PROTOCOL.md`).

---

## 6. Matrice de couverture du cahier des charges

Chaque opération exigée est traitée au moins une fois, avec sa justification.

| Exigence du cahier des charges | Module(s) | Justification courte |
|---|---|---|
| Lecture / affichage, extraction de frames | M1, M4 | base de tout pipeline ; `VideoCapture` pour les séquences |
| Luminance, contraste, histogramme | M2, M3 | diagnostic d'exposition avant segmentation ; Otsu sur histogramme |
| Bruit, échantillonnage, quantification | M2, M3, M5 | quantification K-Means, bruit impulsionnel OCR, bruit ToF |
| Filtrage (moyenneur, gaussien, médian) | M3, M5 | médian pour le poivre et sel, gaussien pour le bruit capteur |
| Contours (Sobel, Laplacien, Canny) | M1, M2 | gradients HOG, lecture des bords de défaut |
| Segmentation (seuillage, couleur, régions) | M2, M3, M4 | SLIC/RAG, Otsu + morphologie, masques de mouvement |
| Caractéristiques (forme, couleur, texture, HOG/LBP) | M1, M2, M4 | HOG/LBP pour M1, LAB pour M2, histogramme HSV pour M4 |
| Tâche définie (classification / détection / segmentation) | M1–M5 | tableau ci-dessus, une tâche par module |
| Préparation des données et annotations | `data/` | manifestes, splits, générateurs à vérité terrain |
| Référence classique | M1 HOG/LBP, M2, M3 | baseline explicable avant toute méthode profonde |
| Approche ML/DL | M1 ResNet18, PatchCore | transfert gelé, banque de mémoire |
| Évaluation de la généralisation, erreurs, biais, limites | `EVALUATION.md` | métriques + analyse d'erreurs + IC bootstrap |

## 7. Ce que le cours ne couvre pas et que le projet ajoute

| Ajout | Pourquoi | Statut |
|---|---|---|
| One-Class SVM | poser le problème one-class de façon rigoureuse | cœur, évalué |
| ResNet18 gelé | représentation profonde sans entraînement | cœur, évalué |
| PatchCore | comparaison locale à une mémoire du normal | cœur, évalué |
| AUROC/AP image et pixel | métriques standard de la littérature | cœur, évalué |

Ces ajouts sont **assumés comme hors programme** : ils servent la qualité
scientifique du projet et sont présentés comme tels, pas comme du contenu de cours.

## 8. Ce qu'il faut savoir expliquer à l'oral

1. Pourquoi un défaut de 30 pixels peut-il disparaître dans une fusion de régions ?
2. Qu'est-ce qui distingue une belle segmentation d'une détection correcte ?
3. Pourquoi normaliser un caractère en 40×40 avant un 1-NN, et que se passe-t-il
   sans normalisation ?
4. Pourquoi le filtre médian préserve-t-il mieux un contour qu'un moyenneur ?
5. Différence entre ouverture et fermeture, et dans quel ordre les enchaîner ?
6. Pourquoi la soustraction de fond simple produit-elle un fantôme ?
7. Pourquoi Lucas-Kanade a-t-il besoin de coins, et que mesure la validation
   aller-retour ?
8. Pourquoi la profondeur stéréo se dégrade-t-elle comme $Z^2$ ?
9. Pourquoi une reconstruction SfM monoculaire n'a-t-elle pas d'échelle ?
10. Pourquoi la lumière structurée est-elle plus précise que la stéréo passive sur
    une surface lisse ?
