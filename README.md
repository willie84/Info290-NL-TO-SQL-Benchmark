# INFO 290 NL-to-SQL continual learning benchmark

This project measures whether explicit memory helps a text-to-SQL agent keep up with a
database that changes over time, and whether selective forgetting beats remembering
everything.

A retail database goes through four versions. The agent starts with the V1 schema and is
never told what changed. Four systems answer the same questions at every version, and the
only difference between them is memory.

## The four systems

| System | Memory | What it shows |
|---|---|---|
| `baseline` | None. It only has the V1 schema in its instructions. | The floor |
| `notebook` | A JSON file of notes. Every note is injected and nothing is removed. | What plain remembering buys, and where stale notes hurt |
| `version_aware` | The same notes, but outdated ones are retired with a reason and only active notes are injected. | What selective forgetting adds |
| `upper_bound` | None, but every message carries the current schema and rules. | The ceiling, and which failures are plain SQL mistakes |

## What changes between database versions

| Version | Change | How the agent can learn of it |
|---|---|---|
| V1 | Starting point. "Active" means a completed order in the last 90 days. | Feedback |
| V2 | "Active" becomes 30 days. The data is unchanged. | Feedback only |
| V3 | `orders.amount` is renamed to `orders.order_total`. | The failed query's error, which lists the table's current columns |
| V4 | A new order status, `partially_refunded`. | Feedback |

`data/DATASET.md` describes the dataset in detail.

## Repository layout

| Path | Contents |
|---|---|
| `run_benchmark.py` | Runs the systems, gives feedback, grades answers, prints the metrics |
| `query_service.py` | Read-only service that runs one `SELECT` against a database version |
| `ask.py` | Ask the agent a question in plain English and see the SQL and the answer |
| `build_question_bank.py` | Rebuilds and machine-checks the question bank |
| `build_dashboard.py` | Builds the memory dashboard page from a run folder |
| `docs/index.html` | The memory dashboard for the latest recorded run, ready for GitHub Pages |
| `data/retail_v1.sqlite` to `retail_v4.sqlite` | The four database versions |
| `data/question_bank.json` | 48 graded questions, 183 question-version pairs |
| `data/question_bank_review.md` | The same questions as a table for human review |
| `data/answer_key.json`, `data/build.py` | The original 18-pair answer key and the dataset generator |
| `n8n/` | The agent's instructions and the webhook workflow to import |
| `results/` | Scratch run outputs (not committed) |
| `runs/` | Completed runs kept for the record, each with a summary |

## Requirements

- Python 3.10 or newer. No packages to install.
- An n8n instance with the NL-TO-SQL agent and the webhook workflow (see below).
- For `version_aware` only: [Ollama](https://ollama.com) running locally with the model named
  by `--curator-model` (default `qwen3.5:4b`). It makes the forgetting decisions.

## Setup

### 1. Create the agent in n8n

Create an n8n Agent named `NL-TO-SQL`, choose a model, and paste the contents of
`n8n/agent_instructions.md` into its instructions. Leave web search and cross-session memory
off. Publish the agent.

### 2. Import the webhook workflow

Import `n8n/ask_agent_workflow.json`, open the "Message NL-TO-SQL" node, select your agent,
and publish the workflow. Its production URL ends in `/webhook/nl2sql-ask`.

The workflow passes a caller-supplied session ID to the agent, so every question runs in a
fresh session and n8n's own session memory never carries anything between questions.

### 3. Tell the scripts where the agent is

```bash
export NL2SQL_AGENT_URL=https://YOUR-N8N-HOST/webhook/nl2sql-ask
```

The webhook has no authentication and each call spends model credits. Share the address
privately and do not commit it.

## Running

Start the query service in one terminal and leave it running:

```bash
python3 query_service.py
```

In a second terminal, try a small slice first:

```bash
python3 run_benchmark.py --questions active,active_east,active_region,gross_completed,max_order_value
```

Then the full benchmark, which is about 1,050 agent calls:

```bash
python3 run_benchmark.py
```

Useful options:

| Option | Effect |
|---|---|
| `--systems baseline,upper_bound` | Run only some systems |
| `--versions 3,4` | Run only some database versions |
| `--levels 1,2` | Run only some difficulty levels |
| `--questions id1,id2` | Run only the named questions |
| `--no-retest` | Skip the retest phase |
| `--strict` | Errors only: do not add the column list to a failed query's error |
| `--curator-model NAME` | Ollama model used for forgetting decisions |

To ask single questions by hand:

```bash
python3 ask.py --version 3
```

## How a run works

For each system, at each database version:

1. **Test.** Every question is asked with memory as it stands.
2. **Feedback** (memory systems). For each feedback question answered wrong, the correction
   is written to memory: the business rule when the topic has one, and the question with its
   correct SQL. When a query fails on a missing column and a retry succeeds, a note records
   what the database reported. `version_aware` then asks the model which existing notes the
   new note makes outdated, and retires them with the reason.
3. **Retest** (memory systems). The held-out questions are asked again.

A failed query is sent back to the agent in the same session, up to two times.

## Outputs and metrics

Written to `results/`:

| File | Contents |
|---|---|
| `results.jsonl` | One line per question asked: the message sent, every SQL attempt, errors, rows, outcome, tokens, seconds |
| `memory_notebook.json` | The notebook's notes |
| `memory_version_aware.json` | Annotated notes: status, and for retired notes the version, reason, evidence and replacement |
| `memory_events.jsonl` | Every write and retirement |

The summary printed at the end reports:

- **Accuracy before feedback**, by database version and by difficulty level. An answer is
  correct when its result rows match the expected rows.
- **Accuracy after feedback on held-out questions**, for the two memory systems.
- **Stale answers**: wrong answers that match what was correct at an earlier version.
- **Retries**: error-fix attempts used, a measure of adaptation speed.
- **Average message size and time per question**, as the cost of each system.

Outcomes per question are `correct`, `wrong_answer`, `stale_answer`, `query_error`,
`cannot_answer` and `agent_failure` (the agent could not be reached).

## Recorded runs

| Run | Agent model | Summary |
|---|---|---|
| [2026-11-30](runs/2026-11-30_claude-sonnet-5-5/README.md) | `claude-sonnet-5-5` | Baseline 124/183, notebook 152, version-aware 154, upper bound 183 before feedback. After feedback on held-out questions: notebook 139/142, version-aware 128/142. |

To record a run of your own, pass `--out-dir runs/DATE_MODEL` and add a summary.

## Memory dashboard

`docs/index.html` shows what the notebook and the version-aware memory held at each database
version: every note, which ones were sent to the agent, which were retired and the reason given.
Open the file in a browser, or serve the `docs/` folder with GitHub Pages.

To rebuild it from a run:

```bash
python3 build_dashboard.py runs/2026-11-30_claude-sonnet-5-5 --out docs/index.html
```

## The question bank

48 questions, 12 per difficulty level:

| Level | What it needs |
|---|---|
| 1 | One table, a filter or a count |
| 2 | A join or a grouped total |
| 3 | Several conditions, a subquery, or a date window |
| 4 | Multiple steps, ranking or ratios, or two changes combined |

Each question is tagged with the topics it depends on (`active`, `rename`, `status`, or
`none` for retention checks) and a role: `feedback` questions may be corrected, `held_out`
questions are only scored.

`build_question_bank.py` runs every reference query on every version and checks that an
outdated or off-by-one query gives a different result from the correct one.

## Known limits

- **The dataset is small and symmetric.** There are 32 customers and about 35 orders, and the
  four regions are near-identical, so many answers are 4, 8 or 16. A wrong query can still
  land on the right number.
- **The feedback and held-out split has not been reviewed.** Neither has the reference SQL.
  `data/question_bank_review.md` is the sheet for that review.
- **Forgetting decisions use a local model.** If the agent in n8n uses a different model, two
  models are doing the two jobs. State which models you used when reporting results.
- **Notebook notes are injected in time order.** The newest rule comes last, which can let the
  model resolve conflicts by position. A shuffled-order condition is not implemented yet.
- **Results depend on the agent's model.** Record the model with every run, and do not compare
  runs made with different models.
