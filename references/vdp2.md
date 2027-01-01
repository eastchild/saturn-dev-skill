# VDP2 : affichage, couches, couleurs

## Registres de base (0x25F80000)
| Reg | Offset | Usage |
|---|---|---|
| TVMD | 0x00 | bit15 DISP (affichage), bits 5-4 lignes (0 = 224, 1 = 240, 2 = 256), bits 2-0 largeur (0 = 320, 1 = 352) |
| TVSTAT | 0x04 | bit3 VBlank, bit2 HBlank, bit0 PAL |
| RAMCTL | 0x0E | bits 13-12 mode CRAM (0 = 1024 couleurs RGB555, 1 = 2048 RGB555, 2 = 1024 RGB888) |
| CYCA0L.. | 0x10-0x1E | cycles d'accès VRAM des couches NBG (0xEEEE = aucun accès) |
| BGON | 0x20 | activation des couches NBG0-3, RBG0-1 |
| BKTAU/BKTAL | 0xAC/0xAE | adresse (en mots) de la couleur de fond en VRAM |
| SPCTL | 0xE0 | type de données sprite (bits 3-0), bit5 mode mixte palette/RGB |
| PRISA..PRISD | 0xF0-0xF6 | priorités des registres sprite 0-7 (3 bits chacun ; 0 = invisible) |
| PRINA/PRINB/PRIR | 0xF8-0xFC | priorités NBG0-3, RBG0 |
| CLOFEN/CLOFSL | 0x110/0x112 | activation et choix (A/B) du décalage de couleur par couche (bit6 = sprites) |
| COAR/G/B, COBR/G/B | 0x114-0x11E | décalages signés 9 bits (fondus, flashs de dégâts) |

## Initialisation minimale « tout en VDP1 »
TVMD=0x0010 (320×240, coupé), RAMCTL=0x1000, BGON=0, SPCTL=0x0021 (type 1, mixte), PRISA..D =
0x0606, couleur de fond au dernier mot de VRAM (BKTAU=3, BKTAL=0xFFFF), puis TVMD|=0x8000.
Les pixels RGB du VDP1 (bit15 = 1) s'affichent avec la priorité du registre sprite 0 ; les pixels
palette lisent la CRAM à l'index (banque | pixel).

## Astuces
- Écran de diagnostic sans aucun autre code : changer la couleur de fond à chaque étape
  d'initialisation et mettre les priorités sprites à 0 ; la couleur figée indique l'étape bloquante.
- Les fondus « écran noir / blanc » se font par décalage de couleur sur toutes les couches
  (CLOFEN = 0x7F) sans toucher aux palettes.
- **Panneau, titre, textes** : un plan NBG0 en bitmap 512 x 256, 256 couleurs, ne coûte rien au
  VDP1. Sa priorité par rapport aux sprites le met dessus ou dessous ; la couleur 0 est
  transparente (déplacer le vrai noir sur un autre indice).
- **Zone visible** : les téléviseurs coupent le haut et le bas des 240 lignes, l'émulateur non.
  Garder textes, valeurs et jauges entre les lignes ~18 et 224.
- Défilement vertical : le bitmap de 256 lignes reboucle ; écrire chaque ligne entrante à la place
  de celle qui vient de sortir.
- Un ciel ou un fond : couche NBG en bitmap ou en caractères, placée sous les sprites ; les
  pixels VDP1 de valeur 0x0000 sont transparents.
