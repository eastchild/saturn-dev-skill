# Méthode de portage d'un jeu vers la Saturn

1. **Inventorier** : formats de données, exécutable, musique (pistes CD-DA
   réutilisables telles quelles), sources disponibles (publications officielles, portages
   communautaires — vérifier leur licence avant de réutiliser du code).
2. **Extraire et décoder** les données d'origine depuis le support de l'utilisateur (scripts
   Python) ; vérifier par des rendus PNG / cartes vues de dessus.
3. **Convertir hors-ligne** vers des formats prêts à charger : structures binaires big-endian
   alignées comme en C sur SH-2 (int 4, short 2, pointeurs 4, structures alignées sur leur plus
   grand membre), palettes RGB555 (bit 15 = 1 pour opaque), sons PCM signés.
4. **Moteur** : réutiliser un moteur Saturn existant si possible (ex. SlaveDriver de Lobotomy,
   GPL v3, rendu à portails VDP1 + SH-2 esclave) en remplaçant le gameplay ; sinon partir de
   libyaul/Jo Engine.
5. **Virgule fixe 16.16** partout (pas de FPU) ; multiplication 32×32→64 (`dmuls.l`), division
   par l'unité matérielle ; tables de sinus/arctangente précalculées.
6. **Deux SH-2** : donner au second une tâche indépendante et volumineuse (transformation des
   sommets d'une moitié des secteurs, génération de listes de commandes, préparation des
   textures) ; synchroniser par FRT ; échanger les résultats en mémoire sans cache. Écrire une seule
   fois le code commun aux deux.
7. **Performances** : viser 30 images/s ; chronométrer par phase, en mouvement et dans toutes les
   salles ; limiter la surface dessinée par le VDP1 et les régénérations de caractères. Méthode et
   pièges dans `performance.md`.
8. **Fidélité** : avant de corriger un rendu ou un comportement, capturer l'original au même endroit
   et reprendre son calcul ; l'exécutable fait foi, le source publié peut différer. Appliquer les
   mouvements par ticks à la fréquence d'origine (50 Hz PAL), jamais par image.
9. **Tests** : sous émulateur à chaque étape, puis sur console (ODE SAROO : CUE/BIN multipiste).
    Balayer automatiquement tous les niveaux (mémoire libre, commandes perdues, caractères écrasés)
    avec un script qui échoue seul. Compiler les variantes de test dans un dossier à part.

## Publier le portage
- **Aucune donnée du jeu d'origine** dans le dépôt, captures d'écran de ses logos comprises : publier les
  outils de conversion, et demander à chacun sa propre copie du jeu.
- **Rien de Sega** : ni en-têtes, ni bibliothèques, ni `IP.BIN`. Les ignorer dans git et les recréer par un
  script (`scripts/fix_sgl_headers.py`).
- **La licence du moteur décide.** Avec un moteur GPL v3 (SlaveDriver), le portage entier passe sous GPL v3 :
  garder le copyright d'origine, dire que les fichiers ont été modifiés, et quand.
- **Jeu compilé** : la GPL demande que tout le programme soit sous une licence compatible, et les
  bibliothèques de Sega ne sont pas libres. Lier les deux pose problème : se renseigner avant de
  distribuer une image, ou remplacer ces bibliothèques (libyaul en fournit de libres).
- **Trier avant le premier commit.** Un fichier retiré plus tard reste dans l'historique. Le réécrire ne
  suffit pas sur GitHub, qui sert encore les anciens commits par leur numéro : réécrire, supprimer le
  dépôt, le recréer, puis vérifier avec une copie neuve. Les numéros de commits cités dans les notes
  changent.
- **Regarder ce que les commits montrent** : nom, adresse e-mail, chemins du PC.
- **Essayer la compilation depuis une copie neuve** du dépôt : c'est là qu'on voit les fichiers oubliés.
