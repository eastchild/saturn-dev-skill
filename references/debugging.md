# Tester et déboguer sans intervention humaine

## Mednafen piloté par script
- Mednafen (Windows : archive officielle `mednafen-x.y.z-win64.zip`) + BIOS `mpr-17933.bin`
  (US/EU) et `sega_101.bin` (JP), passés par `-ss.bios_na_eu` / `-ss.bios_jp`.
- `MEDNAFEN_HOME` vers un dossier de travail ; le premier lancement peut prendre > 10 s.
- Touches de commande envoyées par `PostMessage` à la fenêtre : **F9** capture (`snaps/`),
  **F5** sauvegarde d'état (`mcs/*.mc0`), **F12** quitte proprement. Les touches de *jeu* ne sont
  lues que si la fenêtre a le focus : compiler une variante `AUTOTEST` qui rejoue un script
  d'entrées (durée en trames + boutons) pour des tests reproductibles.
- Le BIOS met ~10 s (logo + licence) avant de lancer le jeu.
- **Plus vite que le temps réel** : `nothrottle 1` (temps émulé inchangé, donc mesures valables).
- **Plusieurs émulateurs à la fois** : un `MEDNAFEN_HOME` par instance, sinon captures, états et
  mémoires de sauvegarde se mélangent. Garder des processeurs libres.
- **`-ss.dbg_cem full`** émule tout le cache des SH-2. Par défaut, Mednafen n'émule que celui des
  données : le jeu y tourne 20 à 25 % trop vite, et les oublis de purge passent inaperçus.
  Mesurer et vérifier dans ce mode tout code partagé entre les deux SH-2.
- **Résultats de test en RAM**, à une adresse fixe avec une signature, relus dans la sauvegarde
  d'état : plus sûr et moins coûteux qu'un texte à l'écran. Écrire un drapeau « fini » en dernier.
- Vider le dossier `mcs/` avant un test, sinon on relit l'état d'une exécution précédente ; Mednafen
  garde une mémoire de sauvegarde par image de disque.
- `-soundrecord f.wav` (le fichier ne doit pas exister) enregistre le son, `-sound.volume 0` le rend
  muet pendant le test.
- `-qtrecord` avec le codec PNG produit des images inexploitables ; préférer les captures F9.

## Lire une sauvegarde d'état (`scripts/mednafen_state.py`)
Fichier gzip ; en-tête de 32 octets « MDFNSVST » ; sections nommées (32 octets) + taille (u32 LE),
contenant des variables (longueur du nom, nom, taille u32 LE, données). Utile :
- `SH2-M` / `SH2-S` : `R` (16 × u32 LE), `PC`, `CtrlRegs` = SR, GBR, VBR, `SysRegs` = MACH, MACL, PR ;
- `MAIN` : `WorkRAML` / `WorkRAMH` (mots 16 bits petit-boutistes : inverser les octets) ;
- `VDP1` : `VRAM`, `FBCR`, `PTMR`, `EDSR`, `DrawingActive` ; `SCU` : `IMask`, `IPending` ;
  `SMPC` : `OREG` (dernières données manettes).
Avec le `.map` de l'édition de liens on obtient la fonction où tourne chaque CPU et la pile.

## Diagnostics typiques
| Observation | Interprétation |
|---|---|
| PC maître = 0x0600094E-0x06000956, SR=0xF0 | exception non gérée ; PC fautif et SR empilés en R15 |
| PC dans `SPR_WaitDrawEnd`, VDP1 `DrawingActive=0`, `EDSR=1` | tracé jamais lancé après l'échange de tampons |
| PC dans une attente de `vtimer` | vérifier que l'ISR VBlank est enregistrée et démasquée |
| OREG manette = `F1 02 FF FF` alors qu'une touche est « appuyée » | l'émulateur ne reçoit pas l'entrée |

## Marqueurs visuels
Changer la couleur de fond VDP2 (et masquer les sprites) à chaque étape d'initialisation : la
couleur figée sur la capture localise le blocage sans débogueur.
Garder ce principe dans la version finale : une couleur unie par panne (mémoire épuisée, esclave
muet, DMA sans fin, erreur du CD, SMPC muet). Sur console, c'est le seul message que le joueur peut
rapporter.

## Ce que l'émulateur ne montre pas
Échange des tampons VDP1 au mauvais moment, bords d'écran coupés par le téléviseur, DMA non aligné,
lectures en cache périmées (sauf `-ss.dbg_cem full`). Annoncer comme « vérifié sous émulateur » ce
qui n'a pas tourné sur console, et borner toute attente d'un registre matériel.

## Outils hors-ligne
Valider les conversions d'assets en Python avant de passer sur console : réexporter les textures
en PNG, reconstruire une vue de dessus des niveaux convertis en simulant exactement le code de
génération des caractères (masques, fenêtres de texture).
