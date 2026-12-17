# Lancer Frappé : Sous-Monde

Branche `sous-monde` : le jeu transposé dans l'univers de Sous-Monde. Pas de glace : une arène en plaques d'acier rouillées au fond de la ruche, on y joue en rollers ou en hover-blades. Les 8 équipes sont les maisons mères (Orvane, Velque, Esmère, Karrak, Teknar, Cendrin, Vigiles de la Citadelle, Ratfolk), et les joueurs portent des armes de corps à corps : coups, sang, hors de combat (20 s au banc, puis un remplaçant revient). Le vestiaire permet d'équiper chaque joueur d'une arme de sa maison. L'APK s'installe à côté de la version glace.

Coup d'arme : V / I (clavier), Y (manette), FRAPPE (tactile classique), toucher un adversaire (tactile simplifié). Changer de joueur passe sur LB / RB / gâchette gauche.

---


Hockey 16-bit à la NHL 94. Caméra en perspective (style « mode 7 » de la Super Nintendo). Par défaut, vue télé de côté à la FIFA : les filets à gauche et à droite, la caméra glisse avec le jeu. Python + pygame, un seul fichier, tout généré par code (sprites, patinoire, sons, musique).

## Ce qu'il y a dedans

- 5 contre 5 avec gardiens : passes, tir du poignet, lancer frappé (tenir le bouton), tir sur réception, poke checks, plaquages, poteaux, rebonds, arrêts
- 3 périodes de 1 à 10 minutes, prolongation, trois étoiles à la fin
- 8 équipes fictives, dont les Foreurs de Fragoria et les Ratfolk de Sanctum Ferox (univers Sous-Monde)
- Contre l'ordi (3 difficultés), 2 joueurs sur le même écran, démo ordi contre ordi
- Caméra : télé de côté (par défaut), verticale, ou verticale qui pivote aux lignes bleues
- Clavier, manette et contrôles tactiles (Android)

## Contrôles

Sans la rondelle, le bouton Passe fait un **poke check** et le bouton Tir un **plaquage**.

| | Clavier | Manette | Tactile |
|---|---|---|---|
| Patiner | flèches / WASD | stick gauche / croix | stick flottant à gauche |
| Passe / poke check | Z / J | A | PASSE / POKE |
| Tir (tenir = lancer frappé) / plaquage | X / K / Espace | X, B ou gâchette droite | TIR / PLAQUE |
| Changer de joueur | C / L / Maj gauche | Y, LB, RB ou gâchette gauche | CHANGE |
| Pause | Entrée / Échap | Start | II |

En 2 joueurs au clavier : J1 = WASD + F (passe) G (tir) R (changer), J2 = flèches + `.` (passe) `/` (tir) `,` (changer).

## Lancer

```
pip install pygame-ce
python lancerfrappe.py
```

## Builds

- `.github/workflows/build-windows.yml` : bâtit `LancerFrappe.exe` (PyInstaller)
- `.github/workflows/build-android.yml` : bâtit l'APK (Buildozer)

Les deux partent sur un tag `v*` (le fichier est attaché à la Release du tag) ou à la main dans l'onglet Actions. `python make_icon.py` régénère `icon.png` et `icon.ico`.
