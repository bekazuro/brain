"""One line of text, safe to keep and to publish: no URL (and so no query
string), no address, nothing that looks like a key, and not too long.
bin/health scrubs the errors it quotes with it; hands/moltbook material
scrubs Teeny's receipts."""

from __future__ import annotations

import re

MAX_CHARS = 300

_URL = re.compile(r"\b[a-z][a-z0-9+.-]*://\S+", re.IGNORECASE)
#: A bare link with no scheme ("www.example.com/secret", "//example.com/x",
#: "discord.gg/abcdef", "example.com?x=1"): _URL takes a link with a scheme,
#: but a bare host left a scrubbed line verbatim, path and all. A bare host
#: must carry a path, query or fragment and end in a known suffix, so
#: "file.txt", "node.js" and "version 1.2.3" stay. A host may carry its
#: root dot ("example.com./secret", "example.com.:8080/x"): that dot is the
#: host's, taken only before a port, path, query or fragment, so a sentence
#: dot after a bare host ("www.example.com.") stays the sentence's, as do
#: sentence punctuation and closing brackets or quotes after the link.
_HOST_LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
_ROOT_DOT = r"(?:\.(?=:\d{1,5}|[/?#]))?"
_BARE_URL = re.compile(
    r"(?<![\w@./-])(?:"
    rf"www\.(?:{_HOST_LABEL}\.)+{_HOST_LABEL}{_ROOT_DOT}(?::\d{{1,5}})?(?:[/?#][^\s<>]*)?"
    rf"|//(?:{_HOST_LABEL}\.)+{_HOST_LABEL}{_ROOT_DOT}(?::\d{{1,5}})?(?:[/?#][^\s<>]*)?"
    rf"|(?:{_HOST_LABEL}\.)+(?:com|net|org|io|gg|me|co|xyz|app|dev|site|online|info|biz|tv|cc|ly|to|uk|de|fr|jp|au|ca|us){_ROOT_DOT}(?::\d{{1,5}})?[/?#][^\s<>]*"
    r")",
    re.IGNORECASE,
)


def _bare_url(match: re.Match[str]) -> str:
    text = match.group(0)
    kept = text.rstrip(".,!?;:)\]}'\"")
    return "[url]" + text[len(kept):]

_HOST = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b")
#: An email is an address too; chan/reads already took these out locally,
#: but every other scrub consumer (moltbook material, bin/health) left
#: them standing.
_EMAIL = re.compile(r"\b[\w.%+-]+@[\w.-]+\.[^\W\d_]{2,}\b")
#: An IPv6 literal: full form is eight hex groups; the compressed form
#: must hold "::" with hex on at least one side, so a clock time
#: (12:34:56) or a scope separator (std::vector) never matches.
_IPV6 = re.compile(r"\b(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}\b"
                   r"|\b(?:[0-9A-Fa-f]{1,4}:)*[0-9A-Fa-f]{1,4}::(?:[0-9A-Fa-f]{1,4}:)*[0-9A-Fa-f]{0,4}(?![0-9A-Za-z])"
                   r"|(?<![0-9A-Za-z_])::[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4})*\b")
#: An IPv6 literal that ends in a dotted quad (::ffff:192.0.2.1,
#: 2001:db8::192.0.2.1, or six groups then the quad). It goes first and
#: whole: left to _IPV6, the hex-looking first octet ("192") is taken as
#: the last group and the rest of the quad (".0.2.1") leaks.
_IPV6_QUAD = re.compile(r"(?<![0-9A-Za-z_:])(?:(?:[0-9A-Fa-f]{1,4}:){6}"
                        r"|(?:[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4})*)?::(?:[0-9A-Fa-f]{1,4}:)*)"
                        r"(?:\d{1,3}\.){3}\d{1,3}(?!\d|\.\d)")
_KEYISH = re.compile(r"\b(?:sk|pk|ghp|gho|github_pat|xox[a-z]?|AKIA)[-_A-Za-z0-9]{6,}|[A-Za-z0-9_-]{32,}")


def scrub(text: str, max_chars: int = MAX_CHARS) -> str:
    line = " ".join(str(text).split())
    line = _URL.sub("[url]", line)
    line = _EMAIL.sub("[address]", line)
    line = _BARE_URL.sub(_bare_url, line)
    line = _IPV6_QUAD.sub("[host]", line)
    line = _IPV6.sub("[host]", line)
    line = _HOST.sub("[host]", line)
    line = _KEYISH.sub("[redacted]", line)
    return line if len(line) <= max_chars else line[:max_chars].rstrip() + "..."
