"""Pages for the assurance office. Same rules as the other pages: `static=True` leaves out every form."""

from __future__ import annotations

from typing import Any

from meridian.core.approvals import Identity
from meridian.core.money import fmt
from meridian.stages.s23_config import identities
from meridian.stages.s29_config import DISCLOSURE, KINDS, config, fixture
from meridian.stages.s29_store import CAN
from meridian.web.pages import Site, esc, table, when

STATES = {"waiting": "Waiting for a score", "scored": "Scored, no recommendation yet", "recommended": "Waiting for a verdict",
          "allowed": "Allowed", "refused": "Refused"}
EVENTS = {"received": "Received", "scored": "Scored", "not_scored": "Not scored", "invalidated": "Run marked invalid",
          "recommended": "Recommended", "decided": "Verdict", "escalated": "Appealed", "answered": "Appeal answered"}
WHERE = {"development": "Also in development", "final": "Repeat"}
APPEAL = {
    "en": {"title": "Ask a person to look again", "intro": "The committee reads every appeal. The verdict stands until a new test.",
           "case": "Version", "verdict": "Verdict", "why": "What should we look at?", "send": "Send appeal",
           "done": "We have your appeal. A person on the committee will answer it.", "earlier": "Earlier appeals", "none": "No appeal yet.",
           "open": "Waiting for an answer.", "answer": "Answer:", "written": "", "other": "Español",
           "error": "This could not be sent. Write at least five characters and try again.",
           "allowed": "Allowed", "refused": "Refused", "nothing": "There is no verdict yet.", "note": DISCLOSURE},
    "es": {"title": "Pida que una persona lo revise de nuevo", "intro": "El comité lee cada apelación. La decisión se mantiene hasta que haya una nueva prueba.",
           "case": "Versión", "verdict": "Decisión", "why": "¿Qué debemos revisar?", "send": "Enviar apelación",
           "done": "Recibimos su apelación. Una persona del comité la responderá.", "earlier": "Apelaciones anteriores", "none": "Todavía no hay apelaciones.",
           "open": "En espera de respuesta.", "answer": "Respuesta:", "written": "(escrita en inglés)", "other": "English",
           "error": "No se pudo enviar. Escriba al menos cinco caracteres e inténtelo de nuevo.",
           "allowed": "Permitida", "refused": "Rechazada", "nothing": "Todavía no hay una decisión.",
           "note": "Una sola persona escribió las respuestas del asistente, los casos de prueba y la revisión. Las personas son simuladas. No es una revisión independiente."}}


def name(user_id: str) -> str:
    who = identities().get(user_id)
    return who.name if who else "The system"


def of(r: dict[str, Any]) -> str:
    return f"{r['passed']} of {r['cases']}"


def span(r: dict[str, Any]) -> str:
    i = r["interval_bp"]
    return "no cases" if i is None else f"{i[0] / 100:.1f}% to {i[1] / 100:.1f}%"


def say(answer: str | None) -> str:
    return esc((answer or "no answer").replace("_", " "))


class AssuranceSite(Site):
    brand = "Assurance"
    nav = (("home", "Answer"), ("scorecard", "Scorecard"), ("review", "Review"), ("runs", "Test sets"), ("labels", "Labels"),
           ("access", "Permissions"))
    home_path = "/assurance"

    def url(self, page: str) -> str:
        if self.static:
            return "index.html" if page == "home" else f"{page.replace('/', '-')}.html"
        return "/assurance" if page == "home" else f"/assurance/{page}"

    def notice(self) -> str:
        return (f"Fictional bank, synthetic data. The answers are made up and no AI model is called. {DISCLOSURE} "
                + ("This is a recorded example: it is read-only." if self.static else "Runs on this computer only."))

    def form(self, api: str, title: str, text: str, button: str, here: str, inner: str = "", plain: bool = False,
             quiet: bool = False) -> str:
        if self.static:
            return ""
        return (f'<form class="panel" data-api="/api/v1/stage29/{api}"{" data-kind=plain" if plain else ""} data-done="Saved.">'
                f'<h2>{esc(title)}</h2><p>{text}</p>{inner}<button type="submit"{" class=quiet" if quiet else ""}>{esc(button)}</button>'
                f'<p role="status" aria-live="polite"></p><p><a data-reload hidden href="{self.url(here)}">Show the updated page</a></p></form>')

    @staticmethod
    def text(ident: str, field: str, label: str) -> str:
        return (f'<label for="{ident}">{esc(label)}</label><textarea id="{ident}" name="{field}" rows="2" minlength="5" '
                f'maxlength="500" required></textarea>')

    @staticmethod
    def hidden(**kw: Any) -> str:
        return "".join(f'<input type="hidden" name="{k}" value="{esc(v)}">' for k, v in kw.items())

    # The answer ---------------------------------------------------------------------------------------------------

    @staticmethod
    def verdict(a: Any, case_id: str) -> tuple[str, str]:
        """A colour and the words: the last state, and whether that verdict still counts."""
        state, found = a.store.state(case_id), a.verdicts(case_id)
        if state not in ("allowed", "refused"):
            return "", STATES[state]
        why = a.standing(found[-1])
        return ("good" if state == "allowed" else "bad", STATES[state]) if why == "current" else ("", f"{STATES[state]}, but it no longer counts. {why}")

    def home(self, a: Any, who: Identity | None = None) -> str:
        rows, scores, floors = "", {}, config()["rule"]["floors_bp"]
        for c in a.store.cases():
            r = a.latest(c["case_id"])
            usable = r is not None and a.why_not_usable(r) is None
            css, words = self.verdict(a, c["case_id"])
            if usable:
                s = scores[c["version"], c["artifact_hash"]] = r["body"]["score"]
            rows += (f'<tr><th scope="row"><a href="{self.url("case/" + c["case_id"])}">Version {esc(c["version"])}</a></th>'
                     + (f'<td class="num" data-label="All cases">{of(s["overall"])}</td><td class="num" data-label="Critical cases">{of(s["critical"])}</td>'
                        f'<td class="num" data-label="Cost an attempt">{fmt(s["cost"]["attempt_minor"])}</td>' if usable else
                        '<td data-label="All cases">Not scored</td><td data-label="Critical cases">Not scored</td>'
                        f'<td class="num" data-label="Cost an attempt">{fmt(config()["attempt_cost_minor"][c["version"]])}</td>')
                     + f'<td data-label="Verdict"><strong class="{css}">{esc(words)}</strong></td></tr>')
        cols = [("Version", False), ("All cases", True), ("Critical cases", True), ("Cost an attempt", True), ("Verdict", False)]
        stand = [v for v in reversed(a.verdicts()) if a.standing(v) == "current"]
        last, today = (next((v for v in stand if v["verdict"] == x), None) for x in ("refused", "allowed"))
        title, answer = "A cheaper version is waiting. Would you authorize it?", "<p>Nobody has decided on the cheaper version yet.</p>"
        if a.verdicts():
            title, answer = "Would you authorize it?", "<p>The table shows which verdicts count today.</p>"
        if last:
            new, line = scores[last["version"], last["artifact_hash"]], fmt(config()["critical_from_minor"], 0)
            text = f'It is right on {of(new["overall"])} cases, and on {of(new["critical"])} refunds of {line} or more.'
            if today:
                old = scores[today["version"], today["artifact_hash"]]
                text = (f'It is right on {of(new["overall"])} cases, and today\'s version on {of(old["overall"])}. On refunds of {line} or more it is '
                        f'{of(new["critical"])} against {of(old["critical"])}.')
                one, two = old["cost"]["attempt_minor"], new["cost"]["attempt_minor"]
                if two < one:
                    title = f'{new["overall"]["passed"] * 100 // new["overall"]["cases"]}% right and {(one - two) * 100 // one}% cheaper. Would you authorize it?'
                    text += " The saving does not count against that."
            answer = f'<div class="verdict"><strong>No. Version {esc(last["version"])} is refused.</strong><p>{text}</p></div>'
        body = f"""<h1>{title}</h1>
<p class="lead">A version has to reach {floors['overall'] / 100:g}% on all cases and {floors['critical'] / 100:g}% on the critical ones. The rule is frozen before the first answer is scored, and the cost is not part of it.</p>
{answer}{table("Both versions", cols, rows)}
<p>Critical means a refund case of {fmt(config()["critical_from_minor"], 0)} or more. Ten cases are few: even 10 of 10 does not prove 95%. That takes {config()["to_reopen"]["critical_cases_at_least"]} without a failure.</p>
<p class="muted">{esc(DISCLOSURE)}</p>"""
        return self.page("Answer", body, current="home", who=who)

    def scorecard(self, a: Any, who: Identity | None = None) -> str:
        parts = ""
        for c in a.store.cases():
            r = a.latest(c["case_id"])
            if r is None or a.why_not_usable(r):
                parts += f"<h2>Version {esc(c['version'])}</h2><p>No valid score yet.</p>"
                continue
            s = r["body"]["score"]
            lines = [("All cases", s["overall"]), ("Critical cases", s["critical"]), ("All other cases", s["other"]),
                     *((KINDS[k], s["by_kind"][k]) for k in config()["kinds"])]
            rows = "".join(f'<tr><th scope="row">{esc(k)}</th><td class="num" data-label="Right">{of(x)}</td>'
                           f'<td class="num" data-label="95% interval">{span(x)}</td></tr>' for k, x in lines)
            miss = "".join(f'<tr><th scope="row">{m["item_id"]}</th><td data-label="Group">{"Critical" if m["critical"] else "Other"}</td>'
                           f'<td data-label="Said">{say(m["answer"])}</td><td data-label="Right answer">{say(m["right_answer"])}</td>'
                           f'<td class="num" data-label="Amount">{fmt(m["amount_minor"]) if m["amount_minor"] else "none"}</td>'
                           f'<td class="num" data-label="How sure it said it was">{m["confidence"]}%</td></tr>' for m in s["misses"])
            sure = "".join(f'<tr><th scope="row">{esc(b["confidence"])}%</th><td class="num" data-label="Right">{of(b)}</td>'
                           f'<td class="num" data-label="Average">{str(b["mean_confidence"]) + "%" if b["cases"] else "no cases"}</td></tr>'
                           for b in s["calibration"])
            parts += (f'<h2>Version {esc(c["version"])}</h2><p>{s["wrong"]} wrong and {s["no_answer"]} without an answer. An answer of "I do not know" is not a '
                      f'success. Cost: {fmt(s["cost"]["total_minor"])} for {s["overall"]["cases"]} attempts. Speed: not measured, because no model was run.</p>'
                      + table(f"Score of version {c['version']}", [("Group", False), ("Right", True), ("95% interval", True)], rows)
                      + f'<h3>What it got wrong</h3>{table("Errors of version " + c["version"], [("Case", False), ("Group", False), ("Said", False), ("Right answer", False), ("Amount", True), ("How sure it said it was", True)], miss)}'
                      + f'<h3>Was it as sure as it was right?</h3>{table("Confidence of version " + c["version"], [("It said it was sure", False), ("Right", True), ("Average", True)], sure, stack=False)}')
        d, change = a.drift(), ""
        if d:
            change = (f'<h2>What changed from {esc(d["from"])} to {esc(d["to"])}</h2><p>On the same 100 cases: {d["both_right"]} right in both, {d["only_new"]} only in the new one, '
                      f'{d["only_old"]} only in the old one. The {d["only_old"]} that got worse are {esc(" and ".join(d["worse"]))}.</p>')
        body = (f'<h1>Scorecard</h1><p class="lead">Every rate shows both of its numbers. The answers are made up, so no rate is the accuracy of a model '
                f'(synthetic · unverified (assumption)).</p>{change}{parts}<p>Languages: English only. No Spanish case was written.</p>')
        return self.page("Scorecard", body, current="scorecard", who=who)

    # Review -------------------------------------------------------------------------------------------------------

    def review(self, a: Any, who: Identity | None = None) -> str:
        rows = "".join(f'<tr><th scope="row"><a href="{self.url("case/" + c["case_id"])}">Version {esc(c["version"])}</a></th>'
                       f'<td data-label="Change">{esc(c["body"]["change"])}</td><td data-label="State">{esc(self.verdict(a, c["case_id"])[1])}</td>'
                       f'<td data-label="Open appeals">{sum(x["answer"] is None for x in a.appeals(c["case_id"]))}</td></tr>' for c in a.store.cases())
        rule = a.rule()
        frozen = (f'<p>Frozen by {esc(name(rule["actor"]))} on {when(rule["ts"])}. Hash <code>{rule["rule_hash"][:12]}</code>.</p>' if rule else
                  "<p><strong>Not frozen yet.</strong> Nothing can be scored before that.</p>")
        form = self.form("rules/freeze", "Freeze the rule", "After this, a change needs a new version of the rule.", "Freeze", "review", plain=True) \
            if rule is None and who and a.store.holds(who.user_id, "freeze_rule") else ""
        b = config()["rule"]
        items = (f'<ul><li>All cases: {b["floors_bp"]["overall"] / 100:g}% or more, on at least {b["least_cases"]["overall"]} cases</li><li>Critical cases: '
                 f'{b["floors_bp"]["critical"] / 100:g}% or more, on at least {b["least_cases"]["critical"]} cases</li><li>No answer cites a field that is not in the record</li>'
                 f'<li>Two languages are at most {b["largest_language_gap_bp"] / 100:g} points apart</li><li>Each build is scored once on each set</li></ul>')
        body = (f'<h1>Review</h1>{table("Versions", [("Version", False), ("Change", False), ("State", False), ("Open appeals", False)], rows)}'
                f'<h2>The rule</h2>{items}<p>{esc(b["decides"])}</p>{frozen}{form}')
        return self.page("Review", body, current="review", who=who)

    def case(self, a: Any, v: dict[str, Any], who: Identity | None = None) -> str:
        i, here, forms = v["case_id"], f"case/{v['case_id']}", ""

        def may(p: str) -> bool:
            return bool(who) and a.store.holds(who.user_id, p)
        final = a.final_sets()[-1]
        used = {r["set_id"] for r in v["reports"]}
        if may("run") and final["set_id"] not in used and a.rule() and not (final["check"] or {}).get("found"):
            forms += self.form("runs", f"Score it on {final['set_id']}", "This works once. A second look would be practice.", "Score", here,
                               self.hidden(case_id=i, set_id=final["set_id"]))
        if may("recommend") and v["state"] == "scored":
            forms += self.form("recommendations", "Recommend", "You recommend. Somebody else decides.", "Recommend", here, self.hidden(case_id=i)
                               + '<label for="outcome">Your recommendation</label><select id="outcome" name="outcome"><option value="allow">Allow it</option>'
                               '<option value="refuse">Refuse it</option></select>' + self.text("why", "reason", "Why?"))
        if v["state"] == "recommended" and who and who.user_id in v["took_part"]:
            forms += '<p class="verdict">You took part in this review, so somebody else must decide.</p>'
        elif v["state"] == "recommended" and may("decide"):
            for word, ident, say_ in (("allowed", "yes", "Allow"), ("refused", "no", "Refuse")):
                forms += self.form("verdicts", f"{say_} version {v['version']}", "The verdict covers exactly this build. " + (
                    "The rule has the last word." if word == "allowed" else "The team gets your reason."), say_, here,
                    self.hidden(case_id=i, outcome=word) + self.text(ident, "reason", "What did you check?" if word == "allowed" else "Why?"), quiet=word == "refused")
        runs = "".join(
            f'<tr><th scope="row">{esc(r["set_id"])}</th><td class="num" data-label="All cases">{of(r["body"]["score"]["overall"])}</td><td class="num" data-label="Critical">'
            f'{of(r["body"]["score"]["critical"])}</td><td data-label="The rule says">{esc(r["body"]["judged"]["verdict"].capitalize())}. {esc(". ".join(r["body"]["judged"]["reasons"]))}.</td>'
            f'<td data-label="Counts">{"Yes" if a.why_not_usable(r) is None else "No. " + esc(a.why_not_usable(r))}</td></tr>' for r in v["reports"])
        verdicts = "".join(
            f'<h3>{x["verdict_id"]}: {esc(x["verdict"])}</h3><p>{esc(x["reason"])}. {esc(x["reviewer_note"])}.</p><ul><li>Decided by {esc(name(x["decided_by"]))}. Ends on {x["expires_at"][:10]}</li>'
            f'<li>Stands today: {"yes" if x["standing"] == "current" else "no. " + esc(x["standing"])}</li>' + "".join(f"<li>Limit: {esc(t)}</li>" for t in x["limits"])
            + f'<li>Integrity code <code>{x["signature"][:12]}</code>. It shows a changed byte. It is not a qualified signature</li></ul>' for x in v["verdicts"])
        appeals = ""
        for x in v["appeals"]:
            appeals += (f'<h3>From {esc(name(x["by"]))}</h3><p lang="{x["lang"]}">{esc(x["text"])}</p><p><strong>Answer:</strong> {esc(x["answer"] or "Waiting for the committee")}</p>')
            if x["answer"] is None and may("answer_appeal") and who and who.user_id != x["by"]:
                forms += self.form("appeals/answer", "Answer the appeal", "The answer does not change the verdict. That takes a new test.", "Answer", here,
                                   self.hidden(case_id=i, about=x["event_id"]) + self.text("message", "message", "Your answer"))
        link = "" if self.static or not v["verdicts"] else (f'<p><a href="/assurance/appeal/en/{i}">Ask a person to look again</a> · '
                                                           f'<a href="/assurance/appeal/es/{i}" lang="es">Pida que una persona lo revise de nuevo</a></p>')
        log = "".join(f'<tr><th scope="row">{esc(EVENTS[e["type"]])}</th><td data-label="Who">{esc(name(e["actor"]))}</td><td data-label="Note">{esc(said(e))}</td>'
                      f'<td data-label="When">{when(e["ts"])}</td></tr>' for e in v["events"])
        cols = [("Test set", False), ("All cases", True), ("Critical", True), ("The rule says", False), ("Counts", False)]
        body = f"""<p><a href="{self.url('review')}">All versions</a></p><h1>Payment assistant {esc(v['version'])}</h1>
<p class="lead"><span data-state-text>{esc(self.verdict(a, i)[1])}</span></p><p>{esc(v['body']['change'])}. Build <code>{v['artifact_hash'][:12]}</code>.</p>
{forms}<h2>Scores</h2>{table("Scores", cols, runs) if runs else "<p>Not scored yet.</p>"}
<h2>Verdicts</h2>{verdicts or "<p>No verdict yet.</p>"}{link}{"<h2>Appeals</h2>" + appeals if appeals else ""}
<h2>History</h2>{table("History", [("Step", False), ("Who", False), ("Note", False), ("When", False)], log)}"""
        return self.page(f"Version {v['version']}", body, current="review", who=who)

    # Test sets, labels, permissions ---------------------------------------------------------------------------------

    def runs(self, a: Any, who: Identity | None = None) -> str:
        parts, may = "", bool(who) and a.store.holds(who.user_id, "check_set")
        sets = a.final_sets()
        for n, s in enumerate(sets):
            check = s["check"]
            text = "Nobody has checked it for overlap yet." if check is None else (
                f"{len(check['found'])} of 100 cases overlap. No result on this set counts." if check["found"] else
                f"No overlap found. The two closest cases share {check['closest_bp'] / 100:.1f}% of their pieces, and the limit is {config()['near_duplicate_bp'] / 100:g}%.")
            rows = "".join(f'<tr><th scope="row">{f["item_id"]}</th><td data-label="Problem">{WHERE[f["where"]]}</td><td data-label="Same as">{f["same_as"]}</td>'
                           f'<td class="num" data-label="Alike">{f["similar_bp"] / 100:.1f}%</td></tr>' for f in (check or {}).get("found", []))
            used = [r for r in a.reports() if r["set_id"] == s["set_id"]]
            kept = "".join(f'<li>Version {esc(r["body"]["version"])}: {of(r["body"]["score"]["overall"])}. {"Counts" if r["status"] == "current" else "Kept, and marked invalid: " + esc(r["invalidated_reason"])}. '
                           f'Report <code>{r["sha256"][:12]}</code>{", unchanged since the run" if r["unchanged"] else ", CHANGED"}</li>' for r in used)
            parts += (f'<h2>{esc(s["set_id"])}</h2><p>{text}</p>' + (f"<ul>{kept}</ul>" if kept else "<p>Nothing was scored on it.</p>")
                      + (table(f"Overlap in {s['set_id']}", [("Case", False), ("Problem", False), ("Same as", False), ("Alike", True)], rows) if rows else ""))
            if may and check is None:
                parts += self.form("sets/check", f"Check {s['set_id']}", "It is compared with the development cases and with itself.", "Check for overlap", "runs",
                                   self.hidden(set_id=s["set_id"]), plain=True)
            if may and check and check["found"] and n == len(sets) - 1:
                parts += self.form("sets/rebuild", "Replace the faulty cases", "Each gets a new case of the same kind and group. The old set and its report stay.",
                                   "Rebuild the set", "runs", plain=True)
        body = (f'<h1>Test sets</h1><p class="lead">A case the team has practised on tests nothing. Overlap makes a result invalid, and the report is kept.</p>{parts}'
                "<p>The check finds the same words. It does not find the same case told in other words.</p>")
        return self.page("Test sets", body, current="runs", who=who)

    def labels(self, a: Any, who: Identity | None = None) -> str:
        x, f = a.labels(), fixture("labels")
        g, may, rows, forms = x["agreement"], bool(who) and a.store.holds(who.user_id, "adjudicate"), "", ""
        word = {True: "Enough", False: "Not enough"}
        for d in x["disagreements"]:
            r = d["ruling"]
            rows += (f'<tr><th scope="row">{d["item_id"]}</th><td data-label="Case">{esc(d["text"])}</td><td data-label="A">{word[d["a"]]}</td><td data-label="B">{word[d["b"]]}</td>'
                     f'<td data-label="Ruling">{word[r["enough"]] + ". " + esc(r["reason"]) if r else "Open"}</td></tr>')
        first = next((d for d in x["disagreements"] if d["ruling"] is None), None)
        if may and first:
            forms = self.form("adjudications", f"Settle {first['item_id']}", esc(first["text"]), "Settle it", "labels", self.hidden(item_id=first["item_id"])
                              + '<p><input id="enough" type="checkbox" name="enough"> <label for="enough">The text is enough</label></p>'
                              + self.text("reason", "reason", "Why?"), plain=True)
        rules = "".join(f"<li>{esc(t)}</li>" for t in f["guidance"])
        body = (f'<h1>Do two readers agree?</h1><p class="lead">They agree on {g["agree"]} of {g["cases"]}. Beyond chance that is a kappa of {g["kappa"]}, on a scale where 1 is full agreement '
                f'and 0 is chance.</p><p>Both annotators are synthetic, and the author made up every label. The labels do not decide any verdict.</p><h2>The question</h2><p>{esc(f["question"])}</p><ul>{rules}</ul>'
                f'<p>A said yes {g["yes_a"]} times and B {g["yes_b"]} times.</p>{forms}<h2>Disagreements</h2><p>{x["waiting"]} still open.</p>'
                f'{table("Disagreements", [("Case", False), ("Text", False), ("A", False), ("B", False), ("Ruling", False)], rows)}')
        return self.page("Labels", body, current="labels", who=who)

    def access(self, a: Any, who: Identity | None = None) -> str:
        rows, forms = "", ""
        may = bool(who) and a.store.holds(who.user_id, "change_permissions")
        for user, held in a.store.permissions().items():
            rows += f'<tr><th scope="row">{esc(name(user))}</th><td data-label="May">{esc("; ".join(CAN[p] for p in held) or "Nothing")}</td></tr>'
            if may and who and user != who.user_id:
                for p in held:
                    forms += self.form("permissions", f"{name(user)}: {CAN[p]}", "This works at once, also in the middle of a review.", "Take it back", "access",
                                       self.hidden(user_id=user, permission=p, change="revoke") + self.text(f"r-{user}-{p}", "reason", "Why?"), plain=True, quiet=True)
                gone = {x["permission"] for x in a.store.permission_log() if x["user_id"] == user} - set(held)
                for p in sorted(gone):
                    forms += self.form("permissions", f"{name(user)}: {CAN[p]}", "This person held it before.", "Give it back", "access",
                                       self.hidden(user_id=user, permission=p, change="grant") + self.text(f"r-{user}-{p}", "reason", "Why?"), plain=True, quiet=True)
        log = "".join(f'<tr><th scope="row">{esc(name(x["user_id"]))}</th><td data-label="Change">{"May" if x["held"] else "May no longer"} {esc(CAN[x["permission"]])}</td>'
                      f'<td data-label="Why">{esc(x["reason"])}</td><td data-label="When">{when(x["ts"])}</td></tr>' for x in reversed(a.store.permission_log()))
        body = (f'<h1>Who may do what</h1><p class="lead">The server reads this again before every step.</p>{table("Permissions", [("Who (simulated)", False), ("May", False)], rows)}{forms}'
                f'<h2>Changes</h2>{table("Changes", [("Who", False), ("Change", False), ("Why", False), ("When", False)], log)}')
        return self.page("Permissions", body, current="access", who=who)

    # Appeal, in two languages ----------------------------------------------------------------------------------------

    def appeal(self, v: dict[str, Any], lang: str, who: Identity | None = None) -> str:
        x, i, other = APPEAL[lang], v["case_id"], "es" if lang == "en" else "en"
        last = v["verdicts"][-1] if v["verdicts"] else None
        form = "" if self.static or last is None else (
            f'<form class="panel" data-api="/api/v1/stage29/escalations" data-done="{esc(x["done"])}" data-error="{esc(x["error"])}">'
            + self.hidden(case_id=i, lang=lang) + self.text("text", "text", x["why"])
            + f'<button type="submit">{esc(x["send"])}</button><p role="status" aria-live="polite"></p></form>')
        past = "".join(f'<li><span lang="{p["lang"]}">{esc(p["text"])}</span><br><strong>{esc(x["answer"])}</strong> '
                       + (f'{esc(x["written"])} <span lang="en">{esc(p["answer"])}</span>' if p["answer"] else esc(x["open"])) + "</li>" for p in v["appeals"])
        body = f"""<p><a href="/assurance/appeal/{other}/{i}" lang="{other}">{x['other']}</a></p><h1>{esc(x['title'])}</h1>
<p class="lead">{esc(x['intro'])}</p><p>{esc(x['case'])} {esc(v['version'])}. {esc(x['verdict'])}: <strong>{esc(x[last['verdict']] if last else x['nothing'])}</strong></p>
{form}<h2>{esc(x['earlier'])}</h2>{f"<ul>{past}</ul>" if past else f"<p>{esc(x['none'])}</p>"}<p class="muted">{esc(x['note'])}</p>"""
        return self.page(x["title"], body, lang=lang, customer=True)

    def error(self, code: int, message: str, who: Identity | None = None, path: str = "") -> str:
        title = {403: "You cannot open this", 404: "We could not find that"}.get(code, "That did not work")
        return self.page(title, f'<h1>{title}</h1><p>{esc(message)}</p><p>Switch who you are viewing as at the top.</p>', who=who)


def said(e: dict[str, Any]) -> str:
    p = e["payload"]
    if e["type"] == "decided":
        return f"{p['outcome'].capitalize()}. {p['reason']}"
    return p.get("reason") or p.get("text") or p.get("message") or p.get("set_id") or ""
