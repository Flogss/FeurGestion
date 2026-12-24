# FeurBot

Le bot de **feurchat** : il tient la porte, il range le bazar, et il répond « feur » quand on dit « quoi ». Évidemment.

Python 3.13 + [aiogram](https://docs.aiogram.dev/) + SQLite + Pillow, en long polling (pas de serveur web, pas de domaine).

- **Il écrit peu.** Une phrase tient en 70 signes, un écran en neuf lignes. Un test l'impose.
- **Le chat appartient aux conversations.** Ce qui ne regarde qu'une personne n'est vu que d'elle.
- **Tout se fait en répondant à un message, ou avec un bouton.**
- **Dans le doute, il laisse passer.** L'équipe a toujours un bouton « Annuler ».

Au départ inspiré de [MissKatyPyro](https://github.com/yasirarism/MissKatyPyro) (yasirarism), puis réécrit.

## Commandes

Elles marchent avec `/`, `.` ou `!`. Le menu « / » de Telegram montre à chacun celles de son rôle.

| Tout le monde | |
| --- | --- |
| `/menu` | Tout ce que le bot sait faire, par pages |
| `/flocko` | Ton taux, toutes les 12 h |
| `/code` | Le code du jour : quatre personnages à trouver, le même pour tous |
| `/duel`, `/roulette`, `/proces`, `/imposteur` | Les jeux |
| `/collection`, `/donner` | Tes personnages, et offrir un double |
| `/emojis`, `/mega` | Les stickers FEUR, et le mot en géant |
| `/profil`, `/top` | Ta carte, les classements |
| `/quoi` | Ce que tu as raté |
| `/souvenir` | Un message qui a fait réagir |
| `/ia`, `/clash` | Parler à l'IA, ou lui demander une vanne. Écrire « feurbot » marche aussi |
| `/notes`, `#nom` | Les notes du groupe |
| `/report`, `@admin` | Prévenir l'équipe, en privé |

| Équipe | En réponse, ou avec `@pseudo` / ID |
| --- | --- |
| `/ban`, `/mute [1h] [raison]` | Efface aussi le message visé. Durée, raison et « Annuler » en boutons |
| `/deban`, `/demute` | Revenir en arrière |
| `/kick`, `/warn [raison]` | Expulser ; avertir (au 3ᵉ, mute de 24 h) |
| `/info`, `/logs` | La fiche de quelqu'un, les dernières sanctions |
| `/del`, `/purge`, `/pin`, `/unpin` | Ménage et épingles |
| `/replique` | Garder une bonne phrase : le bot s'en servira pour répondre à « quoi » |

| Admins du bot | |
| --- | --- |
| `/reglages` | Tout le reste : ce qu'il dit seul, jeux, IA, videur, membres, données |
| `/mod`, `/unmod` | Nommer ou retirer un modo |
| `/save nom texte`, `/clear nom` | Une note (texte ou média). `#regles` sert de règlement |
| `/welcome` | La bienvenue |
| `/resume`, `/sondage`, `/quiz`, `/palmares` | Publier maintenant |
| `/backup`, `/restore` | Sauvegarder et restaurer la base |

Un modo sanctionne, mais ne règle rien et ne touche ni à un autre modo ni à un admin. Pour recevoir les alertes, il fait
`/start` au bot en privé une fois.

## Ce qu'il fait seul

- **« Quoi »** : le groupe a quelques secondes pour répondre « feur » avant lui.
- **Événements** : un personnage à attraper, un intrus, un vieux souvenir. Seulement si le groupe parle.
- **18 h** : un sondage, « Qui a dit ça ? », ou le palmarès le dimanche. **23 h** : le résumé, en trois lignes.
- **Bienvenue** : une phrase, un personnage offert, et un bouton pour saluer le nouveau.

Les personnages, les formats et les packs : [`docs/univers-feur.md`](docs/univers-feur.md).
Les choix de la V3 et ce qui a changé : [`docs/v3.md`](docs/v3.md).

## Modération

- **Videur** : les 5 premiers messages d'un nouveau sont vérifiés. Lien, transfert ou contact : retiré. Pub, arnaque ou vente :
  il faut deux indices pour qu'il agisse seul ; sinon il prévient l'équipe et laisse le message.
- **Liens piégés** (attrape-IP, fausses adresses) : retirés, quel que soit l'auteur. Sources dans [`docs/v3.md`](docs/v3.md).
- **Anti-flood** : 8 messages en 6 secondes, ou 4 fois le même en une minute. Mute de 1 min, 10 min, puis 1 h.
- **Anti-raid** : 8 arrivées en une minute, et les suivants attendent que l'équipe ouvre.
- **Contester** : une personne sanctionnée a un bouton pour le dire à l'équipe.

## IA

Groq, gratuit, clé dans `GROQ_API_KEY`. Sans clé, tout le reste marche.

- Conversation, procès et videur : `qwen/qwen3.8-27b`. Résumé et vannes : `openai/gpt-oss-120b`, puis `openai/gpt-oss-20b` en secours.
- Une part du quota est réservée au videur : bavarder ne le désarme pas.
- Les messages gardés pour le contexte (texte seulement) sont effacés au bout de 48 h. Les liens et les `@` d'une réponse sont neutralisés.

## Musique

`@feurzizibot titre`, dans n'importe quelle conversation : les morceaux de Deezer s'affichent avec leur pochette, et l'extrait
de 30 s part dans la discussion. Pour coller la pochette au fichier, le bot l'envoie une fois en silence à l'admin, puis l'efface.

## Bienvenue

- `/welcome` : l'état et un aperçu. `/welcome list`, `/welcome add texte`, `/welcome del 3`, `/welcome on|off|reset`.
- Un média : `/welcome` en légende ou en réponse. `/welcome nomedia` l'enlève.
- Relié au site FeurBox (`SITE_URL` + `SITE_API_KEY`), les textes se règlent là-bas. Tant que ce sont ceux d'origine, le bot en
  envoie la version courte ; un texte réécrit sur le site part tel quel.

## Données

- SQLite sur un volume Railway (`/data`) : rien ne se perd aux mises en ligne.
- Chaque nuit à 4 h, une sauvegarde part en silence à l'admin. `/restore` garde d'abord la base actuelle dans `/data/avant-restauration.db`.
- Chaque sanction est enregistrée, même faite à la main par un autre admin.

## Performances

Mesuré : 0,55 ms de calcul par message, 84 Mo de mémoire en ligne, démarrage en 0,35 s.

## Mise en place

1. Ajouter le bot au groupe, **admin** avec « Bannir », « Supprimer des messages » et « Épingler des messages ».
2. L'admin envoie `/start` au bot en privé.
3. Pour la musique, dans @BotFather : `/setinline`, puis `/setinlinefeedback` → `Enabled`.

| Variable ([`.env.example`](.env.example)) | Rôle |
| --- | --- |
| `BOT_TOKEN` | Token @BotFather |
| `CHAT_ID` | ID du groupe (avec ou sans `-100`) |
| `ADMIN_IDS` | IDs autorisés, séparés par des virgules |
| `LOG_CHAT_ID` | Destination des logs (défaut : premier admin en privé, `off` pour couper) |
| `DB_PATH` | Fichier SQLite (Railway : `/data/feurgestion.db`) |
| `GROQ_API_KEY` | Facultatif : l'IA |
| `TZ` | Fuseau des dates (défaut `Europe/Paris`) |
| `SITE_URL` / `SITE_API_KEY` | Facultatif : la bienvenue réglée sur le site FeurBox |

## Lancer et tester

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
BOT_TOKEN=... CHAT_ID=... ADMIN_IDS=... .venv/bin/python -m feurbot
```

De faux membres parlent au vrai bot, face à un faux Telegram, sans réseau :

```bash
.venv/bin/python tests/smoke.py --vite              # tout, réparti sur le processeur
.venv/bin/python tests/smoke.py duel top            # seulement les tests dont le nom contient un de ces mots
SINGE=20000 .venv/bin/python tests/smoke.py singe   # un singe qui essaie n'importe quoi
```
