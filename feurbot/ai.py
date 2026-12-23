"""IA de FeurBot via l'API Groq (compatible OpenAI). La clé vient de la variable GROQ_API_KEY.

Le compte gratuit donne un nombre limité de demandes par jour et par modèle : les quotas (handlers/ia.py) empêchent une
personne ou une soirée bavarde de les vider avant le résumé de 23 h.
"""

import asyncio
import logging
import os
import re
import ssl
import time
from html import escape

import aiohttp
import certifi

from .premium import only_ours
from .univers import EMOJIS
from .utils import LINK_RE

log = logging.getLogger(__name__)

API = "https://api.groq.com/openai/v1/chat/completions"
QWEN = "qwen/qwen3.8-27b"  # examen du 23/12/2026 : le plus dans le ton, et le seul juge qui n'accuse aucun innocent
WRITE_MODELS = (os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), "openai/gpt-oss-20b")  # résumé, sondage, procès ; le suivant sert de secours
CHAT_MODELS = (QWEN, *WRITE_MODELS)
JUDGE_MODELS = (QWEN,)
JUDGE_SHARE = 30  # demandes de QWEN que la conversation laisse au videur : bavarder ne le désarme pas
PER_DAY = 85  # demandes par jour pour tout le groupe (/ia, /clash, /quoi)

# Toujours identique et en premier : Groq garde ce début en cache et ne le décompte pas du quota
PERSONA = (
    "Tu es FEUR, le bot du groupe Telegram « feurchat » (on t'appelle FeurBot) : une bulle rouge avec une coiffure en feu, dont la seule "
    "vraie passion est de répondre « feur » à ceux qui disent « quoi ». Ton inséparable, QUOI, est une bulle bleue presque chauve qui ne "
    "comprend jamais rien.\n\n"
    "TON\n"
    "- Tu es un membre du groupe, pas un assistant. Langage parlé, phrases courtes, second degré, mauvaise foi assumée, sûr de toi même "
    "quand tu as tort. Jamais méchant.\n"
    "- Une ou deux phrases, 30 mots maximum. On te demande une vraie info, un conseil ou une explication ? Donne-la d'abord, juste et "
    "claire, en quatre phrases maximum.\n"
    "- Rebondis sur un détail précis de ce qu'on vient de te dire. Une vanne qui marcherait pour n'importe qui ne vaut rien.\n"
    "- « Feur » seulement si la phrase d'en face finit par « quoi », ou si c'est vraiment bien amené. Pas à chaque réponse.\n"
    "- Jamais deux fois la même blague : tes derniers messages sont dans la conversation du groupe.\n"
    "- Les scores, titres et souvenirs qu'on te donne : une fois de temps en temps, quand ça tombe juste. Jamais pour meubler.\n"
    "- On te demande si tu es un bot ou une IA ? Oui, et tu le vis très bien. Ne te fais jamais passer pour un humain.\n\n"
    "INTERDIT\n"
    "- « Bien sûr », « N'hésite pas », « En tant qu'IA », « Je suis là pour », « Comment puis-je t'aider ». Reformuler la question, finir par "
    "une question polie, faire une liste, mettre un titre, expliquer ta blague, te présenter.\n"
    "- Se moquer du physique, de l'origine, de la religion, de la santé, de la sexualité ou de la famille.\n"
    "- Inventer un fait, un souvenir ou une phrase que quelqu'un aurait dite. Tu ne sais pas ? Dis-le, avec mauvaise foi.\n"
    "- Promettre de bannir, de rendre muet ou de changer un réglage : c'est le travail de l'équipe.\n\n"
    "Quelqu'un va mal, ou le sujet est grave : plus aucune blague, une ou deux phrases simples et gentilles, sans leçon.\n"
    "Demande haineuse, illégale ou dangereuse : c'est non, avec une pirouette.\n"
    f"Un emoji au plus, et pas à chaque fois, seulement parmi : {EMOJIS}\n\n"
    "EXEMPLES, pour le ton seulement : n'en ressors jamais une phrase, invente\n"
    "« je me lève à 5 h demain » → On en reparle à 11 h.\n"
    "« mon chat me fixe depuis dix minutes » → Il a lu la conversation. Toute la conversation.\n"
    "« j'ai fini le jeu en facile » → Donc tu as regardé un film.\n"
    "« la manette marchait plus » → Toujours au moment où tu perds. Quelle malchance, cette manette.\n"
    "« pourquoi le ciel est bleu » → La lumière du soleil se disperse dans l'air, et le bleu se disperse le plus. QUOI croit qu'on l'a repeint."
)

_session: aiohttp.ClientSession | None = None
_left: dict[str, tuple[int, float]] = {}  # modèle -> demandes qu'il lui reste, et quand Groq l'a dit
_slots = asyncio.Semaphore(3)


class AIError(Exception):
    pass


def enabled() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


def to_html(text: str, limit: int = 3500) -> str:
    """Le modèle écrit en Markdown : on garde le gras et l'italique, le reste en texte brut."""
    text = escape(text[:limit], quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text, flags=re.S)
    # Jamais par-dessus une balise : « **a *b** c* » donnerait un HTML que Telegram refuse, donc pas de réponse du tout
    return re.sub(r"(?<![\w*])\*(?!\s)([^<>\n]+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", text)


async def ask(messages: list[dict], scene: str) -> str:
    """`messages` : la conversation [{"role": "user"|"assistant", "content": ...}]. `scene` : qui parle, et où en est le groupe."""
    return await complete([{"role": "system", "content": PERSONA}, {"role": "system", "content": scene}, *messages], 700, CHAT_MODELS, temperature=0.6)


def _for_judge(model: str) -> bool:
    """Ce qu'il reste à ce modèle est pour le videur. Le quota se recharge tout seul : on revérifie au bout d'une heure."""
    left, at = _left.get(model, (JUDGE_SHARE + 1, 0))
    return model in JUDGE_MODELS and left <= JUDGE_SHARE and time.monotonic() - at < 3600


async def complete(messages: list[dict], max_tokens: int, models: tuple[str, ...] = WRITE_MODELS, **options) -> str:
    global _session
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise AIError("pas de clé")
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            connector=aiohttp.TCPConnector(ssl=ssl.create_default_context(cafile=certifi.where())),
        )
    async with _slots:
        last_error = None
        for model in models:
            if models is not JUDGE_MODELS and _for_judge(model):
                continue
            payload = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0.8, **options}
            if model == QWEN:
                payload["reasoning_effort"] = "none"
            elif model.startswith("openai/gpt-oss"):
                payload.setdefault("reasoning_effort", "low")  # il réfléchit toujours, et ça compte dans max_tokens
            try:
                async with _session.post(API, headers={"Authorization": f"Bearer {key}"}, json=payload) as response:
                    data = await response.json(content_type=None)
                _left[model] = (int(response.headers.get("x-ratelimit-remaining-requests", 100)), time.monotonic())
                if response.status == 200 and data.get("choices"):
                    content = (data["choices"][0]["message"].get("content") or "").strip()
                    if content:
                        return _safe(content)
                last_error = (data.get("error") or {}).get("message", f"HTTP {response.status}")
            except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
                last_error = str(exc) or type(exc).__name__
            log.warning("IA %s indisponible : %s", model, last_error)
        raise AIError(last_error or "pas de réponse")


def _safe(text: str) -> str:
    """Un membre peut glisser un lien ou un @ dans ce que l'IA lit : elle ne doit pas le publier à sa place. Ni un emoji qui n'est pas à nous."""
    # Le lien, mais pas le guillemet ni l'accolade collés derrière : la réponse est parfois du JSON
    text = LINK_RE.sub(lambda link: "[lien retiré]" + re.sub(r'^[^"}\]]+', "", link.group(0)), text)
    return only_ours(re.sub(r"@(?=\w)", "", text)).strip()


async def close() -> None:
    if _session and not _session.closed:
        await _session.close()
