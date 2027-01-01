# Matériel Saturn : l'essentiel pour programmer

## Processeurs
- 2 × Hitachi SH-2 (SH7604) à 28,6 MHz (26,8 MHz en mode 320 px « 26M »), big-endian.
  Cache 4 Ko par CPU (écriture *write-through*). Le **maître** démarre ; l'**esclave** est lancé
  par la commande SMPC `SSHON` (voir plus bas).
- Unité de division 32/64 bits intégrée à chaque SH-2 (0xFFFFFF00) : `DVSR`=diviseur (+0x00),
  `DVDNTH` (+0x10) / `DVDNTL` (+0x14) = dividende 64 bits, résultat lu dans `DVDNTL` (ou +0x1C).
  Une lecture du résultat bloque le CPU jusqu'à la fin (≈39 cycles). Non partagée entre CPU,
  mais partagée avec les interruptions du même CPU : masquer si une ISR divise aussi.
- MC68EC000 (son) à 11,3 MHz, arrêté/relancé par SMPC (`SNDOFF`=7, `SNDON`=6).

## Carte mémoire (vue SH-2 ; ajouter 0x20000000 pour un accès sans cache)
| Adresse | Contenu |
|---|---|
| 0x00000000 | BIOS ROM 512 Ko |
| 0x00100000 | SMPC (registres sur les octets impairs) |
| 0x00180000 | RAM de sauvegarde interne 32 Ko (octets impairs) |
| 0x00200000-0x002FFFFF | WRAM basse 1 Mo (DRAM, plus lente) |
| 0x01000000 / 0x01800000 | écrire un mot ici déclenche l'entrée de capture FRT de l'esclave / du maître (synchro inter-CPU) |
| 0x02000000-0x04FFFFFF | bus A : cartouche |
| 0x05800000 | bloc CD (registres 0x25890000, port de données 0x25818000) |
| 0x05A00000 | RAM son 512 Ko ; registres SCSP en 0x05B00000 |
| 0x05C00000 | VRAM VDP1 512 Ko ; tampon d'image 0x05C80000 ; registres 0x05D00000 |
| 0x05E00000 | VRAM VDP2 512 Ko ; CRAM 0x05F00000 (4 Ko) ; registres 0x05F80000 |
| 0x05FE0000 | registres SCU (DMA, DSP, interruptions, timers) |
| 0x06000000-0x060FFFFF | WRAM haute 1 Mo (SDRAM rapide). 0x06000000-0x06003FFF : travail BIOS + IP.BIN ; le programme est chargé en 0x06004000 |
| 0xFFFFFE00-0xFFFFFFFF | périphériques internes du SH-2 (FRT 0xFFFFFE10, cache 0xFFFFFE92, DIVU 0xFFFFFF00, DMAC 0xFFFFFF80) |

Purge du cache : écrire 0x10 puis 0x01 dans CCR (0xFFFFFE92), ou écrire dans la zone 0x40000000+adresse.
Les données partagées entre CPU doivent être lues sans cache (+0x20000000) ou après purge : le cache
d'un SH-2 ne voit pas ce que l'autre écrit, ni ce qu'un DMA écrit. Détail dans `performance.md`.

## Synchronisation des deux SH-2 (méthode Lobotomy / Jo Engine)
- Démarrage : SMPC `SSHOFF` (3), `SYS_SETSINT(0x94, fonction)` (vecteur BIOS du point d'entrée
  esclave), puis SMPC `SSHON` (2). L'esclave exécute la fonction avec la pile par défaut du BIOS.
- Boucle esclave : `while (!(FTCSR & 0x80));` (FTCSR = 0xFFFFFE11) ; travail ; `FTCSR=0` ; écrire
  `0xFFFF` en 0x21800000 pour signaler le maître. Le maître déclenche l'esclave en écrivant en
  0x21000000 et attend symétriquement sur son propre FTCSR.

## SCU
- Interruptions (vecteurs) : 0x40 VBlank-in, 0x41 VBlank-out, 0x42 HBlank-in, 0x43/0x44 timers,
  0x47 SMPC, 0x49/0x4A/0x4B fin DMA niveau 2/1/0, 0x4D fin de tracé VDP1.
  Masque `IMS` en 0x25FE00A0 (bit à 1 = masqué). Avec le BIOS : `SYS_SETUINT(vecteur, fonction)`
  enregistre une fonction C ordinaire, `SYS_CHGSCUIM(and, or)` modifie le masque.
- DMA : 3 niveaux, registres par canal tous les 0x20 octets depuis 0x25FE0000 :
  `DxR` lecture, `DxW` écriture, `DxC` nombre d'octets, `DxAD` incréments, `DxEN` (0x101 =
  activer+lancer), `DxMD` mode/facteur (7 = lancement immédiat). État global `DSTA` 0x25FE007C
  (niveau 0 : bit 4 en cours, bit 5 en attente ; tester les deux).
  Le DMA de la SCU **ne lit pas la WRAM basse** et exige une source alignée sur 4 octets : copier au
  CPU ce qui est sur la pile ou non aligné. Borner l'attente de fin.

## SMPC
- Registres : `COMREG` 0x2010001F, `SR` 0x20100061, `SF` 0x20100063, `IREG0-6` 0x20100001+2n,
  `OREG0-31` 0x20100021+2n. Protocole : attendre `SF&1==0`, `SF=1`, écrire les IREG, écrire COMREG,
  attendre `SF&1==0`, lire les OREG.
- `INTBACK` (0x10) : `IREG0=1` → statut (horloge BCD en OREG1-7, langue…) ; `IREG0=0, IREG1=0x08,
  IREG2=0xF0` → manettes. Format par port : octet d'état (0xF1 = 1 périphérique branché direct),
  octet ID (0x02 = pad numérique, 0x16 = pad analogique 3D), données (2 octets de boutons actifs à 0 :
  octet 1 = D G B H Start A C B, octet 2 = R X Y Z L).
- Autres commandes : `SSHON` 2, `SSHOFF` 3, `SNDON` 6, `SNDOFF` 7, `RESENAB` 0x19, `RESDISA` 0x1A.

## Résolutions et standards
- VDP2 `TVSTAT` (0x25F80004) bit 0 = 1 → console PAL (50 Hz). Bit 3 = VBlank en cours.
- NTSC : 224 ou 240 lignes ; PAL : 224, 240 ou 256 lignes. Prévoir les deux : les consoles
  européennes démarrent en 50 Hz (ou forcer 60 Hz si le joueur l'accepte).
