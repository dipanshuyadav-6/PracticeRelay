# PRD 3 — AI-Powered PracticeRelay

| Field | Value |
|---|---|
| Source | [BRD 3](../brds/BRD-3-ai-powered-practice-relay.md) |
| Release | 3 of 3 (the take-home deliverable) |
| Builds on | [PRD 1](PRD-1-relationship-tracker.md), [PRD 2](PRD-2-attention-and-context.md) |
| Status | Implemented |

## 1. Goal

Remove the manual work from PRD 2 and add narrative and drafts, without giving up determinism or safety. AI is optional: with no `ANTHROPIC_API_KEY` the product runs in **rules mode** and says so.

## 2. Where AI is used

| Job | AI mode | Rules mode (fallback) |
|---|---|---|
| Turn notes into signals | LLM extraction, structured output, cited | Seeded signals (PRD 2) + owner input |
| Account brief | 3–4 sentence narrative + key facts, each cited | Template narrative built from the PRD 2 brief |
| Why this next action | LLM rationale + hook, cited; rules still pick the action type | Template rationale from score reasons |
| Draft follow-up | LLM draft, checked by guardrails | Template draft |
| Free-text logging | LLM parses note → proposed fields | Heuristic parser (type words, contact first names, weekday dates) |
| Ask your accounts | LLM answer over all notes, cited | Keyword search over notes |
| **Ranking** | **Never AI.** PRD 2 engine over active signals | same |

## 3. Architecture

```
llm/provider.py      LLMProvider protocol: parse(system, user, schema) -> (model, usage)
                     AnthropicProvider (messages.parse + Pydantic schema), get_provider() → None if no key
llm/schemas.py       Pydantic output schemas (ExtractionOut, BriefOut, DraftOut, ParsedNoteOut, AnswerOut)
llm/prompts.py       Versioned prompts (PROMPT_VERSION); account history rendered as [int_xxx] lines
ai/guardrails.py     citation filter, constraint check, draft fabrication check
ai/service.py        extraction, insight (brief + rationale), draft, parse note, ask — each with fallback
ai/fallback.py       rule-mode implementations of the same outputs
```

Provider independence (NFR3.6): the services depend only on `LLMProvider`. Tests use a `FakeProvider` that returns canned Pydantic objects. Swapping vendor means adding one class and one `AI_PROVIDER` value.

## 4. Data additions

```
insights(account_id PK, fingerprint, mode ∈ {ai, rules}, payload JSON, generated_at)
extraction_runs(account_id PK, fingerprint, ran_at)
```

`fingerprint = sha256(PROMPT_VERSION, model, ordered interaction ids + notes, active signal ids)`. If the fingerprint is unchanged, the stored result is served and **no AI call is made** (FR3.22, AC3.8). "Refresh" forces a call.

## 5. Guardrails (BR3.x)

| Guardrail | Enforcement |
|---|---|
| Grounding (BR3.1, AC3.3) | Every fact/signal carries `source_ids`. Ids not on this account are removed; an item left with no valid source is dropped and counted. |
| Constraints beat suggestions (BR3.2, FR3.11) | The action type always comes from the rules engine, which checks holds first. The AI rationale is shown only if the action is not "no action" and the account is not on hold. |
| Human in the loop (BR3.3) | AI-extracted signals are stored as `proposed`, marked "AI" in the UI, with Accept / Reject. Parsed notes are shown in a confirm form; nothing is saved until the owner submits. Drafts are never sent. |
| No fabrication in drafts (BR3.4, FR3.14) | Any money amount, percentage, or calendar date in a draft must also appear in the account history; otherwise the draft is rejected and the template draft is shown with a note. The prompt also forbids promises. |
| Corrections persist (BR3.6, AC3.7) | Re-extraction replaces only `proposed` signals. Accepted, rejected, owner and done signals are kept, and a new proposal that matches a rejected one (same kind, tag/side and sources) is discarded. |
| Honest uncertainty (BR3.7) | Ask returns `answer_found=false` with no accounts when nothing matches. |
| Failure (FR3.21, AC3.4) | Any provider exception, refusal or validation error → that panel uses the rules output and shows "rules mode: AI unavailable". The page never errors. |

## 6. Observability and privacy

Each AI call logs one line: `purpose`, `account_id`, `model`, `duration_ms`, `outcome` (ok / fallback / cached), input and output tokens. No note text, names or emails are logged (NFR3.7–3.8).

## 7. Model choice

Default `claude-opus-5-5` at `effort=low` (`AI_MODEL`, `AI_EFFORT` env vars). Each call is small (one account's history is under 1k tokens), so the whole sample costs cents. Structured output (`messages.parse` with a Pydantic model) removes JSON-parsing failure modes.

## 8. Evaluation suite (`make eval`)

`evals/golden.py` encodes BRD 3 §13.1 and BRD 2 §12.

| Check | Rules mode | AI mode |
|---|---|---|
| Today section/urgency per account matches golden | ✓ | ✓ (with AI-extracted signals) |
| Must-extract facts present in signals/brief (keyword match on the account's signals and key facts) | seeded signals | AI output |
| Must-not checks (no price, no "onboarding will be complete by", Evergreen not urgent, Oak & Pine/Maple not flagged) | ✓ | ✓ |

Output: per-account score, overall score, and the rules baseline. `make eval` exits non-zero if the AI score is below the rules baseline, so it can gate CI. Without a key the suite runs rules mode only, which is also wired into `pytest` as a regression test.

## 9. Test plan

FakeProvider-based tests for: citation filtering (AC3.3), provider failure fallback (AC3.4), Parkview draft guardrail (AC3.5), Central Avenue note parsing in rules mode (AC3.6), rejection persistence (AC3.7), cache hit with no second call (AC3.8), AI-off indicator (AC3.1), constraint override for Evergreen.

## 10. Cut for time (listed in README)

Streaming responses, judge-model evaluation of narrative quality, background extraction worker, OpenAI provider implementation.
