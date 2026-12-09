# Lancer Frappé

Hockey 16-bit à la NHL 94. La caméra en perspective (style « mode 7 » de la Super Nintendo) pivote de 180° quand la rondelle franchit une ligne bleue : en zone d'attaque, on regarde toujours vers le filet, donc la ligne de tir est toujours devant soi. Python + pygame, un seul fichier, tout généré par code (sprites, patinoire, sons, musique).

## Ce qu'il y a dedans

- 5 contre 5 avec gardiens : passes, tir du poignet, lancer frappé (tenir le bouton), tir sur réception, poke checks, plaquages, poteaux, rebonds, arrêts
- 3 périodes de 1 à 10 minutes, prolongation, trois étoiles à la fin
- 8 équipes fictives, dont les Foreurs de Fragoria et les Ratfolk de Sanctum Ferox (univers Sous-Monde)
- Contre l'ordi (3 difficultés), 2 joueurs sur le même écran, démo ordi contre ordi
- Caméra : pivote aux lignes bleues (par défaut), suit l'attaque, ou fixe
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
