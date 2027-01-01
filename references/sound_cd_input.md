# Son, CD et manettes

## SCSP piloté directement par le SH-2 (sans pilote 68000)
Méthode utilisée par PowerSlave (SlaveDriver) : arrêter le 68000 (SMPC `SNDOFF`=7), copier les
échantillons PCM en RAM son (0x25A00000, 512 Ko, accès 16 bits), puis programmer les 32 slots.
Registres d'un slot : base `0x25B00000 + 0x20*slot` (mots 16 bits) :
| Offset | Contenu |
|---|---|
| +0x00 | bit12 KYONEX (appliquer), bit11 KYONB (key on), bits 6-5 boucle, bit4 PCM 8 bits, bits 3-0 = adresse début bits 19-16 |
| +0x02 | adresse début bits 15-0 |
| +0x04 / +0x06 | début / fin de boucle (en échantillons) |
| +0x08 / +0x0A | enveloppe (AR, D1R, D2R, RR…) ; 0x001F / 0x000F = attaque instantanée |
| +0x0C | atténuation totale (TL) 0-255 |
| +0x10 | hauteur : bits 14-11 OCT (signé), bits 9-0 FNS ; f = 44100 × 2^OCT × (1 + FNS/1024) |
| +0x16 | DISDL (bits 15-13, niveau sortie directe), DIPAN (bits 12-8, panoramique) |

- Volume maître : `0x25B00400 = 0x0200 | vol(0-15)` (aussi le mode 4 Mbit).
- Couper un son : effacer KYONB puis écrire KYONEX.
- Rendre audibles les pistes CD-DA : octets EFSDL/EFPAN des voix 16 (gauche) et 17 (droite),
  `0x25B00217 = 0xFF` et `0x25B00237 = 0xEF`. PowerSlave écrit 0x25B00220 par erreur : le côté droit
  est alors perdu. Panoramique : le bit 4 atténue la **droite**. Contrôler sur un enregistrement WAV.
- Les échantillons 8 bits sont signés (convertir depuis l'unsigned 8 bits courant : `x ^ 0x80`).

## CD : fichiers et musique
- GFS (libcd) : `GFS_Init`, `GFS_NameToId`, `GFS_Open`, `GFS_Fread`/`GFS_NwCdRead` +
  `GFS_NwExecOne`, `GFS_SetTmode(h, GFS_TMODE_CPU)` pour éviter les DMA. Voir toolchain.md
  pour l'utiliser sans `slInitSystem`.
- Musique : `CDC_CdPlay` avec `CDC_PLY_STYPE=CDC_PTYPE_TNO`, `STNO`=piste, `ETNO`=piste,
  `PMODE` = 0x0F (répétition infinie) ou 0. `CDC_TgetToc` donne les FAD des pistes.
- Ouverture du capot : `CDC_GetHirqReq() & CDC_HIRQ_DCHG` → revenir au BIOS (`SYS_EXECDMP()`),
  comportement attendu par Sega.

## Manettes (SMPC INTBACK)
Lancer INTBACK en **fin** de VBlank (`IREG0=0, IREG1=0x08, IREG2=0xF0`) et lire les OREG dès que
`SF` retombe : au début de la VBlank suivante, ou au plus tard juste avant la commande suivante, qui
sinon écrase le résultat (symptôme : aucune manette). Envoyer les autres commandes SMPC (SSHON,
SNDOFF…) interruptions masquées, par la même fonction.
Pad numérique : ID 0x02, 2 octets ; pad analogique 3D : ID 0x16, 6 octets (boutons, X, Y, R, L).
Si `SR & 0x20` (données restantes), écrire `IREG0=0x40` (BREAK). Combinaison A+B+C+Start :
retour au BIOS (convention Sega).

Au début d'un niveau, ignorer les boutons déjà tenus : le START du menu mettrait le jeu en pause.

## Sauvegarde (BUP du BIOS)
`BUP_Init` demande 16 + 8 Ko de travail, à allouer le temps de l'opération. Écrire une signature, une
version et une somme de contrôle, borner les valeurs relues, et **prévenir le joueur si l'écriture
échoue** (la mémoire interne est souvent pleine). La date vient de l'horloge du SMPC.
