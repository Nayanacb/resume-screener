"""Generic text-cleaning and tokenisation helpers (no heavy dependencies)."""
from __future__ import annotations

import re
import unicodedata

# Small English stop-word list (kept local so preprocessing never needs a download).
STOPWORDS = frozenset(
    """a about above after again against all am an and any are as at be because been before being below
    between both but by can could did do does doing down during each few for from further had has have having
    he her here hers herself him himself his how i if in into is it its itself just me more most my myself no
    nor not now of off on once only or other our ours ourselves out over own same she should so some such than
    that the their theirs them themselves then there these they this those through to too under until up very
    was we were what when where which while who whom why will with would you your yours yourself yourselves
    also etc via using use used within across must strong good great well ability able including include
    includes work working role candidate candidates looking join team company job responsibilities requirements
    preferred required years year experience plus""".split()
)

_BULLETS = re.compile(r"[•●▪■‣⁃∙·➢➔✓✔►▸]")
_URL = re.compile(r"https?://\S+|www\.\S+")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_MULTISPACE = re.compile(r"[ \t\f\v]+")
_TOKEN = re.compile(r"[a-z0-9][a-z0-9+#.\-/]*[a-z0-9+#]|[a-z0-9]")


def normalize_unicode(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = text.replace("–", "-").replace("—", "-").replace("’", "'").replace(" ", " ")
    return _BULLETS.sub("\n- ", text)


def clean_text(text: str, *, lowercase: bool = True, strip_contacts: bool = True) -> str:
    """Normalise whitespace/unicode, drop URLs & e-mails (noise for similarity)."""
    text = normalize_unicode(text)
    if strip_contacts:
        text = _URL.sub(" ", text)
        text = _EMAIL.sub(" ", text)
    text = _MULTISPACE.sub(" ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    text = text.strip()
    return text.lower() if lowercase else text


def tokenize(text: str, *, remove_stopwords: bool = True) -> list[str]:
    tokens = _TOKEN.findall(clean_text(text))
    if remove_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 1]
    return tokens


def preprocess_for_similarity(text: str) -> str:
    """Text representation used for TF-IDF: cleaned, tokenised, stop-words removed."""
    return " ".join(tokenize(text))


def is_meaningful(text: str | None, min_tokens: int = 3) -> bool:
    return bool(text) and len(tokenize(text)) >= min_tokens
