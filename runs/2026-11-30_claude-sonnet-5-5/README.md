# Run of 2026-11-30: claude-sonnet-5-5

One complete run of all four systems over the 48-question bank (183 question-version pairs).

## Conditions

| Setting | Value |
|---|---|
| Agent model (n8n) | `claude-sonnet-5-5` |
| Forgetting-decision model | `qwen3.5:4b`, local through Ollama |
| Error feedback | Error plus the table's current columns (default, not `--strict`) |
| Retries per question | Up to 2 |
| Repeats | 1 |
| Questions asked | 1016 (0 agent failures) |
| Tokens reported by the agent | 9,258,783 input, 158,375 output |

This is a single run. Differences of a few questions between systems may be chance.

## Accuracy before feedback, by database version

| System | V1 | V2 | V3 | V4 | All |
|---|---|---|---|---|---|
| baseline | 32/45 | 32/45 | 32/45 | 28/48 | 124/183 |
| notebook | 32/45 | 32/45 | 45/45 | 43/48 | 152/183 |
| version_aware | 32/45 | 32/45 | 45/45 | 45/48 | 154/183 |
| upper_bound | 45/45 | 45/45 | 45/45 | 48/48 | 183/183 |

## Accuracy after feedback on held-out questions, by database version

| System | V1 | V2 | V3 | V4 | All |
|---|---|---|---|---|---|
| notebook | 35/35 | 32/35 | 35/35 | 37/37 | 139/142 |
| version_aware | 35/35 | 35/35 | 35/35 | 23/37 | 128/142 |

## Accuracy before feedback, by difficulty level

| System | L1 | L2 | L3 | L4 | All |
|---|---|---|---|---|---|
| baseline | 39/42 | 31/45 | 31/48 | 23/48 | 124/183 |
| notebook | 40/42 | 37/45 | 39/48 | 36/48 | 152/183 |
| version_aware | 40/42 | 38/45 | 40/48 | 36/48 | 154/183 |
| upper_bound | 42/42 | 45/45 | 48/48 | 48/48 | 183/183 |

## Accuracy after feedback on held-out questions, by difficulty level

| System | L1 | L2 | L3 | L4 | All |
|---|---|---|---|---|---|
| notebook | 33/33 | 32/33 | 31/32 | 43/44 | 139/142 |
| version_aware | 31/33 | 30/33 | 28/32 | 39/44 | 128/142 |

## Stale answers, retries and cost

| System | Stale answers | Error-fix retries | Avg message chars | Avg seconds |
|---|---|---|---|---|
| baseline | 4 | 28 | 109 | 4.6 |
| notebook | 14 | 1 | 2153 | 3.9 |
| version_aware | 14 | 2 | 745 | 3.7 |
| upper_bound | 0 | 0 | 633 | 3.7 |

## What the run shows

- **Memory helped.** Before feedback the baseline answered 124 of 183 and the two memory
  systems about 152.
- **Memory sped up recovery from the V3 rename.** The baseline used 28 error-fix retries and
  the memory systems 1 or 2.
- **The upper bound was perfect,** so every failure in the other systems is missing or wrong
  knowledge, not weak SQL. It also means the question bank is too easy to separate
  difficulty levels for this model.
- **Forgetting won at V2 and lost at V4.** At V2 the notebook held both the 90-day and the
  30-day rule and the agent refused three held-out questions because the rules conflicted.
  Version-aware had retired the 90-day rule and answered all 35. At V4 version-aware fell to
  23 of 37 because its forgetting step retired notes that were still true.

## Version-aware retirements

At the end of the run 1 of 12 notes were still active (m12).

| Note | Kind | Learned | Retired | Replaced by | Reason given by the model |
|---|---|---|---|---|---|
| m1 | rule (active) | V1 | V2 | m5 | The definition of an active customer changed from a 90-day window to a 30-day window. |
| m2 | example (active) | V1 | V2 | m5 | The SQL example uses the old 90-day date range instead of the new 30-day requirement. |
| m3 | example (active) | V1 | V2 | m5 | The SQL example relies on the old 90-day date range to determine active customers, which contradicts the new 30-day rule. |
| m4 | example (active) | V1 | V2 | m5 | The SQL example uses the old 90-day date range for determining active customers, contradicting the new 30-day rule. |
| m5 | rule (active) | V2 | V4 | m10 | The new note clarifies that only completed orders count toward activity, contradicting the old rule's implicit assumption that any order within the 30-day window contributes to customer activity. |
| m6 | example (active) | V2 | V2 | m5 | The note explicitly defines a 29-day window which contradicts the new rule requiring a 30-day window (ages 0 through 29). |
| m7 | example (active) | V2 | V3 | m9 | The SQL query in this note references a non-existent column 'amount' which was removed from the orders table. |
| m8 | example (active) | V2 | V3 | m9 | The SQL query in this note references a non-existent column 'amount' which was removed from the orders table. |
| m9 | schema_fact (schema) | V3 | V4 | m10 | The new note confirms the existence of the 'amount' column (implied by the context of refunds and status changes), whereas the old note claimed it no longer exists. |
| m10 | rule (status) | V4 | V4 | m12 | The note incorrectly states that any kind of refund results in status 'refunded' or 'partially_refunded', but the new schema fact confirms the 'amount' column no longer exists, implying the previous logic about refund statuses may be based on obsolete data structures. |
| m11 | example (status) | V4 | V4 | m12 | The example query relies on filtering by 'partially_refunded' status, which is now potentially invalid as the underlying 'amount' column (often used to determine partial refunds) has been removed from the orders table. |

On manual review, the four retirements of the 90-day rule and its examples (m1 to m4) were
correct. The other seven removed notes that were still true or gave a reason that is false,
including the current 30-day rule (m5) and the new `partially_refunded` rule (m10).

Two causes: the forgetting decision was made by a small local model, and the code let a new
note retire notes on unrelated topics.

## Files

| File | Contents |
|---|---|
| `results.jsonl` | One line per question asked |
| `memory_notebook.json` | The notebook's notes at the end of the run |
| `memory_version_aware.json` | Annotated notes with status, reason, evidence and replacement |
| `memory_events.jsonl` | Every write and retirement, in order |
