# Proficiency Scoring Specification — DRAFT

> **STATUS: DRAFT — Pending Satya's Review**
> Branch: `SkilLabV2` / `SkilLab-Router-V2`
> Date: 2026-12-31

## 1. Purpose: The Sale's Front Door

SkilLab V2 is sellable **infrastructure**, not a framework. Individual skills in `SkilLab-SKILLS` are public and open; what a client buys is a **complete, QG-100-verified skill combination** tailored to their goal, languages, and isolation needs, delivered on a provisioned delivery machine.

Proficiency scoring is the front door to that sale:
1. A client's current AI usage (observed during a 7- or 14-day discovery study + Ved conversational intake) is an **incomplete model**.
2. Proficiency scoring measures that current model across 6 capability dimensions.
3. The gap between the current model and the **complete skill combination** required for the client's stated goal determines both the target delivery machine and the paid price (never free).

## 2. Pipeline Position

```
identify (study_tracker + Ved intake)
   -> absorb (proficiency scoring + gap to complete combination)   <-- THIS SPEC
   -> virtualize (Firebox/Firecracker VM sizing)
   -> implement (paid handover builder: signed offline entitlement + QG=100 chained gate)
```

## 3. Inputs (Privacy-First)

- **UsageProfile** from `skillab_router.discovery.build_usage_profile`:
  - `event_count`, `days_observed`, `capability_areas`, `languages_observed`
  - `chained_event_ratio`, `tool_use_ratio`, `sandbox_use_ratio`
  - `intake`: PII-scrubbed Ved answers (`why_ai`, `how_ai`, `target_goal`, `languages`, `study_period`)
- **Stated goal** (`goal` parameter or `intake.target_goal`).
- **Router Catalog** (`Catalog.bundled()` or live `SkilLab-SKILLS` manifest).

## 4. Capability Dimensions (Draft Weights)

Each dimension is scored deterministically from `0` to `100` with explicit evidence:

| Dimension | Signals Used (Draft) |
|---|---|
| `prompting_clarity` | Ved intake completeness + recorded event volume |
| `workflow_chaining` | `chained_event_ratio` + `days_observed` |
| `domain_depth` | Breadth of `capability_areas` + event volume |
| `tooling_automation` | `tool_use_ratio` + automation goal signal |
| `safety_privacy` | `sandbox_use_ratio` + active PII scrubbing |
| `multilingual_ops` | Distinct languages observed/requested + study duration |

### Level Bands (Draft)
- `85–100`: `expert`
- `70–84`: `advanced`
- `50–69`: `practitioner`
- `30–49`: `developing`
- `0–29`: `novice`

## 5. Gap & Target Complete Combination

- `overall_score` = unweighted mean of the 6 dimensions (draft).
- `gap_score` = `100 - overall_score`.
- `weak_dimensions` = dimensions scoring below `70`.
- **Target combination**: assembled from the Router catalog via ranked search on `stated_goal`, automatically augmented with core safety sentinels (`pii-scrubber`, `audit-log`, `hallucination-guard`) and `polyglot` when non-English languages are present.
- Every combination is identified by a deterministic `combination_hash` (SHA-256 prefix of sorted skills + languages) and requires **QG = 100 chained** before handover.

## 6. Open Decisions for Satya

1. **Dimension weights**: Should `workflow_chaining` and `safety_privacy` carry higher weights than `prompting_clarity`?
2. **Minimum observation threshold**: Should a 7-day study require a minimum number of active days/events before issuing a final quote?
3. **Private scoring logic**: Keep this draft public on V2 for now, or move proprietary weighting/pricing tables to a private config at commercialization?
4. **Price table**: Replace placeholder USD fees in `DEFAULT_PRICE_TABLE` (`skillab_router/discovery/handover.py`) with final commercial pricing.
