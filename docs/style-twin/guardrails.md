# Style-twin guardrails

**Status: skeleton, on SkilLabV1.** These rules apply to every step of the pipeline.

## 1. Capture consent record

- **Explicit opt-in per source.** Nothing is captured by default. Each source (shared Router conversations,
  hub skills, test runs, selected local repositories, supporting tools) must be opted in separately.
- **What is recorded:** source id, scope (which items or folders inside the source), purpose, consent id,
  when it was granted and when it was revoked. Implemented in `styletwin/capture/consent.py`.
- **Scope.** An opt-in can be limited to selected items; only those items are read.
- **Revocation.** `python -m styletwin revoke <source>` marks the record revoked, and later captures skip that
  source. Deleting signals already captured under a revoked consent is a TODO in the skeleton.
- **Stored locally** in `~/.skillab/styletwin/consent.json` (or `$SKILLAB_STYLETWIN_HOME`). Never synced or uploaded.
- Granting and revoking consent are written to the existing audit log.

## 2. Profile boundary rules

- **Style only.** The profile stores style traits (naming, comments, commit voice, error handling,
  abstractions, formatting, test style, prompting), never the content of your work.
- **No secrets or credentials.** Tokens, keys, passwords and connection strings are dropped. Redaction reuses
  the existing audit-log redaction (`auditlog.redact` in the Router / the audit-log Sentinel skill).
- **No personal data.** Names, emails, phone numbers and other personal details are not kept as traits.
- **No verbatim copying of private content.** Signals keep short derived labels with provenance
  (source id and item ref), not quotes of the source text.
- **Local unless exported.** The profile stays on this machine unless you explicitly export it.
- **No impersonating other people.** The style-twin models only your own style, from sources you chose. It is
  not used to imitate, speak as, or pass as another person.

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
| Profile generated | `style_twin_profile_generated` |
| User confirmed or edited | `style_twin_reviewed` |
| Package requested | `style_twin_package_requested` |

Events are recorded with ids, counts and outcomes only, never captured content.

## 5. Packaging

The custom package flow writes a **local draft** only. It does not publish, open pull requests or import
anything into SkilLab-SKILLS. Real packaging and release are paused until the owner says otherwise.
