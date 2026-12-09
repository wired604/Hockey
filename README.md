# Lancer Frappé

Hockey 16-bit à la NHL 94. La caméra en perspective (style « mode 7 » de la Super Nintendo) pivote de 180° selon la moitié de la glace où se trouve la rondelle : on regarde toujours vers le filet de la zone, donc la ligne de tir est toujours devant soi. Python + pygame, un seul fichier, tout généré par code (sprites, patinoire, sons, musique).

## Ce qu'il y a dedans

- 5 contre 5 avec gardiens : passes, tir du poignet, lancer frappé (tenir le bouton), tir sur réception, mises en échec, poteaux, rebonds, arrêts
- 3 périodes de 1 à 10 minutes, prolongation, trois étoiles à la fin
- 8 équipes fictives, dont les Foreurs de Fragoria et les Ratfolk de Sanctum Ferox (univers Sous-Monde)
- Contre l'ordi (3 difficultés), 2 joueurs sur le même écran, démo ordi contre ordi
- Caméra : suit la zone (par défaut), suit l'attaque, ou fixe
- Clavier, manette et contrôles tactiles (Android)

## Contrôles

| | Clavier | Manette | Tactile |
|---|---|---|---|
| Patiner | flèches / WASD | stick gauche / croix | stick flottant à gauche |
| Passe (défense : changer de joueur) | Z / J / C | A | PASSE |
| Tir (tenir = lancer frappé ; défense : mise en échec) | X / K / Espace | X, B ou gâchette droite | TIR |
| Pause | Entrée / Échap | Start | II |

En 2 joueurs au clavier : J1 = WASD + F (passe) G (tir), J2 = flèches + `.` (passe) `/` (tir).

## Lancer

```
pip install pygame-ce
python lancerfrappe.py
```

## Builds

- `.github/workflows/build-windows.yml` : bâtit `LancerFrappe.exe` (PyInstaller)
- `.github/workflows/build-android.yml` : bâtit l'APK (Buildozer)

Les deux partent sur un tag `v*` (le fichier est attaché à la Release du tag) ou à la main dans l'onglet Actions. `python make_icon.py` régénère `icon.png` et `icon.ico`.
