# VDP1 : sprites, polygones, double tampon

## Registres (0x25D00000)
`TVMR` 0x00 (0 = 16 bits sans rotation), `FBCR` 0x02 (bit0 FCT, bit1 FCM, bit4 EOS), `PTMR` 0x04
(1 = tracer maintenant, 2 = tracer au changement de trame), `EWDR` 0x06 (couleur d'effacement),
`EWLR` 0x08 / `EWRR` 0x0A (zone d'effacement : `(x/8)<<9 | y`), `ENDR` 0x0C (arrêt forcé),
`EDSR` 0x10 (bit1 CEF fin du tracé courant, bit0 BEF fin du tracé précédent), `LOPR`/`COPR`.

## Table de commandes (32 octets, en VRAM VDP1, chaînées)
`CMDCTRL` (fin 0x8000, saut 0x1000/0x2000/0x3000, sens du caractère 0x10/0x20, fonction : 0 sprite
normal, 1 sprite à l'échelle, 2 sprite déformé, 4 polygone, 5 polyligne, 6 ligne, 8 clip
utilisateur, 9 clip système, 0xA coordonnées locales), `CMDLINK` (adresse/8), `CMDPMOD` (mode :
0x28 RGB 16 bits, 0x20 palette 256 via banque, 0x08 LUT 16 couleurs ; 0x04 gouraud ; 0x80 ECD off ;
0x40 SPD off = pixels de valeur 0 opaques ; 0x400 clip intérieur ; 0x1000 HSS), `CMDCOLR`,
`CMDSRCA` (adresse caractère/8), `CMDSIZE` (`(largeur/8)<<8 | hauteur`), `CMDXA..CMDYD`,
`CMDGRDA` (adresse table gouraud/8 : 4 couleurs RGB555, 16 = neutre par composante).

- **Sprite déformé** = caractère rectangulaire plaqué sur un quadrilatère quelconque : A haut-gauche,
  B haut-droite, C bas-droite, D bas-gauche du caractère. Pas de coordonnées de texture : pour
  n'afficher qu'une partie d'une texture, générer un caractère dédié (ou rééchantillonner).
- Largeur de caractère multiple de 8, hauteur quelconque ≤ 255.
- Tracé ligne par ligne du bord A-D au bord B-C : si le bord A-D est loin hors écran, retourner le
  quadrilatère et le caractère (`performance.md`, VDP1).
- Le gouraud ne donne un résultat correct qu'en mode RGB 16 bits.
- Pas de z-buffer : algorithme du peintre (tri arrière → avant), clip utilisateur rectangulaire
  pour limiter le dessin à la fenêtre d'un portail.
- Pas de clipping au plan proche : les sommets derrière la caméra doivent être évités (rayon de
  collision du joueur > plan proche ; découper finement le décor proche).

## Double tampon en mode manuel (le plus fiable)
```
construire la liste N (banque de commandes alternée)
fermer la liste (dernière commande → commande END)
attendre la fin du tracé N-1 :  while (!(EDSR & 2));
FBCR = 3            // demander l'échange ; il a lieu à la FIN d'une VBlank
while (EDSR & 2);   // l'échange recopie CEF dans BEF et met CEF à 0 : il a eu lieu
PTMR = 1            // tracer la liste N dans le nouveau tampon de travail
```
- **Lancer `PTMR=1` avant l'échange bloque le jeu** : si la liste est courte, le tracé finit avant
  l'échange, qui efface CEF, et l'attente de fin de tracé ne finit jamais. Mednafen peut ne rien
  montrer alors que la console se fige sur un écran noir.
- **CEF déjà à 0 au départ** (première image, retour au mode manuel) : `EDSR` ne prouve plus rien.
  Laisser passer deux fins de VBlank et quelques lignes avant `PTMR=1`.
- **Jamais avec l'affichage coupé** (`TVMD` bit 15 à 0) : le bit VBLANK de `TVSTAT` reste à 1 et
  toute attente de transition est sans fin.
- **Borner toutes ces attentes** (quelques VBlanks) et compter les abandons : un compteur à 0 sur
  console est la preuve que la synchronisation est bonne.

## Effacement
Le plus simple : première commande = polygone plein écran de la couleur de fond. La couleur
0x0000 est transparente et laisse voir le VDP2 (ciel, fond) ; 0x8000 = noir opaque.

## Budget
512 Ko de VRAM : tables de commandes (double banque), tables gouraud, puis caractères. Un
caractère 64×64 RGB fait 8 Ko : prévoir un cache LRU de caractères régénérés à la demande et des
versions 32×32 et 16×16 pour le lointain. Le remplir assez vite est souvent le vrai problème : voir
`performance.md`.
Donner une limite à la liste de commandes et compter les commandes perdues : un débordement
silencieux affiche des morceaux d'images fausses.
