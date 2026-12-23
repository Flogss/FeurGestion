# L'univers FEUR : emojis, stickers et Mega FEUR

Deux personnages, une seule blague. **QUOI**, une bulle bleue, chauve, un seul cheveu, pose toujours la question.
**FEUR**, une bulle rouge à la coiffure en feu, répond toujours. Chaque émotion de FEUR est une coupe de cheveux.

## Les packs

| Pack | Contenu | Qui peut l'envoyer |
|---|---|---|
| [Les personnages](https://t.me/addemoji/feur_by_feurzizibot) | 40 emojis animés | Abonnés Premium |
| [Les stickers](https://t.me/addstickers/stickersfeur_by_feurzizibot) | les mêmes 40 en grand, plus le Mega FEUR animé et fixe | **Tout le monde** |
| [Les objets vivants](https://t.me/addemoji/objetsfeur_by_feurzizibot) | 49 objets, 4 lettres et une case vide : ce sont les emojis des messages du bot | Abonnés Premium |
| [Mega FEUR animé](https://t.me/addemoji/megafeur_by_feurzizibot) | 48 cases à coller, 6 rangées de 8 | Abonnés Premium |
| [Mega FEUR fixe](https://t.me/addemoji/megafixe_by_feurzizibot) | la même image, immobile | Abonnés Premium |
| [FeurBot](https://t.me/addemoji/feurbot_by_feurzizibot) et [Le grand FEUR](https://t.me/addemoji/grandfeur_by_feurzizibot) | la première version, 80 emojis fixes : toujours en ligne, plus utilisés par le bot | Abonnés Premium |

Tout le monde **voit** les emojis animés. Seuls les abonnés Premium peuvent en **envoyer** : c'est une règle de Telegram.
Le pack de stickers existe pour cette raison, avec les mêmes animations. Un groupe boosté au niveau 4 peut aussi offrir un
pack d'emojis à tous ses membres.

## Format final et contraintes

| Création | Format final | Limites de Telegram respectées |
|---|---|---|
| 40 personnages | TGS, 512 × 512, 60 images/s, 1,6 à 3 s, 54 Ko au plus | 64 Ko, 3 s, tracés simples seulement, rien hors du cadre, boucle |
| 53 objets et lettres | TGS, comme ci-dessus | les mêmes |
| Mega FEUR animé | 48 TGS de 3 s, 20 Ko au plus chacun, tous en rythme | les mêmes, et 100 emojis au plus par message |
| Mega FEUR fixe | 48 PNG de 100 × 100 : la même composition, à l'image 0 | 100 × 100, fond transparent |
| Mega FEUR en sticker animé | WEBM VP9, 512 × 384, 30 images/s, 2,97 s, 250 Ko | 256 Ko, 3 s, sans son, un côté à 512 |
| Mega FEUR en sticker fixe | WEBP, 512 × 384, 120 Ko | un côté à 512 |
| Mega FEUR avec les persos | message de 70 emojis tirés au sort à chaque envoi | 100 emojis par message, 7 de large pour tenir sur un téléphone |
| Mega FEUR, le film | MP4 1280 × 720 de 6 s envoyé comme un GIF (4 Mo) ; version 1920 × 1080 dans `build/mega` | sans son |
| Photo de profil | JPG, 1024 × 1024, lisible dans un cercle de 28 px | JPG, recadrée en rond |
| Vidéo de profil | MP4, 800 × 800, 6 s, 30 images/s | carrée, 800 × 800 conseillé, sans son |

`tools/atelier/verifie.py` contrôle ces règles sur chaque fichier TGS avant publication.

## Les créations

<!-- tableau -->
| Création | Nom | Familles | Durée | Poids |
|---|---|---|---|---|
| 🔥 **La signature** | `feur` | FEUR | 2,8 s | 24 Ko |
| 😂 **Mort de rire** | `rire` | Réactions | 2,0 s | 31 Ko |
| 😡 **Crash out** | `rage` | Réactions | 2,4 s | 40 Ko |
| 💅 **Aura infinie** | `star` | FEUR | 3,0 s | 49 Ko |
| 🕺 **Disco** | `danse` | FEUR, Rares | 2,0 s | 9 Ko |
| 😱 **Chokbar** | `choc` | Réactions | 2,2 s | 36 Ko |
| 😭 **Les grandes eaux** | `pleure` | Réactions | 3,0 s | 23 Ko |
| ❤️‍🔥 **Banger** | `feu` | FEUR | 2,0 s | 42 Ko |
| 🫵 **CHEH** | `cheh` | FEUR, Réactions | 1,6 s | 20 Ko |
| 👏 **Bravo champion** | `bravo` | FEUR, Réactions | 2,4 s | 19 Ko |
| 😵‍💫 **Perché** | `perche` | Rares | 3,0 s | 52 Ko |
| ⚖️ **Coupable** | `juge` | FEUR | 2,4 s | 15 Ko |
| 😴 **Dodo** | `dodo` | FEUR, Réactions | 3,0 s | 7 Ko |
| 🥳 **La fête** | `fete` | FEUR, Réactions | 2,0 s | 28 Ko |
| 😰 **Chauve** | `panique` | Réactions | 2,4 s | 28 Ko |
| 🖕 **À la manivelle** | `doigt` | FEUR, Réactions | 2,8 s | 23 Ko |
| 👑 **FEUR en or** | `legende` | FEUR, Rares | 3,0 s | 23 Ko |
| 💇 **Le coif-feur** | `coiffe` | FEUR, Rares | 2,8 s | 29 Ko |
| 🍃 **Le bide** | `vent` | FEUR, Memes | 3,0 s | 30 Ko |
| 😍 **Coup de foudre** | `coeur` | FEUR, Réactions | 1,8 s | 7 Ko |
| ❓ **QUOI ?** | `quoi` | Memes | 2,4 s | 11 Ko |
| 🙃 **Tout va bien** | `toutvabien` | Memes | 3,0 s | 54 Ko |
| 🤓 **Euh… techniquement** | `nerd` | Memes | 2,8 s | 9 Ko |
| 🍿 **Il se régale** | `popcorn` | Memes, Réactions | 2,0 s | 21 Ko |
| ⏳ **Bloqué à 99 %** | `chargement` | Memes | 2,4 s | 5 Ko |
| 🔨 **BONK** | `bonk` | Memes | 1,8 s | 10 Ko |
| 👀 **Le malaise** | `chouette` | Memes | 3,0 s | 6 Ko |
| 🤡 **Le clown, c'est moi** | `clown` | Memes | 2,0 s | 8 Ko |
| 😐 **PNJ** | `pnj` | Memes | 2,4 s | 4 Ko |
| 🥀 **Le râteau** | `rateau` | Memes | 2,6 s | 11 Ko |
| 👍 **T'inquiète, ça va** | `chat` | Memes | 2,4 s | 6 Ko |
| 🤷 **Bof** | `pigeon` | Memes | 2,4 s | 7 Ko |
| 🗿 **Le moaï** | `moai` | Memes, Rares | 2,6 s | 17 Ko |
| 👌 **C'est carré** | `carre` | FEUR, Memes | 2,4 s | 22 Ko |
| 💀 **Je suis mort** | `mort` | Réactions, Rares | 2,0 s | 23 Ko |
| 🧻 **Au bout du rouleau** | `rouleau` | Memes | 3,0 s | 7 Ko |
| 😒 **Le seum** | `seum` | Réactions | 2,4 s | 16 Ko |
| 🤦 **Non mais sérieux** | `facepalm` | Réactions | 2,8 s | 8 Ko |
| 🤥 **Mytho** | `mytho` | Memes | 3,0 s | 14 Ko |
| ✊ **En grève** | `greve` | FEUR | 2,0 s | 26 Ko |

| Objet vivant | Remplace | Durée | Poids |
|---|---|---|---|
| `check` | ✅ | 3,0 s | 3 Ko |
| `croix` | ❌ | 3,0 s | 2 Ko |
| `interdit` | ⛔ | 3,0 s | 2 Ko |
| `muet` | 🔇 | 3,0 s | 3 Ko |
| `son` | 🔊 | 3,0 s | 2 Ko |
| `botte` | 👢 | 3,0 s | 1 Ko |
| `alerte` | ⚠ | 3,0 s | 1 Ko |
| `bouclier` | 🛡 | 3,0 s | 2 Ko |
| `couronne` | 👑 | 3,0 s | 3 Ko |
| `chrono` | ⏱ | 3,0 s | 5 Ko |
| `crayon` | ✏ | 3,0 s | 13 Ko |
| `poubelle` | 🗑 | 3,0 s | 3 Ko |
| `vague` | 🌊 | 3,0 s | 5 Ko |
| `sirene` | 🚨 | 3,0 s | 3 Ko |
| `profil` | 👤 | 3,0 s | 18 Ko |
| `barres` | 📊 | 3,0 s | 7 Ko |
| `trophee` | 🏆 | 3,0 s | 19 Ko |
| `fiole` | 🧪 | 3,0 s | 3 Ko |
| `pistolet` | 🔫 | 3,0 s | 4 Ko |
| `epees` | ⚔ | 3,0 s | 1 Ko |
| `robot` | 🤖 | 3,0 s | 6 Ko |
| `journal` | 📰 | 3,0 s | 18 Ko |
| `note` | 🎵 | 3,0 s | 5 Ko |
| `disquette` | 💾 | 3,0 s | 3 Ko |
| `engrenage` | ⚙ | 3,0 s | 3 Ko |
| `salut` | 👋 | 3,0 s | 1 Ko |
| `detective` | 🕵 | 3,0 s | 3 Ko |
| `punaise` | 📌 | 3,0 s | 3 Ko |
| `interro` | ❓ | 3,0 s | 3 Ko |
| `boum` | 💥 | 3,0 s | 2 Ko |
| `bulle` | 💬 | 3,0 s | 2 Ko |
| `cadenas` | 🔒 | 3,0 s | 2 Ko |
| `libre` | 🆓 | 3,0 s | 3 Ko |
| `manette` | 🎮 | 3,0 s | 3 Ko |
| `medaille` | 🎖 | 3,0 s | 2 Ko |
| `premier` | 🥇 | 3,0 s | 1 Ko |
| `deuxieme` | 🥈 | 3,0 s | 2 Ko |
| `troisieme` | 🥉 | 3,0 s | 2 Ko |
| `etincelles` | ✨ | 3,0 s | 3 Ko |
| `cloche` | 🔔 | 3,0 s | 3 Ko |
| `urne` | 🗳 | 3,0 s | 3 Ko |
| `porte` | 📥 | 3,0 s | 4 Ko |
| `info` | ℹ | 3,0 s | 1 Ko |
| `lien` | 🔗 | 3,0 s | 1 Ko |
| `sablier` | ⏳ | 3,0 s | 3 Ko |
| `cible` | 🎯 | 3,0 s | 4 Ko |
| `courbe` | 📈 | 3,0 s | 3 Ko |
| `loupe` | 🔍 | 3,0 s | 3 Ko |
| `trombone` | 📎 | 3,0 s | 2 Ko |
| `lettre_f` | F | 3,0 s | 19 Ko |
| `lettre_e` | E | 3,0 s | 19 Ko |
| `lettre_u` | U | 3,0 s | 16 Ko |
| `lettre_r` | R | 3,0 s | 19 Ko |
<!-- fin du tableau -->

## Audit des 80 premiers emojis

Constat d'ensemble : propres et lisibles, mais ce sont des icônes d'application posées sur un pavé rouge. Rien ne les relie à
FEUR, rien ne bouge, aucune n'exprime quoi que ce soit. **A** : l'idée est bonne, on la garde. **B** : à améliorer.
**C** : à remplacer. Résultat : 30 A, 18 B, 32 C. Même les A ont été redessinées, pour que le bot parle d'une seule voix.

| N° | Ancien emoji | Verdict | Constat | Devient |
|---|---|---|---|---|
| 01 | 🤡 feur | **C** | Le mot tassé sur deux lignes, sans visage ni émotion, alors que c'est l'emblème du pack | `clown` |
| 02 | ✅ check | **A** | Net, compris en un clin d'œil | `check` |
| 03 | ❌ x | **A** | Net, lisible à toutes les tailles | `croix` |
| 04 | ⛔ ban | **A** | Symbole universel | `interdit` |
| 05 | 🔇 volume-x | **A** | Clair, même si la croix est petite dans un message | `muet` |
| 06 | 🔊 volume-2 | **A** | Clair | `son` |
| 07 | 👢 log-out | **A** | Bonne flèche de sortie, mais rien ne dit « expulsé » | `botte` |
| 08 | ⚠ triangle | **B** | En rouge, il perd le jaune qui signale le danger | `alerte` |
| 09 | 🛡 shield | **B** | Bouclier vide, sans blason | `bouclier` |
| 10 | 👑 crown | **B** | Un trait blanc à la place de l'or : aucun prestige | `couronne` |
| 11 | ⏱ timer | **A** | Lisible | `chrono` |
| 12 | ✏ pencil | **A** | Lisible | `crayon` |
| 13 | 🗑 trash | **A** | Lisible | `poubelle` |
| 14 | 🌊 waves | **C** | Trois traits : on lit « brouillard », pas « vague » | `vague` |
| 15 | 🚨 siren | **B** | Bonne idée, mais une alarme immobile n'alerte personne | `sirene` |
| 16 | 👤 user | **A** | Lisible | `profil` |
| 17 | 📊 chart | **A** | Lisible | `barres` |
| 18 | 🏆 trophy | **B** | Juste, mais sans éclat ni fierté | `trophee` |
| 19 | 🧪 flask | **B** | Lisible, mais rien ne bout | `fiole` |
| 20 | 🔫 crosshair | **B** | Un viseur à la place d'un pistolet : ambigu | `pistolet` |
| 21 | ⚔ swords | **B** | Traits trop fins, brouillon dans un message | `epees` |
| 22 | 🤖 bot | **C** | Le robot de toutes les applis, aucun lien avec FEUR | `robot` |
| 23 | 📰 newspaper | **A** | Lisible | `journal` |
| 24 | 🎵 eighth-notes | **B** | De la musique qui ne bouge pas | `note` |
| 25 | 💾 save | **A** | Lisible | `disquette` |
| 26 | ⚙ settings | **A** | Lisible | `engrenage` |
| 27 | 👋 hand | **C** | Une main qui dit « stop » au lieu de saluer | `salut` |
| 28 | 🕵 venetian-mask | **C** | Un masque de bal pour un détective : hors sujet | `detective` |
| 29 | 📌 pin | **A** | Lisible | `punaise` |
| 30 | ❓ circle-question | **A** | Lisible | `interro` |
| 31 | 🔥 flame | **C** | L'emoji le plus important de FEUR, réduit à une goutte blanche | `feu` |
| 32 | 💥 bomb | **C** | Une bombe pour une explosion : hors sujet | `boum` |
| 33 | 💬 message-circle | **C** | La bulle, forme même de la mascotte, laissée vide | `bulle` |
| 34 | 🔒 lock | **A** | Lisible | `cadenas` |
| 35 | 🎮 gamepad | **B** | Juste, mais neutre pour des jeux qui piquent | `manette` |
| 36 | 🎖 medal | **B** | Le chiffre est illisible dans un message | `medaille` |
| 37 | ✨ sparkles | **B** | Des étincelles qui ne scintillent pas | `etincelles` |
| 38 | 🔔 bell | **A** | Lisible | `cloche` |
| 39 | 🗳 vote | **A** | Lisible | `urne` |
| 40 | 📥 log-in | **A** | Lisible | `porte` |
| 41 | ℹ info | **A** | Lisible | `info` |
| 42 | 🔗 link | **A** | Lisible | `lien` |
| 43 | ⏳ hourglass | **A** | Lisible | `sablier` |
| 44 | 👀 eye | **A** | Lisible, mais un seul œil pour une paire | `chouette` |
| 45 | 🎯 target | **B** | Trop proche du viseur | `cible` |
| 46 | 📈 trending-up | **A** | Lisible | `courbe` |
| 47 | 🔍 search | **A** | Lisible | `loupe` |
| 48 | 📎 paperclip | **A** | Lisible | `trombone` |
| 49 | 🆓 lock-open | **B** | Presque le même dessin que le cadenas fermé : gênant pour « banni / débanni » | `libre` |
| 50 | 🥇 numéro 1 | **A** | Lisible | `premier` |
| 51 | 🥈 numéro 2 | **A** | Lisible | `deuxieme` |
| 52 | 🥉 numéro 3 | **A** | Lisible | `troisieme` |
| 53 | 🟥 lettre F | **B** | Belle lettre, mais son fond noir fait un pavé sur un thème clair | `lettre_f` |
| 54 | 🟥 lettre E | **B** | Pareil | `lettre_e` |
| 55 | 🟥 lettre U | **B** | Pareil | `lettre_u` |
| 56 | 🟥 lettre R | **B** | Pareil | `lettre_r` |
| 57 à 80 | 🟥 les 24 cases du grand FEUR | **C** | Le mot se lit, mais les raies entre les rangées le coupent, et rien ne vit | Mega FEUR, 48 cases |

## Migration

- Les deux premiers packs ne sont ni supprimés ni modifiés : les anciens messages et les liens marchent toujours.
- Le bot lit ses emojis dans `feurbot/assets/univers.json`. Revenir en arrière = remettre l'ancien fichier (`tools/emoji-v1.json`
  garde les identifiants de la première version).
- Si Telegram refuse un emoji, le message repart aussitôt avec l'emoji ordinaire : personne ne voit d'erreur.

## Ajouter une création

1. Dessiner la scène dans `tools/atelier/` (une fonction qui renvoie les calques, la durée et la pose fixe).
2. `build/atelier/bin/python tools/atelier/fabrique.py nom`, puis regarder `build/feur/planche.png`.
3. `build/atelier/bin/python tools/atelier/verifie.py build/feur build/mega`
4. L'ajouter **à la fin** de `tools/atelier/catalogue.py`, avec un numéro de lot de plus : elle arrivera dans « Nouveautés ».
5. `railway run --service FeurGestion -- .venv/bin/python tools/atelier/publie.py --publier`
6. `build/atelier/bin/python tools/atelier/catalogue.py` met à jour le tableau ci-dessus.

Outils à installer une fois : `python -m venv build/atelier && build/atelier/bin/pip install rlottie-python skia-python numpy pillow fonttools`, et ffmpeg.
