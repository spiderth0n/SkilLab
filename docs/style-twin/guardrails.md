# Style-twin guardrails

**Status: on SkilLabV1.** These rules apply to every step of the pipeline.

## 1. Capture consent record

- **Explicit opt-in per source.** Nothing is captured by default. Each source (shared Router conversations,
  hub skills, test runs, selected local repositories, supporting tools) must be opted in separately.
- **What is recorded:** source id, scope (which items or folders inside the source), purpose, consent id,
  when it was granted and when it was revoked. Implemented in `styletwin/capture/consent.py`.
- **Scope, deny by default.** Real capture reads only the items listed in the consent scope, by id or path
  (see the sources table in [README.md](README.md)). An opt-in with no listed items reads nothing.
- **Consent required.** Without at least one active consent record, capture refuses (status `refused`, exit
  code 3) and contacts no source. A consent file can be passed with `--consent FILE`.
- **Shared only.** Sources and items not named in an active consent are never contacted or read. Real adapters
  do not enumerate sources; only listed items are known.
- **Revocation.** `python -m styletwin revoke <source>` marks the record revoked, and later captures skip that
  source, and deletes everything stored under that source's consent ids:
  - **cached signals**: each capture keeps a local copy of its derived signals, one file per consent id, in
    `<home>/signals/<consent_id>.json`;
  - **saved profiles**: profiles written with `modulate --out FILE` are registered in `<home>/artifacts.json`
    with the consent ids they were built from, and are deleted;
  - **Router review state**: the saved review state (`<home>/review.json` or `$SKILLAB_STYLETWIN_STATE`) is
    deleted if it holds a profile loaded from that consent. A running Router notices and falls back to the
    sample.
  Another consent's files are left alone. The purge is logged as `style_twin_consent_revoked` with
  `details.step = "purge"` and counts only. A new opt-in that replaces an earlier consent for the same source
  purges the replaced consent the same way. Files you copied elsewhere yourself are not tracked.
- **Stored locally** in `~/.skillab/styletwin/consent.json` (or `$SKILLAB_STYLETWIN_HOME`). Never synced or uploaded.
- Granting and revoking consent are written to the existing audit log.

## 2. Profile boundary rules

- **Style only.** The profile stores style traits (naming, comments, commit voice, error handling,
  abstractions, formatting, test style, prompting), never the content of your work.
- **No secrets or credentials.** Tokens, keys, passwords and connection strings are dropped. Redaction reuses
  the existing audit-log redaction (`auditlog.redact_text` in the Router), with an identical local copy when the
  Router is not importable. Captured text is redacted before signals are extracted.
- **No `.env` or secret files.** `.env*`, credential, secret, token and key files (`.pem`, `.key`, `id_rsa`, ...)
  are refused even if a consent lists them, and are skipped inside git commits.
- **No silent sample data.** If a source is unreachable, capture reports it under `unavailable` and continues
  with the remaining sources. Sample data is used only with `--sample` and in tests.
- **No personal data.** Names, emails, phone numbers and other personal details are not kept as traits.
- **No verbatim copying of private content.** Signals keep short derived labels with provenance
  (source id and item ref), not quotes of the source text.
- **Local unless exported.** The profile stays on this machine unless you explicitly export it.
- **No impersonating other people.** The style-twin models only your own style, from sources you chose. It is
  not used to imitate, speak as, or pass as another person.

- **Interview answers.** SkilLab-RAID asks for a yes before its first question and records consent as
  `raid-interview`. The answers stay in the interview; only labels and the person's own keywords reach the profile.
- **Into a VM only after review.** The Router puts a profile in a Firebox VM once you have reviewed it, and never
  with policy `off`.

## 3. Runtime policy options

Stored on the profile as `runtime_policy`:

| Policy | Meaning |
|---|---|
| `off` | The profile is kept but never applied. |
| `suggest-only` | **Default.** Style suggestions are shown; nothing changes without you asking. |
| `apply-with-confirm` | Style is applied to an output only after you confirm that output. |
| `auto-apply-in-scope` | Style is applied automatically, only inside the sources and skill types you approved. |

## 4. Existing audit log

Every key step is written to the **existing** local audit log (the audit-log Sentinel skill and the Router's
`auditlog.py`), not a new log. It is append-only, redacted, hash-chained and local, and
`SKILLAB_AUDIT_LOG=off` turns it off.

| Step | Event |
|---|---|
| Consent granted | `style_twin_consent_granted` |
| Consent revoked | `style_twin_consent_revoked` |
| Capture run (real or sample; refused, ok, partial or unavailable) | `style_twin_profile_generated` with `details.step = "capture"` |
| Profile generated | `style_twin_profile_generated` |
| Profile loaded into the Router dashboard | `style_twin_profile_generated` with `details.step = "dashboard_load"` |
| Stored data deleted on revoke | `style_twin_consent_revoked` with `details.step = "purge"` (counts only) |
| User confirmed or edited | `style_twin_reviewed` |
| Package requested | `style_twin_package_requested` |

Events are recorded with ids, counts and outcomes only, never captured content.

No new event type was added: each capture is logged as the existing `style_twin_profile_generated` event,
marked with `details.step = "capture"`, so the Router audit-log event list stays unchanged.

## 5. Packaging

The custom package flow writes a **local draft** only. It does not publish, open pull requests or import
anything into SkilLab-SKILLS. Real packaging and release are paused until the owner says otherwise.

Two checks run before a draft is written, in the Router and again in the hub, and neither can be switched off:

- **Balance** refuses a selection whose tier mix leans too far one way. Its limits can be changed.
- **P-Delay** needs a delay above 0 ms. Without one there is no draft.

A refused request is logged as `style_twin_package_requested` with the outcome `refused`.
