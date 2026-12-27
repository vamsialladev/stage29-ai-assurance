# API contract

Version 1. The server is [`meridian/web/server.py`](../meridian/web/server.py). It listens on `127.0.0.1` only, and all data is synthetic. Other projects
read the [export files](../exports/stage-29/), not this API. Money is in whole US cents, in fields that end in `_minor`. Rates are in basis points, in fields that end in `_bp`.

## Identity

Send `X-Meridian-User: <user id>`. Pages use a `persona` cookie instead. The IDs are in
[`config/identities.json`](../config/identities.json). They are simulated personas, **not authentication**.

## Stage 29, assurance

Addresses begin with `/api/v1/stage29`. Only people of the group office get in, and each step also needs a permission, which is read again every time. Reasons hold 5 to 500
characters. [`test_s29_pipeline.py`](../tests/integration/test_s29_pipeline.py) checks this part over HTTP.

| Route | Who, at the start | Body |
|---|---|---|
| `GET /cases`, `/cases/{id}`, `/runs/{id}`, `/permissions`, `/export` | group office | none |
| `POST /rules/freeze` | model risk officer | none. A changed rule needs a new version |
| `POST /sets/check` | audit lead | `set_id` |
| `POST /sets/rebuild` | audit lead | none. 409 if no case is faulty |
| `POST /runs` | engineering lead | `action_key`, `case_id`, `set_id`. 409 without a frozen rule, on a faulty set, or for a second try |
| `POST /recommendations` | engineering lead | `action_key`, `case_id`, `outcome` (`allow`, `refuse`), `reason` |
| `POST /verdicts` | model risk officer who took no part | `action_key`, `case_id`, `outcome` (`allowed`, `refused`), `reason`. 409 if the rule refuses the version |
| `POST /adjudications` | audit lead | `item_id`, `enough` (true or false), `reason` |
| `POST /escalations` | group office | `action_key`, `case_id`, `lang` (`en`, `es`), `text` |
| `POST /appeals/answer` | committee, except on their own appeal | `action_key`, `case_id`, `about`, `message` |
| `POST /permissions` | committee, never for themselves | `user_id`, `permission`, `change` (`grant`, `revoke`), `reason` |

Export: `exports/stage-29/`. Stage 22 reads `release_verdicts.json`. Stage 27 reads `quality_constraints.json`. Stage 30 reads `release_verdicts.json`. No stage reads `scorecards.json` yet.

## Answers and errors

Errors look like `{"error": {"code": "...", "message": "..."}}`.

| Status | Code | Meaning | What the caller should do |
|---|---|---|---|
| 200 | | read, or a repeat of a finished action | nothing |
| 201 | | a new action was recorded | keep the receipt |
| 400 | `invalid_request`, `invalid_scenario` | bad field, value or JSON | fix it, then send a new action key |
| 401 | `unknown_identity` | no known identity | send one |
| 403 | `not_allowed` | wrong role, tenant or customer, or not independent | another person must act |
| 403 | `not_local` | wrong host name or origin | use `localhost` |
| 404 | `not_found` | no such case, report or address | check the ID |
| 409 | `action_key_conflict` | the key was used for a different request | send a new key |
| 409 | `invalid_state` | the case is not in a state that allows this | read the case again |
| 500 | `server_error` | our fault. Nothing was saved | send the same key again |

`GET /api/v1/health` answers anyone on this computer with `status`, `version` and the number of cases. `POST /session` switches persona.
