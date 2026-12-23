# Prompt : review complète et refonte de FeurBot (@feurzizibot)

> À donner tel quel à l'agent qui fera la review puis la refonte.
> Code : `feurbot/`. Tests : `tests/smoke.py`. Mise en ligne : Railway, service `FeurGestion`.

## 1. Contexte

FeurBot gère **FeurChat**, un groupe Telegram francophone de 147 personnes : discussion libre, humour « quoi ? feur ».
Il est tenu par un admin et deux modos. Le groupe a déjà dû déménager une fois : garder le chat propre est vital.

Trois rôles, et rien d'autre :
1. **le videur** : il arrête la pub et les arnaques sans que l'équipe ait à être là ;
2. **l'animateur** : il donne envie d'écrire à ceux qui ne disent rien ;
3. **l'invisible** : il ne prend la parole en public que si ça intéresse tout le monde.

Technique : Python 3.13, aiogram 3.31 (Bot API 10.3), SQLite sur un volume, long polling, une seule instance.
Le bot est admin avec tous les droits et son propriétaire est Premium : emojis personnalisés, étiquettes de membres
et messages éphémères sont disponibles (vérifié sur le vrai groupe).

## 2. État actuel (mesuré en base le 23/12/2026)

| Mesure | Valeur | Ce que ça veut dire |
|---|---|---|
| Commandes | 70, dont 66 au menu « / » | Pour 30 personnes actives par semaine : personne ne s'y retrouve. |
| Arrivées sur 30 jours | 237 | 149 (63 %) n'ont **jamais écrit un mot**. |
| Bans et mutes sur 30 jours | 43 | 19 (44 %) visent des gens arrivés depuis **moins de 24 h**. |
| Mutes | 102 | 92 sont définitifs, 67 sans raison : l'équipe veut un geste, pas un formulaire. |
| Messages par jour | 2 à 172, environ 60 | 5 personnes écrivent 62 % des messages. |
| Groq | 100 requêtes par jour et par modèle | Une seule personne peut vider le quota avec `/ia`, et le résumé du soir saute. |
| Erreurs de code sur 7 jours | 0 | Le bot est stable. Le problème, c'est le produit. |

Usage réel par fonction, depuis leur mise en ligne :

| Fonction | Usage | Verdict |
|---|---|---|
| `/flocko` | 29 joueurs, 86 tirages | Le vrai succès. On garde, on met en avant. |
| Réponses « quoi → feur » | 22 personnes, 48 « quoi », record à 7 | On garde. Les titres commencent à 10 : **personne n'en a jamais eu**. |
| Musique inline | 13 morceaux envoyés | On garde. |
| Roulette, duel | 3 et 7 perdants, plus rien depuis le 8/12 | On garde, en mieux. |
| Mot interdit | 2 fois, dont un modo muté pour avoir dit « jamais » | On coupe : il punit les rares qui parlent. |
| `/couple`, `/elu` | Dernière fois les 8/12 et 28/11 | On coupe. |
| Citations, anniversaires, filtres, verrous, règles | **0** | On coupe. |
| Warns, `/kick` | 3 et 1 | On garde l'essentiel, sans réglages. |

## 3. La review (avant de toucher au code)

Lis **tout** `feurbot/` et `tests/smoke.py`. Pour chaque point, cherche un scénario concret qui casse, pas une opinion.

1. **Permissions** : qui peut déclencher quoi, en groupe, en privé, par un bouton ? Un membre peut-il agir comme un modo ? Un modo contre un admin ou un autre modo ?
2. **Contenu piégé** : HTML dans un pseudo, une note, une raison. Et l'IA : un membre peut-il lui faire publier un lien d'arnaque dans le résumé du soir ?
3. **Courses** : aiogram traite les messages en parallèle. Que se passe-t-il si on clique deux fois sur un bouton, si deux duels se croisent, si un mute est annulé pendant l'anti-flood ?
4. **Réseau** : `RetryAfter`, `Bad Gateway`, Groq, Deezer ou le site en panne. Un ban peut-il être perdu ? Le bot peut-il se bloquer ?
5. **Données** : ce qui est gardé, combien de temps, ce que contient la sauvegarde, ce qui grossit sans limite (base et mémoire).
6. **Vitesse** : requêtes SQL et appels Telegram par message ordinaire.
7. **Expérience** : pour chaque commande, combien de messages publics, combien de mots, est-ce compréhensible sans aide ?
8. **Code** : mort, en double, trop compliqué. Et surtout : quels comportements importants ne sont **pas testés** ?

Rendu attendu, trié par gravité (Bloquant, Important, Mineur) : `fichier:ligne`, scénario en une phrase, correctif en une phrase.
Pas de remarque de style. S'il n'y a rien à signaler sur un point, l'écrire.

## 4. Ce qu'on coupe

- **Jamais ou plus utilisés** : `/citer`, `/citation`, `/delcitation`, `/anniv`, `/anniversaires`, `/filter`, `/filters`, `/stop`, `/setrules`, `/lock`, `/unlock`, `/locks`, `/motinterdit`, `/couple`, `/elu`.
- **Blagues à texte fixe**, usées après une fois : `/blague`, `/love`, `/qi`, `/hack`, `/moqueur`, `/boule`, `/pileouface`, `/de` et les 6 autres dés. `/clash` devient une vraie vanne écrite par l'IA.
- **Outils sans intérêt** : `/ping`, `/id`, `/afk`, `/mods`, `/warns`, `/unwarn`, `/resetwarns`, `/warnlimit`, `/warnaction`.
- **Réglages éparpillés** (`/feur`, `/jeux`, `/sangmata`, `/antiflood`, `/ia on|off`…) : remplacés par **un seul panneau**, `/reglages`.
- `/feurboard`, `/topflocko` et `/top` deviennent un seul `/top` à onglets. Les anciens noms continuent d'ouvrir le bon onglet.

Aucune donnée n'est effacée : les tables restent en base, on n'enlève que le code.

## 5. Ce qu'on garde et qu'on améliore

- **Sanctions** : `/ban`, `/mute`, `/kick`, `/deban`, `/demute`, `/warn` (3 warns = mute 24 h, sans réglage). Sous un mute, des boutons `1 h` `24 h` `7 j` `Annuler` : on sanctionne d'abord, on ajuste d'un doigt.
- **`/info`** : fiche visible du seul modo, avec les boutons Mute, Ban, Warn.
- **`/report`** (ou `@admin`) : l'équipe reçoit le message en privé avec Supprimer, Mute 24 h, Bannir, Ignorer.
- **Accueil** : réglé sur le site, inchangé. Mais chaque nouvel accueil **efface le précédent**, et un bot ajouté par un membre est expulsé.
- **Résumé de 23 h**, musique, notes (`#nom`), anti-flood, sauvegardes : inchangés dans l'usage.
- **Titres du feur** : paliers à 3, 7, 15, 30 et 60.

## 6. Ce qu'on crée

1. **Réponses éphémères.** Aide, erreurs, fiches, logs, réglages, confirmations : visibles de la seule personne concernée. Une commande tapée en public pour une réponse privée est effacée. Repli : réponse normale effacée après 20 s.
2. **Le videur.** Les 5 premiers messages d'un inconnu sont vérifiés. Lien, transfert, contact : message retiré, explication privée, pas de sanction. Pub, arnaque ou vente repérée par l'IA (`qwen/qwen3.8-27b`, 23 bonnes réponses sur 23 à l'essai) : message retiré, mute 24 h, alerte à l'équipe avec Bannir et Libérer. Dans le doute, on laisse passer. IA en panne : les règles simples continuent.
3. **`/reglages`** : un panneau de boutons, un par fonction, vert ou rouge.
4. **`/profil`** : une carte en image (photo, titre, progression, messages, record flocko, « quoi »).
5. **Les titres** : Touriste (1 message), Curieux (10), Habitué (50), Bavard (150), Pilier (400), Légende (1 000), Feur Suprême (2 500). Affichés à côté du nom grâce aux étiquettes de Telegram. Une étiquette mise à la main n'est jamais écrasée.
6. **Une IA qui suit la conversation.** `/ia` lit les derniers messages du groupe, et répond aussi quand on écrit « feurbot ».
7. **`/quoi`** : « quoi de neuf ? ». Un résumé privé de ce qu'on a raté depuis son dernier message.
8. **Le sondage du jour** à 18 h : une question absurde écrite par l'IA. Un clic anonyme suffit, c'est la porte d'entrée des 63 % qui ne parlent jamais.

Budget IA : 15 demandes par personne et par jour, 85 au total, le reste est réservé au résumé et au sondage.

## 7. Direction visuelle

```css
--noir: #080505;  --rouge-clair: #ff7a7a;  --rouge: #ef4444;  --rouge-vif: #dc2626;  --bordeaux: #9f1239;
--blanc: #f7f1f1;  --rose-pale: #fca5a5;  --degrade: linear-gradient(135deg, #ef4444, #9f1239);
--halo-rouge: rgb(220 38 38 / .42) en haut;  --halo-bordeaux: rgb(159 18 57 / .32) en bas à droite;
--quadrillage: rgb(255 255 255 / .035);
```

- Le noir et le rouge très sombre dominent. Le rouge vif sert aux accents, le blanc aux informations importantes.
- Police **Geist**, graisses 700 à 900.
- Les images (`/profil`, `/top`) partagent le même moteur et le même fond. Le jaune de l'ancien `/topflocko` disparaît.
- Rendu en moins de 50 ms, JPEG, image réutilisée tant que rien ne change.

## 8. Emojis

- **Un pack d'icônes FeurBot** : un pavé au dégradé rouge et une icône blanche, comme le logo du site. Une icône par sens (ban, mute, flocko, duel, IA…), plus l'emoji « feur ».
- **Le grand FEUR** : des petites tuiles qui, collées bout à bout sur 3 lignes de 8, forment le mot en géant. 8 colonnes, parce que c'est la largeur du clavier d'emojis : le mot apparaît déjà assemblé dedans.
- Le bot répond à « quoi » avec ces emojis.

## 9. Règles à ne pas enfreindre

- Dépôt **public** : aucun secret, aucun identifiant de membre, aucun message réel.
- Aucune table ni donnée supprimée. Les changements de base ne font qu'ajouter.
- La liaison avec le site (`/api/gestion/welcome`, `/api/gestion/emoji`) ne change pas.
- `/flocko` : un tirage toutes les 12 h, le classement garde le record et ne se remet jamais à zéro. Flèches : ⬅️ suivant, ➡️ précédent.
- Préfixes `/`, `.` et `!`. L'équipe n'est jamais sanctionnée par un automatisme.
- La modération marche même si l'IA, Deezer ou le site est en panne.
- Pas de nouvelle dépendance pour faire tourner le bot. Mémoire sous 200 Mo.
- Textes courts, en français, second degré. Une phrase qui n'apprend rien s'enlève.

## 10. Livrables et vérification

1. La review écrite dans `docs/review-bot.md`, avec ce qui a été corrigé et ce qui ne l'a pas été.
2. Le code, tranche par tranche : couper, socle (éphémère, réglages, aide), modération, animation, images. Un commit par tranche.
3. `pyflakes` sans remarque et `tests/smoke.py` au vert après **chaque** tranche. Chaque nouvelle fonction a son test, y compris le cas où on n'a pas le droit.
4. Les images regardées à l'œil avant d'être validées.
5. Après la mise en ligne : logs sans erreur, compteurs de la base intacts, menu « / » à jour. Ne rien déclarer « fonctionnel » sans l'avoir vu tourner.
