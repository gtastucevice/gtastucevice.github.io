# AUDIT.md : suivi de l'audit du 14/12/2026

## NOTES POUR LA TÂCHE DU MATIN (à lire avant toute action D)
- Référence unique des chiffres = HUB_TOP dans build.py (pas de data/chiffres.json) : banque jusqu'à environ 205 000 $, Randy 30 000 à 35 000 $, bijouterie 9 000 à 25 000 $, Pay 'n' Spray environ 4 000 $, Moses un peu plus de 1 000 $. Tout autre chiffre ajouté va d'abord dans HUB_TOP, puis il est repris tel quel dans les textes.
- Polices : hébergées dans assets/fonts/ (fonts.css + woff2), FONTS de build.py pointe vers /assets/fonts/fonts.css. Ne jamais remettre de lien fonts.googleapis.com.
- HUBS de build.py a un champ « sujet » (titres de sections) ; les pages sujets affichent déjà « Mis à jour le » et dateModified.
- Indexation (18/12) : l'accueil n'affiche plus que « Où » + un lien vers la fiche complète de chaque secret ; le texte complet (comment faire, capture, source) n'est que sur gta-6-easter-eggs.html, et tous les liens #egg- des articles, de la carte et de la recherche pointent vers cette page. Ne pas remettre le texte complet sur l'accueil (Google ignorait la page easter eggs, contenue à 90 % dans l'accueil).
- Revenus (23/12, autre compte) : guide-taille-gta-6-stockage-ps5-xbox = page d'achat (stockage), champ aff « tech » voulu et conforme à D3. Ne pas le retirer ; mettre à jour la taille des patchs dedans si une actu de mise à jour la donne.
- Ne pas défaire : « À lire aussi » par sujets communs, liens réseaux en pied de page et en fin d'article, accueil dédoublonné, styles ajoutés à la fin de assets/base.css.
- L'autre compte Claude peut aussi modifier le dépôt (hors 8h15-8h50 et 18h15-18h50) : toujours git pull --rebase avant de commencer et avant de pousser, et relire ce fichier.

## État des actions D (tâche du matin)
- D1 faite le 15/12 : accueil « testés ou sourcés », badge « Testé en jeu » (champ teste) ou « Compilé depuis les sources » sur chaque guide, bouton accueil « Guides testés en jeu ».
- D2 faite le 16/12 : accueil dédoublonné (bandeau = copie aria-hidden seulement pour l'animation), compteurs du tracker vérifiés (site.js + script accueil mettent à jour 0/31 au clic), statuts harmonisés (« Confirmé par une source » + « Pas encore refait par nous », plus de contradiction).
- D3 faite le 17/12 : encart affilié limité aux articles dont l’achat est le sujet (stockage/console, édition, cadeaux) ; plus d’encart par défaut dans les guides ; lien Amazon du poster retiré du hub carte.
- D4 faite le 18/12 : HUB_TOP = référence ; grep des montants (banque, bijouterie, Randy, supérette, Pay 'n' Spray) sur les 108 articles, plus aucune incohérence (les 200 000 $ de Gamewave sont cités comme chiffre de cette source).
- D5 faite le 18/12 : JSON-LD Article + BreadcrumbList déjà présents, FAQPage ajouté (54 articles avec section « Questions fréquentes », JSON validé), « Mis à jour le » affiché sur tous les articles (date de publication si pas de champ updated). Reste côté VideoObject : avec D12.
- D6 faite le 19/12 : traceur Metricool vérifié dans sa documentation (aucun cookie, rien stocké sur l'appareil, IP non conservée), mention ajoutée dans les mentions légales avec la source, pas de bandeau nécessaire. Historique : POLICES FAITES le 14/12 (autre compte). Mentions légales faites le 15/12 (autre compte) : directeur de la publication, responsable, base légale, durées, droits RGPD et CNIL, GoatCounter sans cookie. Reste seulement : vérifier si le traceur Metricool dépose des cookies (sinon bandeau de consentement ou retrait du traceur). Reste : mentions légales (directeur de la publication Roméo Clément, hébergeur, données collectées, base légale, durées, droits RGPD et CNIL, cookies GoatCounter/Metricool). Roméo a validé ces points le 14/12.
- D7 (hub argent) : D7 faite le 20/12 (réponse directe en tête, sommaire sur les hubs à tableau, captures de Roméo valeur de revente 5 700 $ et Pay n' Spray, formule « sans glitch » retirée, date du jour).
- D8 (hub carte) : D8 faite le 15/12 (tableau des 6 régions, captures de Roméo, date). D9 à D11 (hubs police, débuter, triche) : À FAIRE, avec un tableau HUB_TOP sur le modèle de la page argent.
- D12 faite le 23/12 : mécanisme en place (videos.json -> build.py : vignette lazy, lecteur youtube-nocookie au clic, VideoObject dans le JSON-LD). 47 vidéos reliées à leur guide (4 ajoutées le 23/12 : CLEAVES, crash/livraison, police 9 astuces, rumeurs maison/poissons). Refaire le lundi : Metricool blogId 8209053, connecteur « videos published in range » (YTVP01/04/17). Les Shorts des 21 et 22/12 n'apparaissaient pas encore dans Metricool : à ajouter s'ils manquent. Prochaine action du matin : D13.
- D13 faite le 24/12 : seuls 2 secrets n'avaient pas de lieu. Coil Raiden : aucun lieu dans Dexerto/Gadget Review/PowerPyx, passé en « Rumeur » (comportement des voitures Coil décrit par Gadget Review, sans confirmation Rockstar). Vice City Horn : lieu précisé (article sur le téléphone de Jason, spots à la télé, selon DotEsports), reste « Rumeur », source remplacée. Les autres rumeurs (maison-belville, bateau-michael, monument-manifest-canyon) ont un lieu et restent étiquetées. B2, A3, B3, B4 constatées déjà faites (pages refaites entre le 09/12 et le 13/12). C vol de voiture faite le 25/12 (captures d'inspection et de repérage du 13/12, teste 2026-12-13). Prochaine action du matin : C « guide-gagner-argent-rapidement-gta-6 » puis la suite de la liste C.


Ce fichier n'existait pas encore sur main le 14/12 au soir. L'autre compte Claude (fils du projet) y note ce qu'il a déjà fait, pour que ce ne soit pas refait.
S'il faut numéroter les points D1 à D13, ajoute les numéros en face des lignes ci-dessous.

## Fait le 14/12 (autre compte)
- Chiffres incohérents de la page argent : guide « gagner de l'argent » aligné sur les guides détaillés (banque jusqu'à environ 205 000 $, Randy 30 000 à 35 000 $, bijouterie 9 000 à 25 000 $). Chiffres de référence dans HUB_TOP (build.py).
- Pages sujets : date « Mis à jour le », dateModified dans les données structurées, H2 descriptifs (plus de « L'essentiel » / « Ça en parle aussi »), « Les autres dossiers GTA 6 ».
- Page argent : tableau « Les meilleures méthodes » en tête (méthode, gain, déblocage, lien vers le guide). Les autres pages sujets peuvent recevoir le même tableau via HUB_TOP.
- Accueil : la section « Les guides » n'affiche plus les cartes déjà visibles dans « À la une » et « Le fil ».
- Polices hébergées sur le site (assets/fonts/), plus d'appel à Google Fonts ; mentions légales mises à jour sur ce point.
- Maillage interne : « À lire aussi » choisi par sujets communs + lien vers les dossiers ; liens YouTube/TikTok/Instagram en pied de page et en fin d'article.
- Interface des articles : titre en minuscules, sommaire en bloc, « À retenir » empilé sur mobile.

## Pas encore fait (validé par Roméo le 14/12, voir l'état des actions D ci-dessus)
- Mentions légales : directeur de la publication, durées de conservation, base légale, droits RGPD et CNIL, cookies GoatCounter/Metricool.
- Tableaux « en un coup d'œil » pour les autres pages sujets (police, carte, débuter).
- D9 (hub police) : D9 faite le 16/12 (tableau HUB_TOP par situation, captures de Roméo, date). D10 (débuter) faite le 21/12 (tableau HUB_TOP 6 réflexes, réponse directe, captures, date). D11 (codes) faite le 22/12 (réponse directe en tableau, sommaire, « Mis à jour le », capture du téléphone de Roméo, sources PC Gamer et TweakTown liées dans le texte, liens vers argent, coffres, trophées).

## 26/12 (tâche du matin)
- C « guide-gagner-argent-rapidement-gta-6 » faite le 26/12 : titre sans « sans glitch », banque tranchée (PowerPyx retenu car détaillé), Pay 'n' Spray 6 950 $ (Dominator, capture de Roméo) vs 4 000 $ des guides, Moses refuse (capture), section « Combien vaut vraiment une voiture volée ? » avec le menu d'inspection (5 700 $ / 29 450 $). Prochaine action du matin : C « guide-entrainer-force-cardio-concentration-gta-6 ».

## 27/12 (tâche du matin)
- C « guide-entrainer-force-cardio-concentration-gta-6 » faite le 27/12 : intro sans formule répétée, désaccord sur les séries ratées tranché (MetaForge vs NoobFeed), régime tranché, semaine type, texte alternatif descriptif, mention claire « compilé, pas encore testé » (aucune capture de Roméo sur le sujet). Prochaine action du matin : C « guide-voitures-plus-rapides-gta-6 ».

## 27/12 (tâche du soir)
- Aucune actu forte dans les dernières 24 h (patch du 8/12 et ventes déjà couverts) : consolidation à la place. C « guide-voitures-plus-rapides-gta-6 » faite le 27/12 : classement WAiNK recoupé (Dexerto 15/12, GameLeap 4/12, Beebom 21/11), divergence Thrax 9,2 vs 8,7 tranchée, aucun km/h mesuré (dit clairement), tableau top 10, captures de Roméo sans prétendre mesurer. Prochaine action du matin : C « guide-avion-helicoptere-gta-6 ».

## 28/12 (tâche du matin)
- C « guide-avion-helicoptere-gta-6 » NON faite : la lecture de PC Gamer et de Metaforge a été refusée (PROVENANCE_REQUIRED, permission sans réponse) et la recherche web ne renvoie que des titres. Rien n'a été réécrit pour ne pas inventer de faits. Prochaine action du matin : retenter cette page (lire PC Gamer, Metaforge, PowerPyx, DotEsports) ; si la lecture est encore refusée, passer à « guide-100-pourcent-gta-6 ».

## 28/12 (nouvel article, 11h07)
- Nouvelle page guide-operations-illegales-gangs-gta-6 (39 repaires, 16 codes). Les codes sont FIXES dans les repaires de gangs, aléatoires dans les magasins et banques (KeenGamer, AllThings.How) : guide-coffres-codes-braquage-gta-6 corrigé en ce sens, ne pas remettre « tous les codes sont aléatoires ». Ligne ajoutée à HUB_TOP argent.

## 28/12 (tâche du soir)
- Aucune actu forte et vérifiable dans les dernières 24 h : consolidation. C « guide-100-pourcent-gta-6 » faite le 28/12 : 35 objectifs recoupés (GTABase, GTABoss, Xboxygen du 14/12, KeenGamer), désaccords tranchés (stick-ups 50 sur 91, billets marqués 250 000 $), durée 100–120 h (100 %) vs ~200 h (platine). build.py accepte maintenant les liens [texte](https://…) dans les paragraphes et les étapes. Aucune capture de Roméo sur ce menu. Prochaine action du matin : retenter « guide-avion-helicoptere-gta-6 », sinon « guide-lieux-evenements-caches-gta-6 ».

## 29/12 (tâche du matin)
- C « guide-avion-helicoptere-gta-6 » faite le 29/12 : lecture de PC Gamer (18/11), DotEsports (1/12), KeenGamer (23/11) et Beebom (19/11) réussie cette fois. Southwind (Dodo + Maverick) en premier choix, biplan Duster de Boundary Road retenu (Beebom + DotEsports) contre la piste « Key Lento » de Metaforge, base Mile Zero déconseillée (5-6 étoiles), Mallard seul avion gardé. Tableau de choix, aucune capture de Roméo (dit clairement). Prochaine action du matin : C « guide-lieux-evenements-caches-gta-6 ».
