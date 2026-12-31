"""Sliding-window rate limits in SQLite (specs/007 FR-025)."""
from . import db, store
from .store import StudioError

# kind: (max hits, window seconds)
LIMITS = {
    "signup_ip": (5, 3600),
    "setup_ip": (10, 900),
    "login_email": (5, 900),         # failed sign-ins only (specs/090): check, then note or clear
    "login_ip": (5, 900),            # the Client's own address: the desktop gateway passes it on, uvicorn trusts this machine
    "job_account": (20, 3600),
}


def _refuse(first: float, window: float, now: float) -> StudioError:
    e = StudioError("rate_limited", "quá nhiều lần thử, hãy thử lại sau", 429)
    e.retry_after = max(1, int(first + window - now) + 1)
    e.extra = {"retry_after": e.retry_after}
    return e


def check(kind: str, key: str) -> None:
    """Raise 429 when the window is full, without counting this try."""
    (limit, window), now = LIMITS[kind], store.clock()
    with db.read() as con:
        rows = [r[0] for r in con.execute("SELECT at FROM ratelimit WHERE key = ? AND at > ? ORDER BY at",
                                          (f"{kind}:{(key or '').lower()}", now - window))]
    if len(rows) >= limit:
        raise _refuse(rows[-limit], window, now)


def note(kind: str, key: str) -> None:
    """Count one failure (refusing is up to `check`)."""
    k, now = f"{kind}:{(key or '').lower()}", store.clock()
    with db.tx() as con:
        con.execute("DELETE FROM ratelimit WHERE key = ? AND at <= ?", (k, now - LIMITS[kind][1]))
        con.execute("INSERT INTO ratelimit VALUES (?, ?)", (k, now))


def clear(kind: str, key: str = None) -> None:
    """Forget the hits of one key, or of every key of this kind."""
    with db.tx() as con:
        if key is None:
            con.execute("DELETE FROM ratelimit WHERE substr(key, 1, ?) = ?", (len(kind) + 1, kind + ":"))
        else:
            con.execute("DELETE FROM ratelimit WHERE key = ?", (f"{kind}:{key.lower()}",))


def hit(kind: str, key: str, limit: int = None, window: float = None) -> None:
    """Count one hit; raise 429 rate_limited (with retry_after) when the window is full.
    `limit` and `window` override LIMITS[kind] (an API token's own rate per minute, specs/009)."""
    d_limit, d_window = LIMITS.get(kind, (60, 60))
    limit, window = limit or d_limit, window or d_window
    k, now = f"{kind}:{(key or '').lower()}", store.clock()
    with db.tx() as con:
        con.execute("DELETE FROM ratelimit WHERE key = ? AND at <= ?", (k, now - window))
        rows = [r[0] for r in con.execute("SELECT at FROM ratelimit WHERE key = ? ORDER BY at", (k,))]
        if len(rows) >= limit:
            raise _refuse(rows[0], window, now)
        con.execute("INSERT INTO ratelimit VALUES (?, ?)", (k, now))
