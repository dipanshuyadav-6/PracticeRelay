# Business Requirement Documents — AI-Powered PracticeRelay

Three BRDs that build on each other, ending at the product the take-home asks for. Each one is technology-agnostic.

| BRD | Theme | Answers the owner's question | AI? |
|---|---|---|---|
| [BRD 1 — Relationship Tracker](BRD-1-relationship-tracker.md) | One reliable record of accounts, contacts and interactions | "What has happened?" | No |
| [BRD 2 — Attention & Context](BRD-2-attention-and-context.md) | Ranked Today list, holds, account brief, rule-based next action | "Who needs me today, and why?" | No (deterministic baseline) |
| [BRD 3 — AI-Powered PracticeRelay](BRD-3-ai-powered-practice-relay.md) | Automatic extraction from notes, AI brief with citations, drafts, guardrails, evals | "What's the story, and what should I say?" | Yes, optional, with rule fallback |

**How they evolve:** BRD 1 builds the record. BRD 2 proves what the owner needs to see, using rules and hand-seeded signals, and its expected Today list becomes the golden test set. BRD 3 uses AI to remove the manual effort and add narrative and drafts, while BRD 2's rules stay as the ranking engine, the safety net and the fallback when AI is off.

Shared assumption: "today" is configurable and defaults to **1 Sep 2026**, the day after the last sample interaction.
