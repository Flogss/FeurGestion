# FeurBot

Le bot de **feurchat** : il tient la porte, il range le bazar, et il répond « feur » quand on dit « quoi ». Évidemment.

Python 3.13 + [aiogram](https://docs.aiogram.dev/) + SQLite + Pillow, en long polling (pas de serveur web, pas de domaine).

Trois règles de conception :

- **Le chat appartient aux conversations.** L'aide, les réglages, les fiches et les erreurs ne s'affichent que pour la personne
  qui les demande (messages éphémères de Telegram). Un seul accueil reste affiché à la fois.
- **Tout se fait en répondant à un message ou avec un bouton.** Pas de syntaxe à retenir.
- **Dans le doute, on laisse passer.** L'équipe a toujours un bouton « Annuler ».

Au départ inspiré de [MissKatyPyro](https://github.com/yasirarism/MissKatyPyro) (yasirarism), puis réécrit.

## Commandes

Elles marchent avec `/`, `.` ou `!`. Le menu « / » de Telegram montre à chacun celles de son rôle.

### Tout le monde

| Commande | Effet |
| --- | --- |
| `/emojis` | La boutique FEUR : 40 personnages animés, par famille, avec favoris et recherche. Deux touches, le sticker est parti |
| `/mega` | Le Mega FEUR en 48 emojis animés. `/mega persos`, `/mega fixe`, `/mega film` pour les autres versions |
| `/flocko` | Ton taux de flocko : un tirage toutes les 12 h, record jamais remis à zéro |
| `/profil` | Ta carte : titre, messages, records |
| `/top` | Les classements en image : flocko, feur, messages de la semaine (⬅️ page suivante, ➡️ page précédente) |
| `/duel @pseudo` | Au signal, le premier qui tire gagne. L'autre se tait 1 minute |
| `/roulette` | Un barillet pour tout le groupe : une balle, six coups |
| `/ia question` | L'IA répond. Écrire « feurbot » dans une phrase ou répondre à un de ses messages marche aussi |
| `/clash @pseudo` | Une vanne sur mesure |
| `/quoi` | Ce que tu as raté depuis ton dernier message, rien que pour toi |
| `/notes`, `#nom` | Les notes du groupe |
| `/report` | En réponse : prévient l'équipe en privé (`@admin` en réponse aussi) |
| `/help` | L'aide, en un écran |

### Équipe (admins et modos)

La cible se donne en **répondant à un message**, ou avec `@pseudo` / ID. Durée et raison sont facultatives : `30m`, `1h30m`, `1j`, `1w`.

| Commande | Effet |
| --- | --- |
| `/ban`, `/mute [durée] [raison]` | Efface aussi le message visé, transféré d'abord dans les logs comme preuve. Boutons : 1 h, 24 h, 7 j, Annuler |
| `/deban`, `/demute` | Revenir en arrière |
| `/kick [raison]` | Expulser (peut revenir) |
| `/warn [raison]` | Avertir : au 3ᵉ warn, mute de 24 h et compteur remis à zéro |
| `/info` | La fiche : activité, sanctions, anciens noms, et des boutons pour agir |
| `/logs` | Les dernières sanctions |
| `/del`, `/purge`, `/pin`, `/unpin` | Ménage et épingles |

### Admins du bot

| Commande | Effet |
| --- | --- |
| `/reglages` | Un panneau de boutons : vert = activé, rouge = coupé |
| `/mod`, `/unmod` | Nommer ou retirer un modo |
| `/save nom texte`, `/clear nom` | Créer ou supprimer une note (texte ou média). `#regles` sert de règlement |
| `/welcome` | Les textes et le média de bienvenue |
| `/resume`, `/sondage` | Publier maintenant le résumé ou le sondage du jour |
| `/backup`, `/restore` | Sauvegarder et restaurer la base |

**Modos** : ils sanctionnent, mais ne configurent rien et ne touchent ni à un autre modo ni à un admin. Ce ne sont pas des admins
Telegram. Pour recevoir les alertes, chacun doit faire `/start` au bot en privé une fois.

## L'univers FEUR

40 personnages animés, 53 objets vivants, un Mega FEUR en cinq versions : tout est décrit dans
[`docs/univers-feur.md`](docs/univers-feur.md) (packs, formats, contraintes, audit de la première version, ajout d'une création).

- La grille s'ouvre dans n'importe quelle conversation : `@feurzizibot`, un point, un mot (`.rire`, `.memes`, `.😂`, `.favoris`).
- Les emojis des messages du bot sont ces objets vivants. Si Telegram en refuse un, l'emoji ordinaire prend sa place.
- « quoi » : une réplique, souvent un sticker, 1 fois sur 25 un rare, 1 fois sur 100 le Mega FEUR.

## Le videur

Les **5 premiers messages** d'un nouveau sont vérifiés, ensuite on lui fait confiance :

- lien, transfert, contact, story, message d'un autre bot : retiré, avec une explication que lui seul voit ;
- pub, arnaque ou vente repérée par l'IA : retiré, mute 24 h, et l'équipe reçoit l'alerte avec des boutons ;
- dans le doute, ou si l'IA est en panne, le message passe. Un bot ajouté par un simple membre est mis dehors.

## Anti-flood

- **Rafale** : 8 messages en 6 secondes (`doux` : 10, `strict` : 6). Un album compte pour un message.
- **Copier-coller** : le même message 4 fois en une minute (`doux` : 5, `strict` : 3).
- Sanction progressive sur 24 h : 1 min, 10 min, puis 1 h de mute, avec un bouton « Annuler ». L'équipe n'est jamais concernée.

## IA

- Modèle `openai/gpt-oss-120b` via Groq (secours : `openai/gpt-oss-20b`), clé dans `GROQ_API_KEY`. Sans clé, tout le reste marche.
- Le videur a son propre modèle (`qwen/qwen3.8-27b`) et son propre quota : bavarder avec l'IA ne le désarme pas.
- Chaque soir : un sondage à 18 h, un résumé de 3 à 5 lignes à 23 h.
- Garde-fous : 8 s entre deux questions, un quota par personne et par jour, et les liens ou `@` glissés dans une réponse sont neutralisés.
- Les messages gardés pour le contexte (texte seulement) sont effacés au bout de 48 h.

## Musique (mode inline)

Dans n'importe quelle conversation, taper `@feurzizibot` puis un titre ou un artiste, sans appuyer sur Entrée :
les morceaux de Deezer s'affichent avec leur pochette (Top France si rien n'est tapé).

Le morceau choisi part d'abord comme une carte (grande pochette + « 🎵 Titre — Artiste »), puis le bot la remplace
par l'extrait de 30 s, pochette intégrée au lecteur. Le remplacement est automatique si l'« inline feedback »
est activé dans @BotFather, sinon il se fait avec le bouton ▶️ de la carte.

Pour coller la pochette au fichier, le bot envoie l'extrait une seule fois en silence dans la conversation
privée de l'admin (`LOG_CHAT_ID`), l'efface aussitôt et garde le fichier en base pour les fois suivantes.
Utilise l'API publique de Deezer (gratuite, sans clé). Les morceaux complets ne sont pas envoyés.

## Bienvenue

À chaque arrivée, une variante est tirée au hasard (jamais deux fois la même d'affilée) et personnalisée
avec le nom et le numéro du membre. Un seul accueil reste affiché : le nouveau remplace le précédent.

- `/welcome` — voir l'état et un aperçu
- `/welcome list`, `/welcome add texte`, `/welcome del 3` — gérer les variantes
- `/welcome Salut {mention} !` — tout remplacer par un seul texte (la mise en forme Telegram est gardée)
- Photo / GIF / vidéo avec la légende `/welcome`, ou en réponse à un média — ajoute le média
- `/welcome nomedia`, `/welcome on` / `/welcome off`, `/welcome reset`

Relié au site FeurBox (`SITE_URL` + `SITE_API_KEY`) : les textes et l'activation se règlent dans l'admin du site
(Telegram → Bienvenue du chat), relus au plus une fois par minute ; si le site ne répond pas, la dernière version
reçue continue de servir. Le média se règle toujours ici.

## Données et sauvegardes

- La base SQLite est sur un volume Railway (`/data`) : elle survit aux déploiements et aux redémarrages.
- Au démarrage, le bot écrit dans les logs le nombre de lignes des tables principales.
- Chaque nuit à 4 h, une sauvegarde part en silence dans la conversation privée de l'admin.
- `/backup` : sauvegarde à la demande, envoyée en privé.
- `/restore` en privé, en réponse à un fichier de sauvegarde : remet la base dans cet état
  (la base actuelle est d'abord gardée dans `/data/avant-restauration.db`).

## Performances

- Serveur Railway à Amsterdam (`eu-west`), à côté des serveurs de Telegram.
- Réglages, modos, admins et compteurs gardés en mémoire : un message ordinaire ne lit pas la base.
- SQLite en WAL avec `synchronous=NORMAL` ; `uvloop` et `orjson` pour la boucle et le JSON.
- Images dessinées en quelques dizaines de millisecondes, réutilisées telles quelles tant que le classement ne change pas.
- Les emojis et stickers sont déjà chez Telegram : le bot n'envoie que leur identifiant.
- Mesuré sans le réseau : 0,5 ms de calcul par message, 500 messages d'un coup en 0,2 s, une image en 10 à 30 ms.

## Logs

- Chaque sanction est enregistrée en base (qui, par qui, quand, durée, raison) et visible via `.info` / `.logs`.
- Un log détaillé part en privé à l'admin (ou dans `LOG_CHAT_ID`) : `#BAN #id123…`, `#WARN`, `#REPORT`…,
  avec le lien et le message visé transféré comme preuve.
- Les sanctions faites **à la main** par d'autres admins sont aussi journalisées.
- Arrivées (avec le lien d'invitation utilisé), départs, changements de pseudo et de nom sont enregistrés.
  Telegram ne donne pas l'historique d'avant : il commence quand le bot voit la personne.

## Mise en place côté Telegram

1. Ajouter le bot au groupe et le passer **admin** avec les droits **« Bannir des utilisateurs »**,
   **« Supprimer des messages »** et **« Épingler des messages »** (sans admin il ne voit pas les `.commandes`).
2. L'admin envoie `/start` au bot en privé pour recevoir les logs.
3. Pour la musique : dans @BotFather, `/setinline` (texte d'invite, ex. « Titre ou artiste… »)
   puis `/setinlinefeedback` → `Enabled` pour que l'extrait remplace la carte tout seul.

## Variables d'environnement

Voir [`.env.example`](.env.example).

| Variable | Rôle |
| --- | --- |
| `BOT_TOKEN` | Token @BotFather |
| `CHAT_ID` | ID du groupe géré (avec ou sans `-100`) |
| `ADMIN_IDS` | IDs autorisés, séparés par des virgules |
| `LOG_CHAT_ID` | Destination des logs (défaut : premier admin en privé, `off` pour couper) |
| `DB_PATH` | Fichier SQLite (Railway : `/data/feurgestion.db` sur un volume, nom historique gardé) |
| `TZ` | Fuseau des dates (défaut `Europe/Paris`) |
| `SITE_URL` / `SITE_API_KEY` | Facultatif : bienvenue réglée dans l'admin du site FeurBox (même clé que `GESTION_API_KEY` du site) |

## Lancer en local

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
BOT_TOKEN=... CHAT_ID=... ADMIN_IDS=... .venv/bin/python -m feurbot
```

Tests : de faux membres parlent au vrai bot, face à un faux Telegram, sans réseau.

```bash
.venv/bin/python tests/smoke.py            # tout, en 2 secondes
.venv/bin/python tests/smoke.py duel top   # seulement les tests dont le nom contient un de ces mots
```

La review complète qui a mené à cette version : [`docs/review-bot.md`](docs/review-bot.md).
