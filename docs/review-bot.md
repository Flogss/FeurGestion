# Review complète de FeurBot (décembre 2026)

Relecture de tout le code, mesures sur la vraie base (lecture seule, 7 et 30 derniers jours), puis refonte.
Chaque constat « corrigé » a son test dans `tests/smoke.py`.

## Ce que disent les chiffres

| Mesure | Valeur | Ce qu'on en tire |
|---|---|---|
| Membres connus | 417, dont 213 n'ont jamais écrit | la moitié du groupe est spectatrice |
| Actifs sur 7 jours | 31, pour ~60 messages par jour | un petit groupe : chaque message du bot se voit |
| Arrivées sur 30 jours | 237, dont 149 n'ont jamais parlé | l'accueil public ne sert presque à personne |
| Sanctions sur 30 jours | 43, dont 19 sur des arrivés de moins de 24 h | le vrai travail, c'est le tri à l'entrée |
| Mutes | 102, dont 92 définitifs | la durée était trop pénible à taper : elle est devenue un bouton |
| Flocko | 29 joueurs, 86 tirages | le jeu qui marche |
| Commandes | 70 recensées, 66 au menu | personne ne lit une liste de 66 commandes |
| Erreurs du code sur 7 jours | 0 | le bot était solide, mais bavard et dispersé |

## Défauts trouvés

### Sécurité et modération

| N° | Défaut | Correction |
|---|---|---|
| 1 | Après un mute annulé, les messages de la personne étaient encore effacés quelques secondes | La liste des muets est vidée dès l'annulation |
| 2 | Deux clics rapides sur « J'accepte » lançaient deux duels, et deux « Annuler » comptaient deux démutes | Un seul gagnant par bouton |
| 3 | Un nouveau pouvait publier une pub, un transfert ou un contact dès l'arrivée | Le videur vérifie ses 5 premiers messages |
| 4 | La pub ajoutée en **modifiant** un message passait partout | Les modifications passent les mêmes contrôles |
| 5 | Un membre pouvait ajouter un bot de pub au groupe | Le bot intrus est banni, et l'équipe prévenue |
| 6 | Un canal qui parle à la place d'une personne échappait aux règles | Il est contrôlé, sauf le canal lié au groupe |
| 7 | Le jeu du mot interdit pouvait rendre muet un modo | Jeu supprimé |
| 8 | En privé, n'importe quel inconnu lisait les notes et les classements | Réservé aux membres du groupe |
| 9 | Une purge ne laissait aucune trace | Journalisée |
| 10 | Un admin tout juste nommé était traité comme un membre pendant 10 minutes | La liste est relue dès qu'un admin change |

### IA

| N° | Défaut | Correction |
|---|---|---|
| 11 | Un membre pouvait faire publier un lien ou une mention par l'IA | Liens et `@` neutralisés dans chaque réponse |
| 12 | Aucun budget : une seule personne pouvait vider le quota gratuit du jour | 15 demandes par personne, plafond par jour, réserve pour le videur |
| 13 | Les conversations étaient gardées sans limite claire | Effacées au bout de 48 h |

### Fiabilité

| N° | Défaut | Correction |
|---|---|---|
| 14 | Quand Telegram demandait d'attendre, la sanction était perdue | Un nouvel essai, jamais pour un message (risque de doublon) |
| 15 | Au changement d'heure, une tâche quotidienne pouvait partir deux fois | Calcul en secondes réelles |
| 16 | La mémoire des délais grossissait sans limite | Plafonnée |
| 17 | Un message identique refusé par Telegram était renvoyé sans les emojis de la marque | On ne renvoie plus rien |
| 18 | Les commandes et les messages retirés comptaient comme des messages | Ils ne comptent plus : cinq pubs ne font pas un habitué |

### Expérience

| N° | Défaut | Correction |
|---|---|---|
| 19 | Aide, erreurs et modes d'emploi publiés devant tout le monde | Messages éphémères : seule la personne les voit |
| 20 | Les accueils s'empilaient dans le chat | Un seul à la fois |
| 21 | Réglages éparpillés dans une dizaine de commandes | Un seul panneau, `/reglages` |
| 22 | Titres « feur » inatteignables (le record du groupe est 7) | Paliers à 3, 7, 15, 30 et 60 |

### Seconde relecture, une fois la refonte terminée

Tout le code relu une deuxième fois, en cherchant comment tricher ou tomber au mauvais moment. Chaque défaut a été remis exprès
pour vérifier que son test l'attrape.

| N° | Défaut | Correction |
|---|---|---|
| 23 | Un Telegram bricolé peut « appuyer » sur un bouton qui n'existe pas : accepter un duel jamais proposé, par exemple | Seuls les boutons affichés sous le message sont acceptés |
| 24 | Un modo parti ou banni gardait ses pouvoirs, en privé avec le bot | Il les perd en sortant (vérifié aussi à chaque démarrage), et l'admin est prévenu |
| 25 | Un modo pouvait lever sa propre sanction | « Demande à un admin » |
| 26 | Perdre un duel remplaçait un mute de 24 h par une minute | La vraie sanction reste |
| 27 | Deux clics rapides sur « Warn » donnaient deux warns | Un seul compte |
| 28 | Après un `/mute`, les messages déjà en route restaient affichés | Effacés pendant 10 s |
| 29 | Redemander quatre fois une commande passait pour du copier-coller : mute | Les commandes ont leur propre délai |
| 30 | Un bot ajouté par un admin **anonyme** était banni | Accepté |
| 31 | Deux `/flocko` au même instant donnaient deux tirages | Un seul, garanti par la base |
| 32 | La sauvegarde échouait si un message s'enregistrait au même instant | Elle a sa propre connexion |
| 33 | Un réveil en avance d'une seconde publiait deux fois le sondage ou le résumé | Le rendez-vous suivant part de l'heure prévue |
| 34 | Gras et italique mal croisés par l'IA : Telegram refusait la réponse | L'italique ne traverse plus une balise |
| 35 | Un ID écrit en chiffres exotiques (`⁵⁵⁵`) faisait planter la commande | Ignoré |
| 36 | Trop vite : le bot se taisait sans explication | « ⏳ Doucement », pour la personne seule |
| 37 | Deux messages collés annonçaient deux fois le même titre | Une seule annonce |
| 38 | Pseudos barrés, accents séparés et noms arabes mal dessinés sur les images | Ratures retirées, accents recollés, sens d'écriture respecté |
| 39 | Jeton ou base illisible au démarrage : le bot plantait mais le programme restait ouvert, donc jamais relancé | Il s'arrête avec une erreur |

Une relecture indépendante par un autre modèle (Codex) a été lancée le 23 décembre 2026 : son quota s'est épuisé avant le rapport.
Elle reste à refaire.

## Ce qui a été coupé

Tout reste récupérable dans git, et les données restent en base.

- **Peu ou pas utilisés** : `/afk`, `/citer`, `/anniv`, `/hack`, `/love`, `/qi`, `/couple`, `/elu`, `/blague`, `/pileouface`, `/de`,
  `/dard`, `/slot`, `/foot`, `/basket`, `/bowling`, `/boule`, `/moqueur`, `/motinterdit`, `/mods`, `/id`, `/ping`.
- **Remplacés** : les verrous (`/lock`) par le videur ; les filtres (`/filter`) par les notes ; `/unwarn` et `/resetwarns` par le bouton
  « Retirer » ; `/antiflood`, `/warnlimit`, `/warnaction`, `/feur on`, `/jeux on`, `/sangmata on` par `/reglages` ; `/feurboard` et
  `/topflocko` par `/top` (les anciens noms marchent encore).

## Ce qui a été ajouté

`/emojis` et `/mega` (l'univers FEUR), le videur, `/profil` et les titres à côté du nom, `/quoi` (ce que tu as raté),
le duel au réflexe, le sondage de 18 h, les boutons de durée sous un mute, la fiche `/info` avec ses boutons,
et les alertes envoyées en privé à toute l'équipe.

## Risques acceptés

- `/restore` pendant que le bot tourne : une copie de l'état précédent est gardée à côté de la base.
- Après une coupure, Telegram renvoie les messages en attente : le bot peut répondre avec retard.
- Une alerte traitée par un modo reste affichée chez les autres (le bouton dit alors ce qui a été fait).
- Les compteurs d'IA repartent à zéro au redémarrage.
- Une image de pub sans texte passe le videur : l'IA ne lit que le texte.
- Un modo qui n'a jamais ouvert le bot en privé ne reçoit pas les alertes : Telegram l'interdit.

## Vérification

`tests/smoke.py` fait parler de faux membres au vrai bot, face à un faux Telegram qui refuse le HTML mal formé et les appels
imprévus. Ce que ces tests ne couvrent pas : l'affichage réel dans l'application, la qualité des réponses de l'IA et le dessin des
noms arabes (la construction de l'image Docker échoue si la bibliothèque manque, mais le résultat n'a pas été regardé).
