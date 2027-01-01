# Vitesse : mesurer, puis accélérer

Leçons d'un portage 3D texturé (moteur SlaveDriver, deux SH-2, cache de caractères VDP1). Les
chiffres viennent de Mednafen ; ils donnent des ordres de grandeur, pas des garanties.

## Mesurer
- **Chronomètre** : le FRT de chaque SH-2 (compteur 16 bits, octets 0xFFFFFE12 puis 0xFFFFFE13,
  horloge / 128 = 4,47 µs par pas). Il reboucle en ~0,29 s : soustraire en `unsigned short`.
- **Chronométrer par phase** (jeu, murs, chargement des textures, attente VDP1, échange), pas
  seulement l'image entière. Garder la **pire image** de chaque salle : la moyenne cache tout.
- **Mesurer en tournant sur place** dans chaque salle. En vue fixe, le cache de caractères est
  chaud et le coût des chargements est invisible.
- Écrire les relevés en RAM et les lire dans une sauvegarde d'état. Un texte de débogage à l'écran
  coûtait 3 à 8 ms par image, plus que ce que l'on cherchait.
- Un seul scénario automatique par question, rejoué à l'identique avant et après. Neutraliser ce
  qui dépend de la cadence (niveau de détail adaptatif, `dt`), sinon deux versions de vitesse
  différente ne dessinent pas la même chose.
- Contrôler le résultat autant que la vitesse : relire la VRAM dans la sauvegarde d'état, refaire
  les caractères en Python ou en C et comparer texel par texel.

## Le temps d'une image
- 60 Hz : 16,7 ms par VBlank. 30 images/s = 2 VBlanks pour le CPU **et** pour le VDP1. Une image de
  34 ms retombe à 20 images/s : ce sont les pointes qu'il faut réduire.
- Passer de 30 à 20 tout de suite, mais ne remonter qu'après une dizaine d'images rapides : une
  cadence qui alterne à chaque image se voit plus qu'une cadence basse.
- Faire dépendre le jeu du temps écoulé (ticks), jamais du nombre d'images.

## Mémoire et cache
- Cache de 4 Ko par SH-2, lignes de 16 octets. Deux tampons plus grands que le cache parcourus
  ensemble se chassent l'un l'autre : fondre les passes successives en une seule boucle.
- WRAM basse : remplir une ligne de cache coûte ~58 cycles. Y mettre ce qui est gros et lu en
  suite (textures), garder en WRAM haute ce qui est lu au hasard (palettes, tables, listes).
- Parcourir des centaines de structures éparpillées fait un défaut de cache chacune : chercher
  l'emplacement le plus ancien parmi 240 coûtait 0,35 ms **par chargement**. Deux tableaux
  `next/prev` de `short` (liste du plus ancien au plus récent) ramènent cela à presque rien.
- Le DMA de la SCU ne lit pas la WRAM basse et copie par mots de 32 bits : source en WRAM haute,
  alignée sur 4 au moins (16 pour ne partager aucune ligne de cache).

## Boucles internes : regarder l'assembleur
`sh-elf-gcc -S` d'abord. Sur SH-2, seul `r0` sert d'index (`@(r0,rn)`) : dès qu'une boucle a deux
lectures indexées, GCC 9 passe par la pile et dépasse 20 cycles par texel. À la main, ~8 cycles :
- **entrelacer deux texels**, pour qu'aucune instruction n'attende la lecture qui la précède ;
- **indice signé** : `mov.b` étend le signe. Échanger une fois pour toutes les deux moitiés de la
  palette de 256 couleurs et pointer au milieu évite un `extu.b` par texel ;
- mettre à l'avance le bit 15 (opaque) dans la palette plutôt qu'à chaque texel ;
- dérouler par 4, `dt` + `bf/s` avec une instruction utile dans l'emplacement de délai.
```
mov.w @r7+,r0 ; mov.w @r7+,r2 ; mov.b @(r0,r6),r1 ; mov r2,r0 ; mov.b @(r0,r6),r0
add r1,r1 ; add r8,r1 ; add r0,r0 ; mov.w @r1,r1 ; mov.w @(r0,r8),r3
mov.w r1,@r4 ; add r5,r4 ; mov.w r3,@r4 ; add r5,r4     ! r7 colonnes, r6 ligne, r8 palette
```
Une division par arête et par ligne se remplace par une division par arête puis des additions.

## Géométrie des murs et des sols
Gain obtenu : un tiers du temps de calcul, à dessin identique. Par ordre d'effet :
1. **Rejeter tôt.** Donner à chaque sommet projeté un code de position : 1 à gauche, 2 à droite,
   4 au-dessus, 8 au-dessous de la zone visible, 16 derrière la caméra. Une face dont les quatre
   codes ont un bit commun (`a & b & c & d`) est invisible : un seul test, avant la lumière, la
   texture et la découpe. Vérifier que les faces entièrement **derrière** la caméra passent par ce
   test : 165 par image prenaient sans raison le chemin le plus cher, celui de la découpe.
2. **Ne pas projeter** ce qui est derrière la caméra : le point n'a pas de sens et coûte une division.
3. **Diviseur matériel** : lancer la division (39 cycles), faire autre chose (lumière), lire le
   résultat à la fin. Condition : aucune interruption ne divise, sinon les masquer.
4. **Multiplier en 32 bits** quand un des termes est entier : `m * (v << 16) >> 16` donne les mêmes
   32 bits que `m * v`, sans `dmuls` ni recollage de deux registres.
5. **Pas de `/` dans une boucle** : le SH-2 n'a pas d'instruction de division entière complète et GCC
   appelle libgcc (7 % du temps ici). Décalage constant, diviseur matériel ou petite table.
6. **Écrire les commandes VDP1 par mots de 32 bits**, avec des structures `aligned(4)` : deux fois
   moins d'accès au bus que champ par champ en 16 bits. Pas de `memcpy` de 8 octets.
7. **Calculer une seule fois** ce qui est commun au mur (zone, limites) ou au bord de deux bandes.
8. Enlever les compteurs de diagnostic des boucles internes une fois l'enquête finie.

**Ne pas prévoir le partage entre les deux SH-2 : le laisser se faire.** L'esclave prend les secteurs
du plus proche au plus lointain, le maître dans l'autre sens, jusqu'à la rencontre (« File de
travail » plus bas). Partagés d'avance à nombre de polygones égal, le maître calculait 34 ms et
l'esclave 15 dans les pires images : une salle qui apparaît n'a pas de mesure de l'image précédente,
et un secteur lointain coûte plus par polygone. L'ordre de tracé ne change pas : l'esclave range ses
polygones par secteur, le maître les émet du plus lointain au plus proche. Le travail que seul le
maître peut faire (sprites) passe **en premier**, en sous-listes VDP1 (`JUMP_CALL`) : l'esclave prend
alors plus de secteurs.

**Mesurer les deux processeurs** : temps de chacun, attente et plus gros secteur, image par image,
puis moyenne des 10 % d'images les plus lentes. « Aucune attente » chez le maître ne veut pas dire
que le partage est bon : c'est l'autre qui dort. Un compteur qui mélange deux travaux (murs et
sprites) cache le vrai coupable.

**Prouver que rien ne change** : calculer une empreinte de la liste de commandes, des tables de
gouraud et des textures demandées pour des milliers de vues fixes, avec l'ancien et le nouveau code.
Ne hacher que les champs lus par le VDP1 (les mots inutilisés d'une commande gardent d'anciennes
valeurs) et ni les adresses ni le niveau de détail adaptatif, qui dépendent de la vitesse.

**Trouver où part le temps** : une interruption du chien de garde (WDT) qui note le PC interrompu,
puis `addr2line` et la carte du programme. Couper l'esclave pendant la mesure pour tout voir sur un
seul processeur. Un profil plat se corrige par l'algorithme (rejeter, ne pas refaire), pas en
passant une fonction en assembleur.

## Cache de caractères VDP1
Le VDP1 n'a pas de coordonnées de texture : chaque morceau découpé ou masqué est un caractère à
fabriquer. Quand on tourne, des dizaines arrivent dans la même image ; c'est là que part le temps.
1. Ne lire que les texels visibles : mettre le caractère à 0 d'un coup, puis copier l'intérieur
   du masque ligne par ligne (premier pixel, nombre).
2. Garder les contours calculés dans la mémoire restée libre.
3. **Séparer choisir et remplir** : pendant le tracé, réserver seulement la place et noter la
   demande dans une file ; la remplir plus tard. Le VDP1 ne lit ces caractères qu'à l'image
   suivante.
4. **Remplir à deux** : l'esclave prend la file par le début, le maître par la fin.
5. N'attendre le VDP1 que s'il peut encore lire l'emplacement repris (utilisé à l'image
   précédente), et seulement au moment de l'envoi en VRAM, pas pendant la préparation.
6. **Budget par image** : au-delà de N caractères neufs, prendre la version plus petite (4 fois
   moins de texels) pour une image ou deux. Choisir N par la mesure : trop bas, tout devient flou
   sans rien gagner.
7. Mettre à part les emplacements de l'image en cours : en réutiliser un affiche une texture fausse.
8. **Sprites compressés (RLE)** : mettre le caractère à 0 puis n'écrire que les texels visibles (un
   tiers d'une tuile 64x64). Version à demi-taille : la tirer directement de la suite RLE, sans
   décompresser la grande. Les mettre dans la même file que les textures. Part des sprites dans les
   pires images : 19 → 3,5 ms.
9. Places gardées pour les pics sans version plus petite : les libérer à mesure qu'elles servent,
   sinon elles comptent deux fois et les murs deviennent flous.
10. **La plus petite taille n'a pas de solution de repli.** Quand elle est pleine, il ne reste qu'à
    écraser un caractère de l'image en cours : un mur montre des morceaux de sol, même en vue fixe.
    Compter les places pour la pire vue (ici 297 caractères 16x16 demandés pour 240 places), et compter
    les écrasements forcés pendant les tests. Piste non validée : reprendre un caractère déjà prêt de la
    même texture.
11. **Un niveau de détail adaptatif cache les débordements** : il baisse la qualité quand le jeu est lent.
    Accélérer le jeu les fait donc réapparaître. Tester aussi le cache avec ce réglage forcé à 0.
12. **Changer l'ordre du travail déplace les attentes.** Passer les sprites avant les murs équilibre
    les deux SH-2, mais leurs tuiles 64x64 sont remplies plus tôt et attendent sans doute que le VDP1
    finisse l'image précédente (5 à 10 ms dans les scènes à explosions). Remesurer aussi les scènes
    chargées en sprites, pas seulement les salles vides.

## File de travail partagée par les deux SH-2, sans instruction atomique
- Une variable, un seul écrivain : `claim` (demande en cours) n'est écrit que par l'esclave,
  `limit` (fin de la file) que par le maître. Lire et écrire ces variables **sans cache**.
- Chacun **écrit sa variable avant de lire celle de l'autre**. Pour prendre la dernière demande `j`,
  le maître écrit `limit = j` puis lit `claim` ; si `claim >= j`, l'esclave l'a peut-être commencée :
  remettre `limit = j + 1` et la lui laisser.
- L'esclave n'avance `claim` qu'une fois la demande finie et son résultat annoncé.
- Un seul processeur lance les DMA : l'esclave prépare dans un anneau de tampons, le maître envoie.
- Écriture directe (*write-through*) : ce que l'un écrit est bien en mémoire, mais **l'autre garde
  ses anciennes lignes**. Purger le cache de l'esclave au début de chaque travail, ne jamais mettre
  dans une même ligne de 16 octets des données écrites par les deux, et lire sans cache ce qui
  change pendant le travail.
- Une boucle d'attente sans pause prend le bus à l'autre : y mettre une vingtaine de `nop`.
- Mémoire de travail en double (une par processeur), attente de l'autre toujours bornée.

## VDP1
- **Sens du tracé** : un sprite déformé est tracé en lignes, du bord A-D au bord B-C ; il y en a autant
  que la plus grande dimension de ces deux bords. Le VDP1 saute une ligne dont les deux bouts sont du
  même côté hors de la zone, parcourt pour rien les points qui **précèdent** l'entrée dans la zone, et
  s'arrête dès qu'il en **sort**. Mettre donc le bord le plus sorti en B-C : échanger A avec B, D avec C,
  les gourauds de même, et retourner le caractère (`CMDCTRL` bit 4). Même image, cellules de sol sous la
  caméra 3 à 8 fois moins chères, vues les plus lentes de 88 à 33 ms. (Arrêt en sortie de zone observé
  sous Mednafen ; gain non mesuré sur console.)
- **Surface vue par la tranche** (eau à la hauteur de l'œil) : un quadrilatère d'un pixel de haut mais
  large de 1500 points coûte autant qu'un grand : jusqu'à 27 ms pour une ligne. Ne pas l'envoyer.
- **Trouver le coupable** : chronométrer le tracé seul (le CPU attend la fin), copier la liste de
  commandes des vues lentes (Mednafen `-ss.cart extram4` : 4 Mo libres en 0x22400000, présents dans la
  sauvegarde d'état), puis estimer chaque commande en Python : lignes x points parcourus. Le modèle
  donne ~75 % du temps mesuré, ce qui suffit pour classer et pour simuler une correction avant de la coder.
- **Comparer l'image** : le tampon de tracé se lit en 0x25C80000 (1024 octets par ligne) une fois le
  tracé fini ; soustraire l'ancienne et la nouvelle image point par point.
- Le coût suit la surface dessinée, parties hors écran comprises : un polygone de sol sous la
  caméra, projeté sur 2800 x 512 pixels, a coûté 150 ms. Éloigner le plan proche des sols, borner
  les coordonnées, découper les sprites très agrandis.
- Regrouper les cellules de sol lointaines ; choisir leur taille d'après l'échelle de la texture.
- Mesurer le tracé seul en faisant attendre le CPU : en parallèle, les accès à la VRAM le ralentissent.
