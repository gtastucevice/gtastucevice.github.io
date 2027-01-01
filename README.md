# GTASTUCE VICE

Site d'astuces, tutos, secrets et actus GTA 6 en français. Site de fans non officiel, non affilié à Rockstar Games ni à Take-Two Interactive.

- `index.html` : accueil
- `actus.html` : rubrique Actus (lit `articles.json`)
- `assets/` : images (crédit Rockstar Games) et vidéo

## Publier un article
1. Ajouter l'article en tête de `articles.json` (et son image dans `assets/`).
2. Lancer `python3 build.py` : génère `actus/<slug>.html`, `sitemap.xml` et `robots.txt`.
3. Commit + push sur `main`.

## Carte des secrets
Chaque secret de `secrets.json` peut avoir un champ `zone` pour apparaître sur la carte :
`vice-city`, `grassrivers`, `keys`, `mer`, `kalaga`, `ambrosia`, `gellhorn`.
Laisser `zone` vide si le secret est « partout » ou si le lieu est inconnu : il est alors listé sous la carte.
`build.py` dessine la carte (accueil + page easter eggs), rien d'autre à faire.

## Carte interactive (page gta-6-carte.html, onglet « Carte »)
`lieux.json` liste les lieux utiles hors secrets : {id, cat (arme|plongee|peche|activite), title, where, zone, x, y (repère 400x500 de la carte), link}. Les secrets de `secrets.json` avec une zone y sont ajoutés automatiquement. Fond de carte schématique dessiné dans build.py (land_svg) : à remplacer par une capture en jeu de la carte quand on l'aura.

## Garages de modification et blocs d'article
Les 14 garages sont dans `lieux.json` (cat `garage` : n, ou, spec, pour, et rx/ry = position sur la carte officielle 1354x1891). Ils alimentent la carte interactive et le guide `guide-meilleures-modifs-voitures-gta-6`.
Blocs utilisables dans `body` : `{"table": {"cols": [...], "rows": [[...]], "note": "..."}}`, `{"liens": [["Texte", "page.html"]]}` (liens internes, relatifs à `actus/`), `{"garages": true}` (carte + tableau des garages), `{"points": [{n, nom, ou, x, y, c}], "cadre": [x, y, l, h], "fond": "assets/….webp", "titre": "…", "legende": "…"}` (carte zoomable d'un quartier avec points numérotés, repère 1354x1891 ; fond découpé par `outils/fond_quartier.py`, toujours aux couleurs d'origine). `"illus": false` sur un article coupe les images d'illustration automatiques.

## Carte des voitures de Randy (actus/guide-liste-de-randy-voitures-gta-6.html)
`voitures-randy.json` : les 22 voitures {n, nom, court (nom sur la vignette), x, y (repère 1354x1891 de la carte officielle), exact (false = à quelques rues près, point en pointillés), dx, dy (centre de la vignette par rapport au point), forme (silhouette : super, coupe, suv), photo, quartier, ou, alt (lieu de secours), paie, fixe, note}. Un repère n'est placé que si au moins 2 guides donnent le même lieu. Le bloc `{"carte": "randy"}` dans `body` affiche la carte et la liste.
**Ajouter la photo d'une voiture** : capture de Roméo où le jeu affiche le nom du modèle, recadrée en 480x320 dans `assets/voitures/randy-<nom>.jpg`, puis `"photo": "<nom>"` dans le JSON et `python3 build.py`. Sans photo, une silhouette s'affiche. Jamais de photo prise sur un autre site.
Fond : `assets/carte-leonida-est-hd.webp` (affiché d'abord) et `assets/carte-leonida-est-zoom.webp` (2223x4484, chargé au premier zoom ou en plein écran via `data-hd`). Les deux viennent de la carte à imprimer de Rockstar (5775x7900), zone x 690 à 1250, y 290 à 1420 du repère 1354x1891.

## Tous les codes (gta-6-codes-coffres.html)
`codes-lieux.json` est la seule liste des codes à taper en jeu : {id, cat (gang|garage|coffre|porte|mission|change), nom, zone, codes [["Coffre","0300"], …], ou, indice, gain, note, lien, x, y (repère 1354x1891), exact (false = position approximative), acces [étapes courtes : entrée, étage, pièce], repere {nom, x, y : commerce voisin affiché au zoom}, vu (seulement si c'est visible dans une partie de Roméo), captures [[fichier 1240x930, légende], …], video (id d'un Short de `videos.json` : lien « La vidéo » dans la fiche)}. Ajouter ou corriger un code ICI, puis `python3 build.py` : la page, la carte et le tableau de l'article des opérations illégales (bloc `{"codes": "gangs"}`) se mettent à jour. Un code n'entre dans la liste qu'avec 2 sources. `change` = code aléatoire : pas de numéro, seulement où le lire. Sans x/y, le lieu est listé mais pas placé.
Fond détaillé : `assets/carte-leonida-hd.webp` (4062x5673) au premier zoom, puis `assets/carte-tuiles/<colonne>-<ligne>.webp` (tuiles de 512 px = 64 unités, 22 x 30), chargées seulement là où on regarde. Fabrication : `outils/carte_tuiles.py` (carte à imprimer de Rockstar, profil CMYK converti, agrandie 2x). Côté page : `<figure data-map data-deep="/assets/carte-tuiles/">` dans `assets/site.js`.

## FAQ (gta-6-faq.html)
`faq.json` : [{g (groupe), q, a (réponse courte sourcée), l (lien vers le guide)}]. build.py génère la page avec le schema FAQPage.

## Vidéos gameplay (outils/video_top.py, "clip")
Depuis le 23/11, les extraits de gameplay sont en plein écran vertical par défaut (plus immersif que la bande 16:9 au centre). "fx" (0 à 1) déplace le cadrage ; "band": true remet l'ancien format.

## Vidéos YouTube dans les articles (videos.json)
`videos.json` relie chaque Short YouTube à une page du site : {id, date, title, page, embed (facultatif), publie (facultatif)}.
- `publie` : date et heure ISO d'une vidéo programmée (`2027-01-05T18:00:00+01:00`). Avant cette heure la vidéo n'apparaît nulle part ; après, il faut relancer `python3 build.py` et pousser pour que les liens s'affichent.
- Les pages sujets (`gta-6-argent.html`…) affichent aussi les tutos de leurs articles, 6 au plus.
- `page` : la page vers laquelle renvoie la description YouTube (« 👉 Tout le détail : https://gtastucevice.fr/<page> »).
- La vidéo est intégrée en haut de cet article (bloc « En vidéo », 3 max, la plus récente d'abord) avec le schéma VideoObject. `embed` : liste de slugs pour l'intégrer ailleurs (ex. quand `page` est un dossier).
- Le lecteur YouTube (youtube-nocookie) ne se charge qu'au clic : la page reste légère.
**À chaque nouveau Short** : ajouter sa ligne en tête de `videos.json`, `python3 build.py`, et mettre le lien direct de l'article dans la description YouTube.

## Vidéo du jour (outils/video_site.py)
`python3 outils/video_site.py spec.json` fabrique une vidéo verticale (accroche sur une image Rockstar, pages du site filmées dans un téléphone, fin « gtastucevice.fr / lien en bio ») avec une musique synthwave générée (libre de droits). Le format du spec est décrit en tête du script. Sortie : `assets/videos/<slug>.mp4` et `.jpg`, à pousser pour que Metricool puisse la récupérer. Historique des sujets : `assets/videos/historique.json`.
Effets sonores (fournis par Roméo, licence Pixabay : jamais dans ce dépôt public) : dossier Drive « GTASTUCE VICE / Musiques / Effets », à télécharger dans /tmp/gtv_sfx (ou $GTV_SFX) : riser.wav (montée sur la fin de l'accroche), swoosh1.wav (chaque changement de plan), swoosh2.wav (avant la fin), typewriter.wav (pendant un plan « search »). L'outil les mixe automatiquement.

## Règle des vidéos (demande de Roméo, 24/12/2026)
1. **« À tester » en dernier recours.** Le statut du site date parfois de novembre : avant de l'écrire dans une vidéo, chercher au moins 2 sources récentes. Confirmé : l'affirmer, et passer le secret en `confirme` avec sa source. Introuvable ou contredit : choisir un autre sujet. Ne jamais dire « testé en jeu » sans capture de Roméo.
2. **L'image montre ce qui est dit.** Pour chaque phrase (voix ou texte), le plan montre le lieu, l'objet, le menu ou le prix cité, avec le même chiffre à l'écran. Sans rush qui le montre : retirer la phrase ou changer de sujet, pas d'image de remplissage.
3. **Relire la vidéo finie avant de la publier** : extraire une image par phrase et la comparer au texte.
4. **Un vrai conseil, dit tout de suite** (27/12, après un commentaire « Du coup c'était quoi le conseil ? »). Avant de monter, écrire le conseil en une phrase : « Fais X, parce que Y ». Il passe seulement si :
   - il est **précis** : un nom, un lieu, un prix ou un bouton, pas « fouille partout » ou « fais attention » ;
   - il n'est **pas évident** : un joueur qui a 10 h de jeu ne le devinerait pas seul, et le jeu ne le dit pas déjà en gros ;
   - il **rapporte quelque chose** : argent, temps ou erreur évitée ;
   - il est **dit en entier dans les 3 premières secondes** (texte et voix), et la fin le répète ou le complète.
   Un prix seul ou une description (« repeindre coûte 100 $ ») n'est pas un conseil. S'il manque un point : changer d'angle ou de sujet.

## Captures en jeu (outils/captures.py)
Depuis la sortie du jeu, on illustre les astuces avec nos propres captures PS5 (crédit « Capture en jeu : GTASTUCE VICE »).
1. Roméo dépose ses captures PS5 ou les vidéos brutes de gameplay dans le dossier Drive « GTASTUCE VICE / Captures PS5 ».
2. `python3 outils/captures.py trier <dossier>` : extrait les meilleures images des vidéos (nettes, sans doublon) et fait des planches numérotées dans /tmp/gtv_captures.
3. `python3 outils/captures.py publier <numéro ou fichier> <nom-slug> [--recadrer x,y,l,h]` : écrit `assets/captures/<nom-slug>.jpg` (1280 px).
4. Article : bloc `{"capture": "assets/captures/x.jpg", "legende": "..."}` dans `body`. Secret : champ `"capture"` dans `secrets.json` (s'affiche dans « Où et comment »). Puis `python3 build.py`.
Jamais de cinématique d'histoire (spoilers) ni de capture d'un autre créateur.

## Vico, la mascotte (assets/vico/)
- `tete.svg` : en-tête de toutes les pages ; `guide.svg`, `icone.svg`, `logo.svg` : fichiers vectoriels sources.
- Dans la barre du haut de chaque page et sur l'icône « Accueil » du menu du bas.
- Article : champ `"vico": {"type": "secret|astuce|verifier", "text": "..."}` -> encadré animé au défilement.
- Animations dans motion.css / motion.js, seulement si le mouvement est autorisé (prefers-reduced-motion et bouton du site respectés).

## Google Search Console
Propriété https://gtastucevice.fr/ validée le 24/11/2026 (compte de Roméo) par le fichier `googlebecf404aa2a62f31.html` à la racine : NE JAMAIS LE SUPPRIMER. Sitemap soumis : sitemap.xml.

## Accueil « téléphone » (depuis le 31/12/2026)
Demande de Roméo : « organise-le plutôt comme le téléphone, ça parle à tout le monde », et « simple pour l'humain ».
- `accueil_tel.py` fabrique les 12 applis et leurs écrans (appelé par build.py, marqueurs `S:apps`, `S:dock`, `S:ecrans`, `S:pins` de index.html). Pour ajouter un guide dans une appli : une ligne dans `RUBRIQUES`.
- Actus et Vidéos se remplissent seules (6 plus récentes). `ACTUS` et `VIDEOS` donnent une meilleure image ou un titre plus court.
- Images : `assets/accueil/tel/*.webp` (720 x 450), vraies captures ou images Rockstar seulement, claires, sans affichage du jeu au bord. Pas d'image juste : une ligne sans image. Jamais d'objet 3D ni d'icône à la place.
- Triche : `TRICHE_IMG` relie un code à sa vraie image. Les `f-*.webp` sont des aperçus de filtres fabriqués par nous, c'est écrit sur la page : les remplacer par les captures de la vidéo de Roméo.
- `assets/accueil/app.js` ouvre les applis (adresses #codes, #carte… et bouton retour), `style.css` le style, `data.js` est fabriqué par build.py.
- Tous les articles restent liés depuis l'accueil (écran de recherche) : ne pas retirer `S:tout`.
- Les anciennes adresses (#guides, #chasse, #egg-…) sont redirigées dans app.js.
- Icônes : Phosphor (licence MIT, dans `assets/accueil/tel/ic/`).

## Style « téléphone » de toutes les pages (depuis le 01/01/2027)
Validé par Roméo : « Oui, tout le site ».
- `habillage.py` : barre du haut (icône et nom de l'appli), grande photo en biais (`affiche`), menu du bas (`dock`), pied de page. `PAGES`, `SLUGS`, `SUJETS` disent quelle appli et quelle photo va avec quelle page ou quel article.
- `assets/tel.css` : tout le style des pages sauf l'accueil, chargé en dernier par build.py. C'est le seul fichier à modifier pour changer l'apparence. `base.css` et les styles anciens restent dessous.
- `outils/scenes.py` : recadre les images 4K officielles vers `assets/scenes/` (grandes photos) et `assets/regions/` (carte). Ne jamais agrandir une petite image.
- Guide d'un seul code : la bande jaune avec le code en grand vient de `codes-lieux.json` (`bande_code`).
- Codes : tuiles avec photo ou petit bout de carte, jaune = code tapé en jeu par Roméo. Triche : bouton « Suivre en grand », une flèche à la fois.
- Dessins du matos (`assets/matos_*.svg`) : fond crème uni, pas de coucher de soleil néon.
