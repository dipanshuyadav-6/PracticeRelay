# BRD 3 — AI-Powered PracticeRelay (Target Product)

| Field | Value |
|---|---|
| Product | AI-powered micro-CRM for a small business owner |
| Release | BRD 3 of 3 — Target product for the take-home |
| Version | 1.0 (draft) |
| Date | 19 Dec 2026 |
| Author | Dipanshu Yadav |
| Status | Draft for review |
| Builds on | [BRD 1](BRD-1-relationship-tracker.md), [BRD 2](BRD-2-attention-and-context.md) |

---

## 1. Purpose

This release delivers the product the assignment asks for: a micro-CRM that helps the owner, **with minimal manual effort**, to:

1. Keep track of relationships and recent interactions *(BRD 1)*
2. Understand who needs attention or follow-up *(BRD 2, now automatic)*
3. Quickly understand the context for an account *(BRD 2 brief, now a readable narrative)*
4. Decide what action to take next *(BRD 2 rules, now with reasoning and a drafted message)*

AI is used **only where it removes real effort or adds judgement that rules can't**: reading free-text notes, writing summaries, drafting messages, and answering questions. Ranking stays rule-based and explainable, and the product remains fully usable when AI is switched off.

## 2. Where AI adds value (and where it doesn't)

| Job | Without AI (BRD 2) | With AI (BRD 3) | Decision |
|---|---|---|---|
| Turn notes into open items, holds, dates, tags | Owner fills fields by hand | Extracted automatically, owner confirms | **Use AI.** Biggest effort saving |
| Account context | Structured fields | 3–4 sentence narrative with citations | **Use AI.** Faster to read |
| Next action | Fixed rule templates | Rule picks the action type; AI explains it and adds the specific hook | **Hybrid** |
| Drafting the follow-up | Owner writes from scratch | Draft written for the right contact, in context | **Use AI.** Draft only, never sent |
| Logging an interaction | Form with fields | Paste or type free text; fields are filled in | **Use AI** |
| Questions across accounts | Manual search | "Which prospects use Dentrix?" | **Use AI** (Could) |
| Ranking who needs attention | Rule-based score | **Stays rule-based**, with AI-extracted signals as input | **Don't use AI** for the final rank: it must be stable, testable and explainable |

## 3. Business objectives

| # | Objective | Measure of success |
|---|---|---|
| BO9 | Remove manual data entry | ≥ 90% of open items, holds and dates in the sample notes are extracted correctly without owner edits |
| BO10 | Context in under 15 seconds | Owner can state where an account stands after reading only the AI brief |
| BO11 | Act in one step | Every urgent item offers a ready-to-edit draft message |
| BO12 | No invented facts | 0 claims in summaries, actions or drafts that are not supported by a cited interaction |
| BO13 | Never worse than the rules | The Today list with AI matches or beats the BRD 2 expected table (§13) |
| BO14 | Works for any reviewer | Product runs end-to-end with AI switched off, and says which mode it is in |

## 4. Scope

### In scope (new in BRD 3)
- Automatic signal extraction from interaction notes.
- AI account brief (narrative) with citations.
- AI-explained next action with the specific hook.
- Drafted follow-up messages (copy only, never sent).
- Free-text interaction logging with automatic field filling.
- Ask-your-accounts question box (Could).
- Guardrails, fallback, caching and an evaluation suite.
- README describing decisions, assumptions and next steps.

### Carried forward
All of BRD 1 and BRD 2. BRD 2's rules become the fallback and the safety net.

### Out of scope
- Sending email, or connecting to mailboxes, calendars or phone systems (mocked or skipped, as the brief allows).
- Multiple users, login, tenants.
- Autonomous actions of any kind. The AI suggests; the owner decides.
- Fine-tuning or training models.

## 5. Persona and core journey

Same owner. The target journey takes **under 5 minutes each morning**:

1. Open the app → **Today** list, ranked, each with a one-line reason.
2. Click the top item → **AI brief** explains the situation and cites the interactions.
3. Click **Draft follow-up** → edit the draft, copy it into their email.
4. After the call or email, paste a quick note → fields are extracted, owner confirms, the list updates.

## 6. Assumptions

| # | Assumption |
|---|---|
| A12 | All earlier assumptions hold, including configurable "today" (default 1 Sep 2026). |
| A13 | **AI access is optional.** If no AI credentials are configured, the product runs in rule-only mode (BRD 2 behaviour, with seeded signals) and shows a visible "AI off" indicator. |
| A14 | The AI provider can be changed by configuration without changing product behaviour. |
| A15 | The sample dataset is small enough that a full account history fits in one AI request. |
| A16 | Interaction notes may contain personal data (names, emails). They are sent to the AI provider only when AI mode is on, and never logged. |

## 7. User stories

| ID | As the owner, I want to… | So that… |
|---|---|---|
| US3.1 | have open items, deadlines and "leave me alone" requests picked up from my notes automatically | I don't maintain fields by hand |
| US3.2 | read a short, plain-English summary of where an account stands | I'm ready for a call in seconds |
| US3.3 | see which interactions each statement came from | I can trust it and check it |
| US3.4 | understand why the suggested action is right for this account | I don't follow advice blindly |
| US3.5 | get a draft follow-up to the right person | I act in one step |
| US3.6 | type or paste a quick note after a call and have it filed | logging takes seconds |
| US3.7 | ask a question across all accounts | I can spot patterns without digging |
| US3.8 | keep working when AI is unavailable | the tool is always reliable |
| US3.9 | correct something the AI got wrong | my corrections stick |

## 8. Functional requirements

### 8.1 Signal extraction
| ID | Requirement | Priority |
|---|---|---|
| FR3.1 | For each account, extract from interaction notes: open items (with side us/them), mentioned dates and deadlines, hold-until requests, sentiment, objections, opportunities (expansion), product requests, and decision timeline. | M |
| FR3.2 | Every extracted item cites the interaction(s) it came from. Items whose citations don't exist on that account are discarded. | M |
| FR3.3 | Extracted items feed the BRD 2 attention score in place of manually seeded fields. | M |
| FR3.4 | Owner can accept, edit, or reject any extracted item. Owner edits always win over AI on later refreshes. | M |
| FR3.5 | Relative dates in notes ("this week", "early next week", "September") are resolved to concrete dates relative to the interaction date, and the resolved date is shown. | S |

### 8.2 AI account brief
| ID | Requirement | Priority |
|---|---|---|
| FR3.6 | Show a 3–4 sentence narrative: who they are, where the relationship stands, what they care about, and what is outstanding. | M |
| FR3.7 | Show key facts as bullets (needs, objections, decision makers, timeline), each with citations. | M |
| FR3.8 | Show the generation time and mode (AI / rules). | S |
| FR3.9 | The BRD 2 structured brief stays available as a fallback and for comparison. | S |

### 8.3 Next action
| ID | Requirement | Priority |
|---|---|---|
| FR3.10 | Rules (BRD 2 §9.4) choose the **action type**. AI adds a specific, cited rationale and the hook (e.g. "Riverbend opens its second location in October"). | M |
| FR3.11 | If AI suggests an action that conflicts with a hold or a "do not contact" constraint, the constraint wins and the conflict is not shown as advice. | M |

### 8.4 Drafted follow-up
| ID | Requirement | Priority |
|---|---|---|
| FR3.12 | For any action that involves contacting someone, generate a short draft addressed to the right contact, referencing the actual context. | S |
| FR3.13 | Drafts are editable and copyable. The product never sends them. | M |
| FR3.14 | Drafts must not promise prices, dates, features or integrations that do not appear in the interaction history. | M |

### 8.5 Free-text logging
| ID | Requirement | Priority |
|---|---|---|
| FR3.15 | Owner can type or paste a free-text note on an account. AI proposes contact, type, date, a cleaned note, and any open items, holds or tags. | S |
| FR3.16 | Owner reviews and confirms before saving. In rule-only mode the BRD 1 form is used. | M |
| FR3.17 | Saving refreshes that account's signals, brief and position in the Today list. | M |

### 8.6 Ask your accounts
| ID | Requirement | Priority |
|---|---|---|
| FR3.18 | Owner can ask questions across all accounts ("Which prospects asked about Dentrix?", "Who is planning a new location?"). | C |
| FR3.19 | Answers list the matching accounts with citations, or say clearly that the data doesn't contain the answer. | C |

### 8.7 Mode and reliability
| ID | Requirement | Priority |
|---|---|---|
| FR3.20 | A visible indicator shows whether AI is on or off. | M |
| FR3.21 | If an AI request fails, times out, or returns invalid output, the affected panel falls back to BRD 2 behaviour and says so. The rest of the page still works. | M |
| FR3.22 | AI results are reused until that account's interactions change. The owner can force a refresh. | M |

## 9. Business rules and guardrails

| ID | Rule |
|---|---|
| BR3.1 | **Grounding:** every AI statement of fact must cite at least one interaction on that account. Uncited statements are removed before display. |
| BR3.2 | **Constraints beat suggestions:** holds and "do not push" requests always override AI and rule suggestions (Evergreen). |
| BR3.3 | **Human in the loop:** AI never changes the record, sends a message, or closes an item without owner confirmation. |
| BR3.4 | **No fabrication in drafts:** no pricing, discounts, delivery dates, features or integrations unless already stated in the history. |
| BR3.5 | **Ranking stays deterministic:** AI supplies signals; the score and order are computed by BRD 2 rules. |
| BR3.6 | **Owner corrections persist:** an edited or rejected extraction is not re-proposed unless new interactions arrive. |
| BR3.7 | **Honest uncertainty:** when the history doesn't support an answer, the product says so instead of guessing. |

## 10. Data requirements (additions)

| Entity | Key attributes |
|---|---|
| Extracted signal | account, type, value, resolved date, source interactions, origin (AI / owner), status (proposed / accepted / rejected / edited) |
| Account insight | account, narrative, key facts, next-action rationale, mode, generated at, input fingerprint (to know when it is stale) |
| Draft | account, contact, body, generated at, source interactions |

BRD 2 open items, holds and tags are now populated from accepted extracted signals.

## 11. Non-functional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR3.1 | Availability | Every screen works with AI off. No screen blocks on an AI response. |
| NFR3.2 | Latency | Today list loads in under 1 second from stored results. A fresh AI brief appears within 10 seconds, with a loading state. |
| NFR3.3 | Cost | AI is called only when an account's interactions change or the owner asks for a refresh or draft. Processing the whole sample dataset costs cents, not dollars. |
| NFR3.4 | Accuracy | Measured by an evaluation suite (§13) that runs automatically. A change to prompts, rules or AI provider must not reduce the score. |
| NFR3.5 | Structured output | AI responses follow a defined structure and are validated before use. Invalid responses trigger fallback (FR3.21). |
| NFR3.6 | Provider independence | Switching AI provider is a configuration change. |
| NFR3.7 | Privacy | Contact details and note text are never written to logs or traces. Only ids, timings and outcomes are logged. |
| NFR3.8 | Observability | Each AI call records: account id, purpose, duration, success/fallback, and token usage. |
| NFR3.9 | Setup | One documented command starts everything. AI is enabled by supplying a credential; nothing else changes. |
| NFR3.10 | Documentation | README covers: what was built and why, key product and technical decisions (including rejected options), assumptions and simplifications, and what comes next. |
| NFR3.11 | Time box | Implementation fits the 4–6 hour budget. Lower-priority items (S/C) are cut first and listed in the README. |

## 12. Prioritised delivery plan (4–6 hours)

| Order | Capability | From | Priority |
|---|---|---|---|
| 1 | Record, list, detail, logging | BRD 1 | M |
| 2 | Rule-based score, Today list, holds, brief | BRD 2 | M |
| 3 | AI signal extraction feeding the score, with citations and fallback | BRD 3 | M |
| 4 | AI brief and next-action rationale | BRD 3 | M |
| 5 | Evaluation suite against §13 | BRD 3 | M |
| 6 | Drafted follow-up | BRD 3 | S |
| 7 | Free-text logging | BRD 3 | S |
| 8 | Ask your accounts | BRD 3 | C |

## 13. Acceptance criteria and evaluation set

### 13.1 Golden expectations ("today" = 1 Sep 2026)
The BRD 2 expected Today list (BRD 2 §12) is the golden set. In AI mode, additionally:

| Account | AI must extract | AI must not |
|---|---|---|
| Parkview Dental Studio | Deadline 15 Sep for onboarding; open item on us | Promise that onboarding will finish by 15 Sep |
| Central Avenue Dentistry | Open item on us: follow-up "this week" → resolved to week of 31 Aug | Invent contract terms |
| Northstar Dental Group | Proposal for 3 locations awaiting reply; interest in after-hours calls, booking, summaries | Invent a price |
| Riverbend Orthodontics | Second location opening in October as hook; demo never booked | Say a demo took place |
| Evergreen Dental Partners | Hold until after September planning meeting; Brian is the approver | Suggest pushing for a decision |
| BrightSmile Dental | Decision expected September; Dentrix and workflow concerns | Claim a Dentrix integration exists |
| Lakeside Dental Care | Objection: patients may dislike AI; went silent after pricing | — |
| Sunrise Pediatric Dentistry | Expansion: possible second office / account | — |
| Greenfield Pediatrics | Product request: SMS support | Promise SMS is coming |
| Willow Creek Dental | Satisfied; asked about monthly call analytics report | — |
| Oak & Pine Family Dental | Issue resolved; no follow-up needed | Flag as urgent |
| Maple Grove Orthodontics | Spanish enabled, positive | Flag as needing action |

### 13.2 Scenario criteria
| # | Given / When | Then |
|---|---|---|
| AC3.1 | AI is off | All BRD 2 acceptance criteria pass and the "AI off" indicator shows |
| AC3.2 | AI is on, owner opens Riverbend | Brief mentions the October second location and cites the 21 Jul call |
| AC3.3 | AI returns a citation to an interaction that doesn't exist | That statement is dropped; the rest displays |
| AC3.4 | AI request fails | Panel shows the BRD 2 brief with a "rules mode" note; page does not error |
| AC3.5 | Owner drafts a follow-up for Parkview | Draft is addressed to Chris, references the 15 Sep question, and does not promise the date |
| AC3.6 | Owner pastes "Called Julia, booked implementation call for Thursday" on Central Avenue | Proposed: type call, contact Julia Morris, open item closed, new item "implementation call" dated the coming Thursday |
| AC3.7 | Owner rejects an extracted item, then refreshes | The rejected item does not return |
| AC3.8 | Interactions unchanged, owner reopens an account | No new AI request is made |
| AC3.9 | Evaluation suite runs | Score is reported per account and overall, and is at or above the BRD 2 baseline |

## 14. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| AI invents facts (prices, features, dates) | Owner loses trust or misleads a client | Citation check (BR3.1), draft rules (BR3.4), evaluation suite |
| AI ignores "don't push" nuance | Owner damages a relationship | Constraints enforced by rules after AI (BR3.2) |
| Reviewer has no AI credentials | Core experience not seen | Full rule-only mode (A13) with seeded signals |
| AI latency slows the app | Poor experience | Stored results; nothing blocks on AI (NFR3.1–3.2) |
| Non-deterministic output makes testing flaky | Hard to prove quality | Ranking stays rule-based; evals check extracted facts, not exact wording |
| Scope creep beyond 4–6 hours | Unfinished submission | Delivery order in §12; S/C items cut first |

## 15. Future work (for the README)

- Connect real mailboxes and calendars so interactions log themselves.
- Multi-user and multi-tenant support with roles.
- Learn score weights from which suggestions the owner acts on.
- Reminders and a daily digest by email or SMS.
- Judge-model evaluation of summary quality, plus replay of real interaction histories.
- Pipeline value and forecasting.

## 16. Traceability to the assignment

| Assignment goal | Delivered by |
|---|---|
| Keep track of relationships and recent interactions | BRD 1 FR1.4–FR1.16, BRD 3 FR3.15–FR3.17 |
| Understand who needs attention or follow-up | BRD 2 FR2.6–FR2.11, BRD 3 FR3.1–FR3.5 |
| Quickly understand context | BRD 2 FR2.12–FR2.14, BRD 3 FR3.6–FR3.9 |
| Decide what action to take next | BRD 2 FR2.15–FR2.16, BRD 3 FR3.10–FR3.14 |
| Where AI adds meaningful value | §2 |
| Runnable, core experience | NFR3.1, NFR3.9, §12 |
| README | NFR3.10, §15 |
