---
name: saturn-dev
description: Développer, porter et déboguer des jeux pour la Sega Saturn (SH-2 x2, VDP1, VDP2, SCU, SMPC, SCSP, bloc CD). À utiliser pour écrire du code Saturn en C/assembleur SH-2, choisir et configurer une toolchain (sh-elf-gcc, Jo Engine/SGL, libyaul, SaturnRingLib), construire une image CD bootable (IP.BIN, ISO9660, CUE/BIN avec pistes CD-DA, SAROO), convertir des assets, et tester/déboguer sous émulateur (Mednafen, Ymir, Kronos) ou sur console. Sega Saturn homebrew development, porting, debugging and optimization; use it for any Saturn, SH-2, VDP1, VDP2, SCSP or SGL question.
license: MIT
compatibility: Aucun modèle ni assistant particulier. Python 3 pour les scripts, numpy pour mkcd.py, Windows et Mednafen pour run_mednafen.py.
---

# Développement Sega Saturn

Ce skill est autonome : il ne suppose aucun outil propriétaire au-delà de ce qui est cité, et
fonctionne avec n'importe quel modèle.

## Mode d'emploi pour l'assistant

- **Langue** : répondre dans celle de l'utilisateur, même si ces fiches sont en français.
- **Chemins** : `references/…` et `scripts/…` partent du dossier de ce fichier, pas de celui du projet.
- **Lire peu** : ouvrir seulement la fiche utile à la question (liste plus bas), pas toutes.
- **Sans accès aux fichiers** : demander à l'utilisateur de coller la fiche utile, en la nommant.
- **Sans accès aux commandes** : donner la commande à lancer et demander son résultat. Ne jamais
  annoncer un résultat qui n'a pas été vu.
- **Ne pas deviner** une adresse, un registre ou un bit : s'il n'est pas dans les fiches, le dire et
  renvoyer à la documentation du matériel.

## Quand l'utiliser

- Écrire ou porter un jeu / une démo Saturn (homebrew).
- Construire une image disque qui démarre sur émulateur, sur console via ODE (SAROO, Satiator,
  Fenrir…) ou sur CD gravé.
- Diagnostiquer un écran noir, un plantage, un blocage dans une bibliothèque Sega (GFS, SND…).

## Démarche recommandée

1. **Choisir la base logicielle** (voir `references/toolchain.md`) :
   - *Jo Engine* : la plus simple sous Windows ; fournit sh-elf-gcc 9.3, la SGL 3.02, libcd (GFS/CDC),
     libsnd, mkisofs. Idéal pour du code basé SGL/SBL.
   - *libyaul* : 100 % libre, GCC récent, API bas niveau propre ; demande un environnement Unix/MSYS2.
   - *SaturnRingLib* : C++23 au-dessus de la SGL, GCC 14.
   - *Bare-metal + quelques objets SGL* : possible (c'est ce que fait le portage AB3D), mais lire
     les pièges ci-dessous.
2. **Valider la chaîne de boot dès le premier jour** avec un programme minimal qui change la
   couleur de fond VDP2 (`references/boot_and_disc.md`, `scripts/mkcd.py`).
3. **Automatiser les tests sous émulateur** (`references/debugging.md`, `scripts/run_mednafen.py`,
   `scripts/mednafen_state.py`) : captures d'écran périodiques, sauvegardes d'état analysées pour
   lire le PC des deux SH-2, la pile et la RAM.
4. **Construire le pipeline d'assets hors-ligne** (Python) : tout ce qui peut être précalculé
   (formats de niveau, textures 8/16 bits, palettes RGB555, sons PCM, tables) l'est, en big-endian
   et avec la même disposition mémoire que les structures C du SH-2.
5. **Itérer par petites étapes vérifiables** : boot → affichage → chargement fichier → rendu →
   entrées → son → logique de jeu.
6. **Mesurer avant d'optimiser** (`references/performance.md`) : par phase, en tournant sur place,
   dans toutes les salles, avec l'émulation complète du cache.

## Pièges majeurs (vérifiés en pratique)

| Symptôme | Cause | Remède |
|---|---|---|
| `cc1.exe` échoue sans message | DLL de la toolchain absentes du PATH | ajouter `Compiler/WINDOWS/bin` au PATH du processus |
| En-têtes SGL de Jo Engine : erreurs de syntaxe dans les commentaires | commentaires traduits devenus imbriqués (`/* … /* … */`) | corriger les copies (`scripts/fix_sgl_headers.py`) |
| Variables de libcd/SGL à des adresses décalées (lecture longue non alignée → exception) | objets SGL convertis depuis COFF : relocations fausses si l'on lie en ELF | `OUTPUT_FORMAT("coff-sh")` dans le script de liens, puis `objcopy -O binary` |
| `GFS_Init` bloque, ou fonctions DMA SGL qui ne finissent jamais | ces fonctions utilisent la zone de travail SGL via **GBR = 0x060FFC00** et un octet d'état mis à jour par l'ISR de fin de DMA installée par `slInitSystem` | sans `slInitSystem` : `ldc 0x060FFC00,gbr` au démarrage, effacer 0x060FFC00-0x06100000, garder la pile **en dessous**, et réimplémenter `DMA_ScuStart`/`DMA_ScuGetStatus` en lisant `DSTA` (0x25FE007C) |
| Écran figé, `SPR_WaitDrawEnd` boucle | tracé VDP1 lancé avant l'échange manuel des tampons : l'échange recopie CEF dans BEF et remet CEF à 0 | après `FBCR=3`, attendre que `EDSR&2` retombe, *puis* `PTMR=1` ; cas de CEF déjà à 0 et bornes : `references/vdp1.md` |
| PC du maître dans 0x060009xx avec SR=0xF0 | gestionnaire d'exception par défaut du BIOS (erreur d'adresse, instruction illégale…) | lire PC/SR empilés à `R15` dans la sauvegarde d'état ; chercher l'accès non aligné |
| Rien ne s'affiche avant le jeu | `TVMD` bit 15 à 0, ou priorités sprites à 0 | voir `references/vdp2.md` |
| Entrées clavier envoyées à l'émulateur ignorées | Mednafen ne lit le clavier de jeu que fenêtre au premier plan | mode `AUTOTEST` compilé (script d'entrées) pour les tests automatiques |
| Marche sous émulateur, écran noir ou figé sur console | attente matérielle sans borne, échange VDP1 supposé fait, DMA non aligné | borner chaque attente, une couleur de fond par panne (`references/debugging.md`) |
| Texte ou jauges coupés sur le téléviseur | l'émulateur montre les 240 lignes | rester entre les lignes ~18 et 224 |
| Lent même en vue fixe dans les grandes salles | faces invisibles rejetées trop tard, `/` de libgcc, division matérielle attendue | codes de position par sommet, rejet avant tout calcul (`references/performance.md`) |
| Le maître calcule deux fois plus longtemps que l'esclave | partage du travail prévu d'avance | chacun prend les secteurs par un bout jusqu'à la rencontre (`references/performance.md`) |
| Le CPU attend la fin du tracé VDP1, surtout près d'un sol ou de l'eau | lignes parcourues hors écran, surface vue par la tranche | retourner les quadrilatères pour partir du côté visible (`references/performance.md`, VDP1) |
| Saccades quand on tourne, vue fixe fluide | trop de caractères VDP1 à fabriquer dans la même image | file de remplissage à deux SH-2, boucle en assembleur, budget par image (`references/performance.md`) |
| Texture fausse un court instant | caractère réutilisé alors que l'image en cours ou le VDP1 s'en sert | dater les emplacements ; prendre une version plus petite plutôt que d'écraser |
| Morceau de mur avec la texture d'une autre surface, même en vue fixe | plus de caractères demandés que de places dans la plus petite taille | compter les places pour la pire vue (`references/performance.md`) |
| L'esclave lit d'anciennes valeurs | son cache ne voit pas les écritures du maître | purger au début du travail, variables partagées sans cache, pas de ligne de 16 octets commune |
| Copie DMA vide ou fausse | source en WRAM basse, sur la pile ou non alignée sur 4 | source alignée en WRAM haute, sinon copie au CPU |
| Aucune manette vue | commande SMPC suivante lancée avant la lecture des OREG | lire le résultat d'abord (`references/sound_cd_input.md`) |
| Données statiques corrompues après init | débordement de tableau dans du vieux code (PSY-Q tolérait la disposition) | vérifier les tailles ; GCC place les variables différemment |

## Fichiers de référence

- `references/hardware.md` — carte mémoire, registres essentiels de chaque puce.
- `references/toolchain.md` — compilateur, options, crt0, script de liens, bibliothèques Sega.
- `references/boot_and_disc.md` — IP.BIN, ISO9660, fichier de boot, Mode 1/2352 (EDC/ECC), CUE/BIN, SAROO, régions/PAL.
- `references/vdp1.md` — listes de commandes, sprites déformés, gouraud, double tampon, effacement.
- `references/vdp2.md` — initialisation, priorités, CRAM, décalage de couleur, fond.
- `references/sound_cd_input.md` — SCSP sans pilote 68000, CD-DA, GFS/CDC, SMPC INTBACK.
- `references/debugging.md` — tests automatiques sous Mednafen, décodage des sauvegardes d'état.
- `references/performance.md` — mesurer, cache, boucles SH-2, géométrie, textures VDP1, travail à deux SH-2.
- `references/porting.md` — méthode de portage (assets, virgule fixe, double SH-2, perfs), publication et licences.

## Scripts

- `scripts/mkcd.py` — IP.BIN personnalisé, ISO9660, piste 1 en Mode 1/2352 avec EDC/ECC
  (vérifié à l'octet près contre un dump Redump), pistes CD-DA depuis des WAV, CUE multi-fichier.
- `scripts/run_mednafen.py` — lance une image, prend des captures F9 périodiques, envoie des touches,
  quitte ; `--state` (sauvegarde d'état), `--wav` (son), `--opt` (options Mednafen).
  Chemins par variables d'environnement, listées en tête du script.
- `scripts/mednafen_state.py` — lit une sauvegarde d'état Mednafen : registres SH-2 maître/esclave,
  symboles via le `.map`, pile, extraction de RAM.
- `scripts/fix_sgl_headers.py` — corrige les en-têtes SGL de Jo Engine (à ne pas publier : ils sont à Sega).
