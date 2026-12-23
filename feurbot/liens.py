"""Les liens piégés, reconnus sans rien demander à personne : ni IA, ni service extérieur.

- l'adresse affichée n'est pas celle où l'on va ;
- le sosie d'un site connu (steamcommunlty.com, discord-nitro.gift, discörd.com) ;
- un site fait pour récupérer l'adresse IP de ceux qui cliquent, ou une adresse IP toute nue ;
- un programme déguisé en vidéo ou en document.

`trap(message)` dit pourquoi, ou None. Dans le doute, le lien passe.
"""

import ipaddress
import re
import unicodedata
from os.path import commonprefix
from urllib.parse import urlsplit

from aiogram.enums import MessageEntityType
from aiogram.types import Message

from .utils import LINK_RE

# Ce que les arnaques imitent -> les vraies adresses (leurs sous-domaines suivent)
BRANDS = {
    "telegram": "telegram.org telegram.me telegram.dog telegram.space telegra.ph t.me",
    "discord": "discord.com discord.gg discord.gift discord.new discord.media discord.dev discordapp.com discordapp.net discordstatus.com",
    "steam": "steampowered.com steamcommunity.com steamstatic.com steamgames.com steamusercontent.com steamdeck.com steamdb.info steamgifts.com steamcharts.com",
    "paypal": "paypal.com paypal.me paypalobjects.com",
    "netflix": "netflix.com",
    "spotify": "spotify.com spotify.link spoti.fi",
    "instagram": "instagram.com",
    "snapchat": "snapchat.com",
    "whatsapp": "whatsapp.com whatsapp.net wa.me",
    "roblox": "roblox.com",
    "fortnite": "fortnite.com fortnitetracker.com",
    "epicgames": "epicgames.com epicgames.dev",
    "amazon": "amazon.com amazon.fr amzn.to amzn.eu",
    "binance": "binance.com",
    "leboncoin": "leboncoin.fr leboncoin.info",
    "vinted": "vinted.fr vinted.com",
    "colissimo": "colissimo.fr",
    "chronopost": "chronopost.fr",
    "laposte": "laposte.fr laposte.net",
    "ameli": "ameli.fr",
}
OFFICIAL = {site: brand for brand, sites in BRANDS.items() for site in sites.split()}
# Assez longs et assez rares pour qu'une seule lettre d'écart soit louche (« laposte » a un voisin honnête : Laporte)
NEAR = ("telegram", "discord", "steamcommunity", "steampowered", "netflix", "spotify", "instagram", "snapchat", "whatsapp",
        "fortnite", "epicgames", "leboncoin", "colissimo", "chronopost")
HONEST = {"discorde", "discard", "discords"}
HOOK = re.compile(
    r"nitro|gift|free|gratuit|premium|login|log-?in|connexion|connect|secur|verif|support|account|compte|airdrop|bonus|reward|claim|promo"
    r"|gagn|win|livraison|colis|rembours|paiement|payment|amende|suivi|renouvel|vitale"
)
# Trouvés dans au moins deux listes publiques d'attrape-IP (décembre 2026)
GRABBERS = set(
    "stopify.co leancoding.co shrekis.life screenshot.best gamingfun.me headshot.monster yourmy.monster progaming.monster gaming-at-my.best "
    "imageshare.best lovebird.guru locations.quest partpicker.shop sportshub.bar dateing.club cheapcinema.club bmwforum.co freegiftcards.co "
    "spottyfly.com catsnthing.com catsnthings.fun curiouscat.club fortnight.space fortnitechat.site joinmy.site quickmessage.us "
    "xda-developers.us youshouldclick.us 2no.co yip.su maper.info iplis.ru ipgraber.ru ipgrabber.ru".split()
)
PROGRAMS = (".exe", ".scr", ".bat", ".cmd", ".msi", ".vbs", ".ps1", ".jar", ".lnk", ".apk", ".hta", ".pif")
DISGUISED = re.compile(r"\.(?:mp4|mov|avi|mp3|jpe?g|png|gif|pdf|docx?|xlsx?|txt|zip)\s*(?:" + "|".join(map(re.escape, PROGRAMS)) + r")$", re.I)
ALIASES = {"youtu": "youtube", "redd": "reddit", "fb": "facebook", "twitter": "x", "t": "telegram", "goo": "google", "g": "google"}

_TWINS = str.maketrans("аеорсухіјѕԁӏкмтвнαορνικτυε", "aeopcyxijsdlkmtbhaopviktue")  # lettres cyrilliques et grecques qui ont l'air des nôtres
_DIGITS = str.maketrans("013457", "oleast")


def plain(text: str) -> str:
    """Minuscules, sans accents ni lettres d'un autre alphabet déguisées en lettres latines."""
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(ch))
    return text.translate(_TWINS)


def _host(url: str) -> str:
    """Le site où mène ce lien ; vide si ce n'est pas un lien du web."""
    try:
        parts = urlsplit(url if "://" in url else f"http://{url}")
        host = (parts.hostname or "").rstrip(".").removeprefix("www.") if parts.scheme.lower() in ("http", "https") else ""
        return host.encode().decode("idna") if "xn--" in host else host
    except (ValueError, UnicodeError):
        return ""


def _site(host: str) -> str:
    """« a.b.exemple.fr » → « exemple.fr », « amazon.co.uk » en entier."""
    parts = host.split(".")
    double = len(parts) > 2 and len(parts[-1]) == 2 and parts[-2] in ("co", "com", "gouv", "org", "net")
    return ".".join(parts[-3:] if double else parts[-2:])


def _near(a: str, b: str) -> bool:
    """À une faute près : une lettre en plus, en moins, changée, ou deux voisines échangées."""
    start = len(commonprefix([a, b]))
    end = len(commonprefix([a[start:][::-1], b[start:][::-1]]))
    a, b = a[start : len(a) - end], b[start : len(b) - end]
    return max(len(a), len(b)) <= 1 or (len(a) == 2 and a == b[::-1])


def _imitates(host: str) -> str | None:
    """La marque dont cette adresse est le sosie."""
    site = _site(host)
    if site in OFFICIAL:
        return None
    name = site.split(".")[0]
    if name in BRANDS or name in HONEST:
        return None  # leur nom exact sous une autre extension : « amazon.it »
    fake = plain(name).translate(_DIGITS).replace("rn", "m").replace("vv", "w")
    for known in NEAR:
        if _near(fake, known):
            return "steam" if known.startswith("steam") else known
    words = re.split(r"[.-]", plain(host).translate(_DIGITS))
    for brand in BRANDS:
        if fake == brand:
            return brand
        if any(f"{address}." in host for address in BRANDS[brand].split()):  # « paypal.com.exemple.ru »
            return brand
        rest = [word.removeprefix(brand) for word in words]
        if rest != words and HOOK.search(" ".join(rest)):  # « discord-nitro.gift », « telegrampremium.xyz »
            return brand
    return None


def _why(url: str, shown: str | None) -> str | None:
    host = _host(url)
    if not host:
        return None
    site = _site(host)
    if site in GRABBERS or site.split(".")[0] in ("grabify", "iplogger"):
        return "il sert à récupérer l'adresse IP de ceux qui cliquent"
    try:
        if not ipaddress.ip_address(host).is_private:
            return "il mène à une adresse IP, pas à un vrai site"
        return None
    except ValueError:
        pass
    pretended = urlsplit(url if "://" in url else f"http://{url}").username
    if pretended and "." in pretended:
        return f"il fait semblant d'aller sur {pretended}, mais mène à {host}"
    brand = _imitates(host)
    if brand:
        return f"il imite {brand.capitalize()}"
    if any("a" <= ch <= "z" for ch in host) and any(ch.isalpha() and ord(ch) in _TWINS for ch in host):
        return "des lettres étrangères se cachent dans l'adresse"
    seen = LINK_RE.search(shown) if shown else None
    displayed = _host(seen.group(0)) if seen else ""
    if displayed and (seen.group(0) == shown.strip() or _site(displayed) in OFFICIAL):
        names = [ALIASES.get(name, name) for name in (_site(displayed).split(".")[0], site.split(".")[0])]
        if names[0] != names[1] and OFFICIAL.get(_site(displayed), 0) != OFFICIAL.get(site, 1):
            return f"il affiche {displayed}, mais mène à {host}"
    return None


def trap(message: Message, stranger: bool = False) -> str | None:
    """Pourquoi ce message est piégé, ou None. `stranger` : un nouveau, dont on n'accepte aucun programme."""
    name = (message.document.file_name or "").strip() if message.document else ""
    if DISGUISED.search(name) or (stranger and name.lower().endswith(PROGRAMS)):
        return "c'est un programme à installer"
    text = message.text or message.caption or ""
    for entity in message.entities or message.caption_entities or []:
        if entity.type == MessageEntityType.URL:
            why = _why(entity.extract_from(text), None)
        elif entity.type == MessageEntityType.TEXT_LINK:
            why = _why(entity.url, entity.extract_from(text))
        else:
            continue
        if why:
            return why
    return None
