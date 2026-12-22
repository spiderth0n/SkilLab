"""Style-twin pipeline for SkilLab (skeleton, on the SkilLabV1 branch).

    capture (opt-in sources)  ->  modulator (Style Profile + Proficiency Vector)
        ->  Router dashboard step (review, confirm or edit)  ->  hub custom package (local draft skill)

Standard library only. Nothing is captured unless the user opts a source in, everything stays on this machine,
and every key step is written to the existing local audit log. See docs/style-twin/README.md.
"""

from __future__ import annotations

__version__ = "0.1.0-skeleton"
STATUS = "skeleton, on SkilLabV1"
PIPELINE_STEPS = ("capture", "modulate", "review", "package")


def next_options(step: str = "start") -> list[str]:
    """Conversational next options for whichever step the caller is on."""
    table = {
        "start": ["list sources you can opt in: python -m styletwin sources",
                  "read the guardrails: docs/style-twin/guardrails.md"],
        "capture": ["modulate the captured signals: python -m styletwin modulate",
                    "revoke a source: python -m styletwin revoke <source-id>"],
        "modulate": ["review the profile in the Router dashboard: skillab-router style-twin show",
                     "export the profile JSON (only if you choose to)"],
        "review": ["confirm or edit the profile and ranked skills", "request a local draft package"],
        "package": ["lint the draft with skillab-test lint <draft dir>", "edit the draft SKILL.md"],
    }
    return table.get(step, table["start"])
