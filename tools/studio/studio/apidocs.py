"""Written API docs laid over the OpenAPI that FastAPI builds from the routes (specs/056).

Like neb-creative-tool's lib/openapi/parts: one JSON file per group in apidocs/ (file name order = the app's menu
order) with each operation's summary, description, who may call it, and the "Claude work" / "paid" marks; apidocs/
intro.md opens the reference. Parameters and models still come from the code. tests/online/test_apidocs.py keeps the
files and the routes in step."""
import json
from pathlib import Path

DIR = Path(__file__).with_name("apidocs")
ACCESS = {
    "member": ("Anyone signed in (token or session); in online mode only their own data.", True),
    "owner": ("The studio owner only (role `admin`); a member gets 403.", True),
    "public": ("Public: no sign-in.", False),
    "link": ("No sign-in: the secret in the link is the key (one-time, 30 minutes).", False),
    "bridge": ("The desktop app's After Effects bridge only (loopback and its bridge key); not for agents.", False),
}
CLAUDE_NOTE = "\n\n**Starts Claude work.** Uses the studio's Claude plan time, no credit. Ask the user first."
PAID_NOTE = ("\n\n**Paid.** Uses a film or learn credit of the account. With an API token this needs *may spend* on "
             "the token (403 `spend_not_allowed` otherwise). Send an `Idempotency-Key` header so a retried request "
             "returns the first job instead of starting the work again.")
ERROR_SCHEMA = {
    "type": "object", "required": ["error"],
    "properties": {"error": {"type": "object", "required": ["code", "message"], "properties": {
        "code": {"type": "string", "description": "Machine code to branch on.", "example": "not_found"},
        "message": {"type": "string", "description": "Text for a person; may be Vietnamese."}}}},
}
IDEMPOTENCY = {"name": "Idempotency-Key", "in": "header", "required": False,
               "description": "Any unique text (≤ 100 characters). A retry with the same key and body returns the "
                              "first job for 24 hours; the same key with another body answers 409.",
               "schema": {"type": "string", "maxLength": 100}}


def _err(text: str) -> dict:
    return {"description": text, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}}


def parts() -> list:
    """[(file name, part)] in menu order; a file that does not parse is skipped (the test names it)."""
    out = []
    for f in sorted(DIR.glob("*.json")):
        try:
            out.append((f.name, json.loads(f.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            continue
    return out


def intro() -> str:
    f = DIR / "intro.md"
    return f.read_text(encoding="utf-8") if f.is_file() else ""


def apply(spec: dict) -> dict:
    """Lay the written docs over `spec` (changed in place and returned)."""
    paths = spec.setdefault("paths", {})
    spec.setdefault("info", {})["description"] = intro()
    comp = spec.setdefault("components", {})
    comp.setdefault("schemas", {})["Error"] = ERROR_SCHEMA
    comp["securitySchemes"] = {
        "token": {"type": "http", "scheme": "bearer", "bearerFormat": "fs_…",
                  "description": "API token from Your account › API tokens."},
        "session": {"type": "apiKey", "in": "cookie", "name": "studio_session",
                    "description": "Browser session from POST /api/v1/auth/login (write calls also need X-Studio: 1)."},
    }
    tags = []
    for _, part in parts():
        tag = part.get("tag") or {}
        if tag.get("name") and all(t["name"] != tag["name"] for t in tags):
            tags.append({"name": tag["name"], "description": tag.get("description", "")})
        for key, doc in (part.get("operations") or {}).items():
            method, _, path = key.partition(" ")
            op = paths.get(path, {}).get(method.lower())
            if op is None:
                continue
            op["tags"] = [tag.get("name", "Other")]
            if doc.get("summary"):
                op["summary"] = doc["summary"]
            who, signed = ACCESS.get(doc.get("access", ""), ("", True))
            text = doc.get("description", "") + (f"\n\n**Who can call it:** {who}" if who else "")
            op["security"] = [{"token": []}, {"session": []}] if signed else []
            if doc.get("claude"):
                text += CLAUDE_NOTE
            if doc.get("paid"):
                op["x-paid"] = True
                if not op.get("summary", "").startswith("[Paid]"):
                    op["summary"] = "[Paid] " + op.get("summary", "")
                text += PAID_NOTE
                params = op.setdefault("parameters", [])
                if not any(p.get("name") == "Idempotency-Key" for p in params):
                    params.append(dict(IDEMPOTENCY))
                op.setdefault("responses", {}).setdefault("403", _err("The token may not spend credits, or the "
                                                                      "account has none left."))
                op["responses"].setdefault("409", _err("The Idempotency-Key was used for a different request."))
            op["description"] = text
            if signed:
                op.setdefault("responses", {}).setdefault("401", _err("No valid token or session."))
    used = {t for item in paths.values() for op in item.values() for t in op.get("tags", [])}
    spec["tags"] = [t for t in tags if t["name"] in used]       # a group no served operation uses is not listed
    return spec


def page_html(openapi_url: str, title: str):
    """The readable reference: Swagger UI that keeps the pasted token, links each operation and filters groups."""
    from fastapi.openapi.docs import get_swagger_ui_html
    return get_swagger_ui_html(openapi_url=openapi_url, title=title, swagger_ui_parameters={
        "persistAuthorization": True, "deepLinking": True, "filter": True, "docExpansion": "none",
        "displayRequestDuration": True, "defaultModelsExpandDepth": 0})
