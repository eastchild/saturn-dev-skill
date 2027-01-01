# Disque bootable : IP.BIN, ISO9660, CUE/BIN, SAROO

## Chaîne de démarrage
1. Le BIOS lit les secteurs 0-15 de la piste de données (zone système ISO9660, 32 Ko) : c'est
   l'**IP.BIN**. Il vérifie le code de sécurité Sega et les codes de région, affiche le logo et
   l'écran de licence.
2. Il charge le **premier fichier du répertoire racine** (dans l'ordre ISO, donc trié par nom :
   nommer le binaire `0.BIN`) à l'adresse « 1st read address » de l'IP.BIN, puis y saute.

## En-tête IP.BIN (0x100 premiers octets, texte ASCII complété par des espaces)
| Offset | Taille | Champ |
|---|---|---|
| 0x00 | 16 | `SEGA SEGASATURN ` |
| 0x10 | 16 | identifiant éditeur (`SEGA TP xxxxx`) |
| 0x20 | 10 | numéro de produit |
| 0x2A | 6 | version `V1.000` |
| 0x30 | 8 | date `YYYYMMDD` |
| 0x38 | 8 | `CD-1/1  ` |
| 0x40 | 16 | régions compatibles (`JTUE` = toutes) |
| 0x50 | 16 | périphériques (`J` pad, `A` analogique, `M` souris…) |
| 0x60 | 112 | titre |
| 0xE0 | 4 | taille de l'IP (ex. 0x1800) |
| 0xE8 / 0xEC | 4 / 4 | piles maître / esclave (0 = défaut BIOS) |
| 0xF0 | 4 | 1st read address (0x06004000) |
| 0xF4 | 4 | taille du 1st read (0 = fichier entier) |

Suivent le code de sécurité (SYS_SEC), un bloc de code par région listée (SYS_AREJ/T/U/E) et
SYS_INIT. Le plus simple est de partir de l'`IP.BIN` de Jo Engine et de ne réécrire que l'en-tête.
Les codes de région présents doivent correspondre à la chaîne de régions.

## ISO9660
- Secteur 16 : descripteur primaire (identifiant système `SEGA SEGASATURN`), 17 : terminateur,
  puis tables de chemins (LE et BE), répertoires, fichiers. Noms 8.3 majuscules suivis de `;1`.
- Durée minimale d'une piste : 4 s (300 secteurs) ; compléter si besoin.

## Piste de données en 2352 octets (Mode 1)
Format le plus compatible (Redump) : synchro `00 FF×10 00`, en-tête MSF BCD + mode 1, 2048
octets utiles, EDC (CRC32 polynôme 0xD8018001 réfléchi, sur les 2064 premiers octets, stocké en
petit-boutiste), 8 octets nuls, ECC P (86×24) et Q (52×43) Reed-Solomon GF(2⁸) poly 0x11D.
`scripts/mkcd.py` l'implémente (numpy) et reproduit à l'octet près un dump Redump.
LBA → MSF : `fad = lba + 150`, `m = fad/4500`, `s = (fad/75)%60`, `f = fad%75`.

## Pistes audio (musique CD-DA)
PCM 44,1 kHz 16 bits stéréo petit-boutiste, compléter à un multiple de 2352. Mettre un prégap
de 2 s (150 secteurs de silence) au début du fichier de chaque piste audio et l'indiquer :
```
FILE "Jeu (Track 01).bin" BINARY
  TRACK 01 MODE1/2352
    INDEX 01 00:00:00
FILE "Jeu (Track 02).bin" BINARY
  TRACK 02 AUDIO
    INDEX 00 00:00:00
    INDEX 01 00:02:00
```
Les pistes audio sont jouées par le bloc CD (`CDC_CdPlay`) et mixées par le SCSP : régler les
niveaux EFSDL des entrées CD (octets 0x25B00217 et 0x25B00237, voir `sound_cd_input.md`).

## SAROO (lecteur optique émulé)
Copier le dossier contenant le `.cue` et ses `.bin` dans `SAROO/ISO/<nom>/` sur la carte SD.
Le format CUE multi-fichier ci-dessus convient. Tester d'abord sous Mednafen avec les mêmes fichiers.

## Régions et PAL
Avec `JTUE`, le disque démarre partout. Sur console PAL, le BIOS règle la vidéo en 50 Hz :
détecter `TVSTAT&1` et adapter le timing (vitesses en unités par trame, musique non affectée).
