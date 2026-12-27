"""Routes for the assurance office: `/api/v1/stage29/...` and the pages under `/assurance`. The rules live in the stage
files."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from meridian.core import exports
from meridian.core.approvals import Identity
from meridian.stages.s23_cases import InvalidRequest, NotFound
from meridian.stages.s29_assurance import LANGS, Assurance
from meridian.web.pages29 import AssuranceSite

if TYPE_CHECKING:
    from meridian.web.server import App

PREFIX = "/assurance"
SITE = AssuranceSite()
CASE = r"(CASE-\d{6})"


def attach(app: App) -> None:
    app.assurance = Assurance(app.db)


def site(app: App) -> AssuranceSite:
    return SITE


def fields(body: dict[str, Any], *need: str, extra: tuple[str, ...] = ()) -> dict[str, Any]:
    missing, unknown = [k for k in need if k not in body], sorted(set(body) - set(need) - set(extra))
    if missing or unknown:
        raise InvalidRequest("; ".join([f"missing {k}" for k in missing] + [f"unknown field {k}" for k in unknown]))
    for k, v in body.items():
        if not (type(v) is bool if k == "enough" else isinstance(v, str) and len(v) <= 600):
            raise InvalidRequest(f"{k} has the wrong type or is too long")
    return body


def write(a: Assurance, who: Identity, path: str, body: dict[str, Any]) -> dict[str, Any]:
    if path == "/rules/freeze":
        fields(body)
        return a.freeze_rule(who)
    if path == "/runs":
        return a.run(who, **fields(body, "action_key", "case_id", "set_id"))
    if path == "/sets/check":
        return a.check_set(who, **fields(body, "set_id"))
    if path == "/sets/rebuild":
        fields(body)
        return a.rebuild_set(who)
    if path == "/recommendations":
        return a.recommend(who, **fields(body, "action_key", "case_id", "outcome", "reason"))
    if path == "/verdicts":
        return a.decide(who, **fields(body, "action_key", "case_id", "outcome", "reason"))
    if path == "/permissions":
        f = fields(body, "user_id", "permission", "change", "reason")
        if f["change"] not in ("grant", "revoke"):
            raise InvalidRequest("change must be grant or revoke")
        return a.change_permission(who, f["user_id"], f["permission"], f["change"] == "grant", f["reason"])
    if path == "/adjudications":
        f = fields(body, "item_id", "reason", extra=("enough",))  # a form leaves an empty box out
        return a.adjudicate(who, f["item_id"], f.get("enough", False), f["reason"])
    if path == "/escalations":
        return a.escalate(who, **fields(body, "action_key", "case_id", "lang", "text"))
    if path == "/appeals/answer":
        return a.answer(who, **fields(body, "action_key", "case_id", "about", "message"))
    raise NotFound("no such address")


def api(app: App, method: str, path: str, query: dict[str, str], body: dict[str, Any], who: Identity) \
        -> tuple[int, dict[str, Any]]:
    a = app.assurance
    if method == "POST":
        with app.write_lock:
            out = write(a, who, path, body)
            return 200 if out.get("replayed") else 201, {"state": "saved", **out}
    a.store.come_in(who, "read")
    if path == "/cases":
        return 200, {"cases": [a.view(who, c["case_id"]) for c in a.store.cases()]}
    if m := re.fullmatch(f"/cases/{CASE}", path):
        return 200, a.view(who, m[1])
    if m := re.fullmatch(r"/runs/([\w.-]{1,80})", path):
        return 200, a.report(m[1])
    if path == "/permissions":
        return 200, {"permissions": a.store.permissions(), "changes": a.store.permission_log()}
    if path == "/export":
        got = exports.read(29)
        if got["problems"]:
            raise NotFound("The Stage 29 export is missing. Run `python -m meridian demo` first.")
        return 200, got["records"]
    raise NotFound("no such address")


def page(app: App, path: str, query: dict[str, str], who: Identity) -> str:
    a = app.assurance
    a.store.come_in(who)
    if not a.store.cases():
        raise NotFound("Nothing is waiting for a review. Run `python -m meridian demo` first.")
    if m := re.fullmatch(f"/assurance/case/{CASE}", path):
        return SITE.case(a, a.view(who, m[1]), who)
    if m := re.fullmatch(f"/assurance/appeal/({'|'.join(LANGS)})/{CASE}", path):
        return SITE.appeal(a.view(who, m[2]), m[1], who)
    name = {"/assurance": "home", "/assurance/scorecard": "scorecard", "/assurance/review": "review",
            "/assurance/runs": "runs", "/assurance/labels": "labels", "/assurance/access": "access"}.get(path)
    if name is None:
        raise NotFound("There is no page at this address.")
    return getattr(SITE, name)(a, who)
