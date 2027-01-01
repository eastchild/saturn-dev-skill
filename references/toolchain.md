# Toolchain et bibliothèques

## Compilateur
- Jo Engine (dépôt `johannes-fetz/joengine`, dossier `Compiler/`) fournit pour Windows
  `sh-elf-gcc` 9.3, binutils (`sh-elf/bin`), newlib (`libc.a`) et `libgcc`.
  **Ajouter `Compiler/WINDOWS/bin` au PATH** du processus, sinon `cc1.exe` échoue sans message.
- Options utiles : `-m2 -O2 -fomit-frame-pointer -fno-common -ffreestanding -fno-builtin
  -std=gnu99 -fgnu89-inline` (indispensable pour du vieux code utilisant `extern inline`).
- Les chemins contenant des espaces cassent GNU make : piloter la compilation depuis Python
  (subprocess avec listes d'arguments) est plus robuste sous Windows.
- `limits.h` peut manquer : fournir un `limits.h` minimal.

## Démarrage (crt0) et script de liens
- Le BIOS saute à l'adresse « 1st read address » de l'IP.BIN (en général 0x06004000) avec le
  fichier de boot déjà chargé. Le crt0 doit : placer la pile, effacer le BSS, appeler `main`.
- Si l'on utilise des objets SGL/libcd **sans** `slInitSystem` :
  - `ldc 0x060FFC00,gbr` : de nombreuses fonctions SGL adressent leur état via GBR ;
  - effacer 0x060FFC00-0x06100000 (zone de travail SGL) ;
  - pile maître sous 0x060FFC00 ; réserver aussi une pile pour l'esclave.
- **Lier en `OUTPUT_FORMAT("coff-sh")`** quand on utilise les bibliothèques SGL de Jo Engine :
  ce sont des objets convertis depuis COFF ; liés en ELF, leurs références à `.bss`/`.data`
  sont décalées de la taille de leur `.text` (symptôme : exception d'adresse dans libcd).
  `objcopy -O binary` produit ensuite le binaire à graver (`0.BIN`).
- Sections : inclure `SLSTART`, `SLPROG` (code SGL), `.text`, `.rodata`, `.data`, `.bss`, `COMMON`.
- Les symboles définis en assembleur SGL n'ont pas le préfixe `_` du C : y accéder avec
  `extern T nom __asm__("nom");`.

## Bibliothèques Sega disponibles dans Jo Engine (SGL 3.02, `LIB_ELF`)
| Fichier | Contenu | Remarques |
|---|---|---|
| `LIBSGL.A` | SGL complète | contient aussi `DMA_Scu*`, `CSH_*`, `slDMA*` en objets séparés |
| `LIBCD.A` | GFS (système de fichiers ISO) + CDC (commandes bloc CD) | GFS dépend de `DMA_Scu*` et `slDMA*` |
| `LIBSND.A` | pilote son SBL (nécessite `SDDRVS.TSK`) | inutile si l'on pilote le SCSP directement |
| `SEGA_SYS.A` | appels BIOS | la plupart sont des macros de `sega_sys.h` |
| `SYS_SEC.O`, `SYS_ARE*.O`, `SYS_INIT.O` | code de sécurité et de région de l'IP.BIN | déjà intégrés dans `Compiler/COMMON/IP.BIN` |

**Licence** : ces bibliothèques, leurs en-têtes et `IP.BIN` appartiennent à Sega. Ne pas les mettre dans
un dépôt public ; le code lié (`LIBCD.A` surtout) se retrouve aussi dans le jeu compilé. Voir
« Publier » dans `porting.md`.

Les en-têtes SBL « bas niveau » (sega_spr.h, sega_scl.h, sega_per.h, sega_mth.h, sega_dma.h) ne
sont **pas** fournis : écrire une petite couche de compatibilité (quelques centaines de lignes)
pour du code d'époque qui les utilise.

## GFS sans slInitSystem
`DMA_ScuGetStatus` de la SGL n'indique la fin d'un transfert que via un octet (GBR+0xBB+canal)
mis à jour par l'ISR de fin de DMA installée par `slInitSystem`. Remplacer `DMA_ScuStart` et
`DMA_ScuGetStatus` (garder `DMA_ScuSetPrm`, qui remplit le tampon `DMA_SCU_PRM0` : 3 canaux ×
5 mots R, W, C, AD, MD) :
```c
extern Uint32 DMA_SCU_PRM0[15] __asm__("DMA_SCU_PRM0");
static const Uint32 busyMask[3] = {0x00010030, 0x00020300, 0x00003000};
void DMA_ScuStart(Uint32 ch) {
    volatile Uint32 *r = (volatile Uint32 *)(0x25FE0000 + ch * 0x20);
    Uint32 *p = DMA_SCU_PRM0 + ch * 5;
    while (*(volatile Uint32 *)0x25FE007C & busyMask[ch]) ;
    r[4] = 0; r[0] = p[0]; r[1] = p[1]; r[2] = p[2]; r[3] = p[3]; r[5] = p[4]; r[4] = 0x101;
}
void DMA_ScuGetStatus(void *st, Uint32 ch) {
    *(Uint32 *)st = (*(volatile Uint32 *)0x25FE007C & busyMask[ch]) != 0;
}
```
Appeler aussi `DMA_ScuInit()` avant `GFS_Init`, et activer les interruptions VBlank avant si le
code d'erreur attend sur un compteur de trames.

## Alternatives
- libyaul (`yaul-org/libyaul`) : toolchain sh2eb-elf récente, pilotes libres VDP1/VDP2/CD/SMPC.
- SaturnRingLib : C++23 sur SGL, GCC 14, distribution zip.
- SaturnSDK (`SaturnSDK/Saturn-SDK-GCC-SH2`) : scripts pour bâtir GCC SH-2.
