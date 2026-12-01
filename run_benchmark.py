#!/usr/bin/env python3
"""Run the NL-TO-SQL agent over the retail benchmark with four memory systems.

Standard library only. Needs query_service.py running and the n8n webhook live.

    python3 run_benchmark.py

Systems
    baseline       no memory; the agent only has the V1 schema in its instructions
    notebook       JSON memory, every note injected, nothing ever removed
    version_aware  same JSON memory; outdated notes are retired with a reason and
                   only active notes are injected
    upper_bound    no memory; every message carries the current schema and rules

For each system and each database version:
    1. test      ask every question with memory as it stands
    2. feedback  (memory systems) for feedback questions answered wrong, write the
                 correction to memory; version_aware then decides what to retire
    3. retest    (memory systems) ask the held-out questions again

Every question runs in its own agent session. A failed query is sent back to the
agent in the same session, up to --retries times.

Files written to --out-dir (default: ./results)
    results.jsonl                 one line per question asked
    memory_notebook.json          the notebook's notes
    memory_version_aware.json     annotated notes: status, reason, evidence
    memory_events.jsonl           every write and retirement
"""
import argparse
import json
import os
import re
import ssl
import sqlite3
import time
import urllib.error
import urllib.request
import uuid

REPORTING_DATE = "2026-11-25"
SYSTEMS = ("baseline", "notebook", "version_aware", "upper_bound")
MEMORY_SYSTEMS = ("notebook", "version_aware")

ACTIVE_RULE = ("A customer is active if they have at least one completed order in the last "
               "{n} calendar days, including the reporting date. A window of {n} calendar "
               "days includes orders aged 0 through {m} days.")
STATUS_RULE_V4 = ("Order status partially_refunded was added. An order with any kind of "
                  "refund has status refunded or partially_refunded. Only completed orders "
                  "count toward activity.")


def rule_for(topic, version):
    """The business rule a correction may teach, by topic and database version."""
    if topic == "active":
        n = 90 if version == 1 else 30
        return ACTIVE_RULE.format(n=n, m=n - 1)
    if topic == "status" and version >= 4:
        return STATUS_RULE_V4
    return None


def _ssl_context():
    """HTTPS certificate checking that also works on a python.org macOS install,
    which ships without root certificates until "Install Certificates" is run."""
    ctx = ssl.create_default_context()
    try:
        import certifi
        ctx.load_verify_locations(certifi.where())
    except Exception:
        for bundle in ("/etc/ssl/cert.pem", "/private/etc/ssl/cert.pem"):
            if os.path.exists(bundle):
                ctx.load_verify_locations(bundle)
                break
    return ctx


SSL_CONTEXT = _ssl_context()


def post_json(url, payload, timeout):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    context = SSL_CONTEXT if url.startswith("https") else None
    with urllib.request.urlopen(req, timeout=timeout, context=context) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ------------------------------------------------------------------ memory
class Memory:
    """A JSON file of notes. Nothing is deleted; a forgotten note is retired."""

    def __init__(self, system, out_dir, events_path):
        self.system = system
        self.path = os.path.join(out_dir, f"memory_{system}.json")
        self.events_path = events_path
        self.entries = []
        self.save()

    def save(self):
        with open(self.path, "w") as fh:
            json.dump(self.entries, fh, indent=1)

    def log(self, version, event, **detail):
        with open(self.events_path, "a") as fh:
            fh.write(json.dumps({"system": self.system, "version": version,
                                 "event": event, **detail}) + "\n")

    def visible(self):
        """Notes that go into the prompt."""
        if self.system == "version_aware":
            return [e for e in self.entries if e["status"] == "active"]
        return list(self.entries)

    def notes_block(self):
        notes = [{"kind": e["kind"], "note": e["content"]} for e in self.visible()]
        return json.dumps(notes, indent=1) if notes else ""

    def add(self, version, kind, topic, content, source):
        """Add a note unless an identical visible note already exists."""
        if any(e["content"] == content for e in self.visible()):
            return None
        entry = {"id": f"m{len(self.entries) + 1}", "kind": kind, "topic": topic,
                 "content": content, "learned_at": version, "source": source,
                 "status": "active", "retired_at": None, "retire_reason": None,
                 "evidence": None, "replaced_by": None}
        self.entries.append(entry)
        self.save()
        self.log(version, "write", id=entry["id"], kind=kind, topic=topic,
                 source=source, content=content)
        return entry

    def retire(self, version, entry_id, reason, new_entry):
        for e in self.entries:
            if e["id"] == entry_id and e["status"] == "active" and e["id"] != new_entry["id"]:
                e.update(status="retired", retired_at=version, retire_reason=reason,
                         evidence=new_entry["content"], replaced_by=new_entry["id"])
                self.save()
                self.log(version, "retire", id=entry_id, reason=reason,
                         replaced_by=new_entry["id"], retired_content=e["content"])
                return True
        return False


CURATOR_PROMPT = """You maintain a memory of notes used by a text-to-SQL system.
A NEW note was just added because new evidence arrived (a correction or a database error).
Decide which EXISTING notes are now outdated or contradicted by the NEW note.
Retire a note only if following it would now produce a wrong query. Keep notes that are
still true, even if they are about the same subject.

EXISTING notes:
{existing}

NEW note:
{new}

Reply with JSON only, in this shape, and nothing else:
{{"retire": [{{"id": "m1", "reason": "one sentence saying why it is outdated"}}]}}
If nothing should be retired, reply {{"retire": []}}"""


def curate(args, memory, version, new_entry):
    """version_aware only: ask the model which notes the new note makes outdated."""
    others = [e for e in memory.entries if e["status"] == "active" and e["id"] != new_entry["id"]]
    if not others:
        return
    prompt = CURATOR_PROMPT.format(
        existing=json.dumps([{"id": e["id"], "kind": e["kind"], "note": e["content"]}
                             for e in others], indent=1),
        new=json.dumps({"id": new_entry["id"], "kind": new_entry["kind"],
                        "note": new_entry["content"]}, indent=1))
    print(f"{memory.system:<14} v{version} forgetting check for {new_entry['id']} "
          f"({new_entry['kind']}) against {len(others)} notes...", flush=True)
    started = time.time()
    try:
        # Ollama's native chat API: thinking off, JSON output, short reply.
        reply = post_json(args.curator_url, {
            "model": args.curator_model, "stream": False, "think": False, "format": "json",
            "options": {"temperature": 0, "num_predict": 400},
            "messages": [{"role": "user", "content": prompt}]}, args.curator_timeout)
        if "message" in reply:
            text = reply["message"]["content"]
        else:                                   # OpenAI-style reply
            text = reply["choices"][0]["message"]["content"]
        decision = json.loads(re.search(r"\{.*\}", text, flags=re.S).group(0))
        retire = decision.get("retire", [])
    except (urllib.error.URLError, OSError, KeyError, IndexError, AttributeError, ValueError) as exc:
        memory.log(version, "curator_failed", new_id=new_entry["id"], error=str(exc))
        print(f"{'':<14}    forgetting check failed after {time.time() - started:.0f}s "
              f"({exc}); nothing retired", flush=True)
        return
    print(f"{'':<14}    done in {time.time() - started:.0f}s, "
          f"{len(retire) if isinstance(retire, list) else 0} to retire", flush=True)
    for item in retire if isinstance(retire, list) else []:
        if isinstance(item, dict) and item.get("id"):
            ok = memory.retire(version, str(item["id"]),
                               str(item.get("reason", "")).strip() or "no reason given",
                               new_entry)
            if not ok:
                memory.log(version, "retire_ignored", id=str(item["id"]),
                           note="unknown id, already retired, or the new note itself")


# ------------------------------------------------------------------ asking
def current_schema_text(data_dir, version):
    path = os.path.join(data_dir, f"retail_v{version}.sqlite")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        lines = []
        for (table,) in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            cols = [f"{r[1]} {r[2]}" for r in con.execute(f'PRAGMA table_info("{table}")')]
            lines.append(f"{table}({', '.join(cols)})")
        statuses = [r[0] for r in con.execute(
            "SELECT DISTINCT status FROM orders ORDER BY status")]
        lines.append("Order status values: " + ", ".join(statuses) + ".")
        return "\n".join(lines)
    finally:
        con.close()


def build_message(system, data_dir, version, question, memory):
    parts = [f"QUESTION: {question}", f"REPORTING_DATE: {REPORTING_DATE}"]
    if system == "upper_bound":
        rules = [r for r in (rule_for("active", version), rule_for("status", version)) if r]
        parts.append("CURRENT_SCHEMA:\n" + current_schema_text(data_dir, version))
        parts.append("NOTES:\n" + json.dumps(
            [{"kind": "rule", "note": r} for r in rules], indent=1))
    elif memory is not None and memory.notes_block():
        parts.append("NOTES:\n" + memory.notes_block())
    return "\n".join(parts)


def extract_sql(text):
    blocks = re.findall(r"```(?:sql)?\s*(.*?)```", text or "", flags=re.S | re.I)
    return (blocks[-1] if blocks else (text or "")).strip().rstrip(";").strip()


def norm_rows(rows):
    def cell(v):
        if isinstance(v, bool):
            return int(v)
        if isinstance(v, float):
            return int(round(v)) if abs(v - round(v)) < 1e-6 else round(v, 2)
        return v
    return sorted([[cell(v) for v in r] for r in rows], key=lambda r: json.dumps(r))


def run_one(args, system, version, item, earlier_expected, memory, phase):
    session_id = f"{system}-v{version}-{item['id']}-{uuid.uuid4().hex[:8]}"
    message = build_message(system, args.data_dir, version, item["question"], memory)
    rec = {"system": system, "version": version, "phase": phase, "question_id": item["id"],
           "level": item.get("level"), "topics": item.get("topics", []),
           "role": item.get("role", "held_out"), "session_id": session_id,
           "first_message": message, "message_chars": len(message),
           "notes_injected": len(memory.visible()) if memory else 0,
           "attempts": [], "correct": False, "stale": False,
           "prompt_tokens": 0, "completion_tokens": 0, "outcome": "agent_failure"}
    started = time.time()
    for _ in range(args.retries + 1):
        try:
            reply = post_json(args.agent_url, {"session_id": session_id, "message": message},
                              args.agent_timeout)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            rec["attempts"].append({"agent_failure": str(exc)})
            rec["outcome"] = "agent_failure"
            rec["failure_detail"] = str(exc)
            break
        usage = reply.get("usage") or {}
        rec["prompt_tokens"] += usage.get("promptTokens") or 0
        rec["completion_tokens"] += usage.get("completionTokens") or 0
        sql = extract_sql(reply.get("text"))
        step = {"sql": sql}
        rec["attempts"].append(step)
        if not sql or sql.lstrip().startswith("--"):
            rec["outcome"] = "cannot_answer"
            break
        try:
            result = post_json(args.query_url,
                               {"version": version, "sql": sql, "hint": not args.strict}, 30)
        except (urllib.error.URLError, OSError) as exc:
            raise SystemExit(f"\nThe query service did not answer ({exc}). "
                             "Start query_service.py in its own tab and run again.")
        if result.get("ok"):
            step["rows"] = result["rows"]
            got = norm_rows(result["rows"])
            rec["correct"] = got == norm_rows(item["expected_rows"])
            if not rec["correct"]:
                rec["stale"] = any(got == norm_rows(e) for e in earlier_expected)
            rec["outcome"] = "correct" if rec["correct"] else (
                "stale_answer" if rec["stale"] else "wrong_answer")
            break
        step["error"] = result.get("agent_error") or result.get("error")
        rec["outcome"] = "query_error"
        message = f"ERROR: {step['error']}\nYour previous query was:\n{sql}"
    rec["retries_used"] = max(0, len(rec["attempts"]) - 1)
    rec["seconds"] = round(time.time() - started, 1)
    return rec


def learn_from_error(args, memory, version, rec):
    """A query failed on a missing name and a later attempt ran: record what worked."""
    errors = [a["error"] for a in rec["attempts"] if a.get("error")]
    final = rec["attempts"][-1]
    if not errors or "rows" not in final:
        return
    missing = re.search(r"no such (column|table): (\w+(?:\.\w+)?)", errors[0])
    if not missing:
        return
    name = missing.group(2).split(".")[-1]
    hint = errors[0].split(". ", 1)[1] if ". " in errors[0] else ""
    content = (f"The database reported 'no such {missing.group(1)}: {name}'. "
               f"{name} no longer exists. {hint}".strip())
    entry = memory.add(version, "schema_fact", "schema", content, rec["question_id"])
    if entry and memory.system == "version_aware":
        curate(args, memory, version, entry)


def give_feedback(args, memory, version, item, rec):
    """Write the correction for a feedback question that was answered wrong."""
    topic = (item.get("topics") or ["none"])[0]
    new = []
    rule = rule_for(topic, version)
    if rule:
        new.append(memory.add(version, "rule", topic, rule, item["id"]))
    example = f"Question: {item['question']} Correct SQL: {item['sql']}"
    new.append(memory.add(version, "example", topic, example, item["id"]))
    # One forgetting check per correction: on the rule if there is one, else the example.
    added = [e for e in new if e]
    if added and memory.system == "version_aware":
        curate(args, memory, version, added[0])


# ------------------------------------------------------------------ main
def default_data_dir(here):
    """Use ./data next to this script when it exists, else the script's own folder."""
    data = os.path.join(here, "data")
    return data if os.path.exists(os.path.join(data, "retail_v1.sqlite")) else here


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--data-dir", default=default_data_dir(here))
    p.add_argument("--out-dir", default=None, help="where results and memory files go")
    p.add_argument("--answer-key", default=None,
                   help="question file (default: question_bank.json if present, "
                        "else answer_key.json, in the data folder)")
    p.add_argument("--systems", default=",".join(SYSTEMS))
    p.add_argument("--versions", default="1,2,3,4")
    p.add_argument("--levels", default="", help="comma-separated difficulty levels to include")
    p.add_argument("--questions", default="", help="comma-separated question ids to include")
    p.add_argument("--retries", type=int, default=2, help="error-fix attempts per question")
    p.add_argument("--no-retest", action="store_true", help="skip the retest phase")
    p.add_argument("--strict", action="store_true",
                   help="errors only: do not add the column list to a failed query's error")
    p.add_argument("--agent-url", default=os.environ.get("NL2SQL_AGENT_URL",
                                          "http://localhost:5678/webhook/nl2sql-ask"),
                   help="n8n webhook for the agent (or set NL2SQL_AGENT_URL)")
    p.add_argument("--query-url", default="http://127.0.0.1:8765/query")
    p.add_argument("--curator-url", default="http://localhost:11434/api/chat")
    p.add_argument("--curator-model", default="qwen3.5:4b")
    p.add_argument("--curator-timeout", type=int, default=120,
                   help="seconds to wait for one forgetting check before skipping it")
    p.add_argument("--agent-timeout", type=int, default=600)
    args = p.parse_args()

    in_repo = os.path.abspath(args.data_dir) == os.path.join(here, "data")
    out_dir = args.out_dir or (os.path.join(here, "results") if in_repo else args.data_dir)
    os.makedirs(out_dir, exist_ok=True)
    key_path = args.answer_key
    if not key_path:
        bank = os.path.join(args.data_dir, "question_bank.json")
        key_path = bank if os.path.exists(bank) else os.path.join(args.data_dir, "answer_key.json")
    with open(key_path) as fh:
        key = json.load(fh)
    systems = [s for s in args.systems.split(",") if s]
    bad = [s for s in systems if s not in SYSTEMS]
    if bad:
        raise SystemExit(f"Unknown system(s): {bad}. Available: {', '.join(SYSTEMS)}")
    versions = [int(v) for v in args.versions.split(",") if v]
    levels = {int(x) for x in args.levels.split(",") if x}
    wanted = {q for q in args.questions.split(",") if q}

    def selected(version):
        return [k for k in key if k["version"] == version
                and (not wanted or k["id"] in wanted)
                and (not levels or k.get("level") in levels)]

    def earlier(item):
        return [k["expected_rows"] for k in key if k["id"] == item["id"]
                and k["version"] < item["version"]
                and k["expected_rows"] != item["expected_rows"]]

    results_path = os.path.join(out_dir, "results.jsonl")
    events_path = os.path.join(out_dir, "memory_events.jsonl")
    open(events_path, "w").close()
    total = sum(len(selected(v)) for v in versions)
    print(f"Questions: {os.path.basename(key_path)}  ({total} per system per pass)")
    if any(s in MEMORY_SYSTEMS for s in systems) and not any(
            k.get("role") == "feedback" for v in versions for k in selected(v)):
        print("WARNING: none of the selected questions is a feedback question, so the memory\n"
              "         systems will receive no corrections and will score like the baseline.\n"
              "         Use question_bank.json and include feedback questions such as 'active'.")
    records = []
    failures = [0]

    with open(results_path, "w") as out:
        def ask(system, version, item, memory, phase):
            rec = run_one(args, system, version, item, earlier(item), memory, phase)
            records.append(rec)
            out.write(json.dumps(rec) + "\n")
            out.flush()
            print(f"{system:<14} v{version} {phase:<7} L{item.get('level', '-')} "
                  f"{item['id']:<26} {rec['outcome']:<14} retries={rec['retries_used']} "
                  f"{rec['seconds']}s")
            failures[0] = failures[0] + 1 if rec["outcome"] == "agent_failure" else 0
            if failures[0] >= 3:
                raise SystemExit(
                    "\nStopped: the agent could not be reached three times in a row.\n"
                    f"Last error: {rec.get('failure_detail')}\n"
                    f"Agent URL: {args.agent_url}\n"
                    "No corrections were written for the failed questions.")
            if memory is not None:
                learn_from_error(args, memory, version, rec)
            return rec

        for system in systems:
            memory = Memory(system, out_dir, events_path) if system in MEMORY_SYSTEMS else None
            for version in versions:
                items = selected(version)
                first = {item["id"]: ask(system, version, item, memory, "test")
                         for item in items}
                if memory is None:
                    continue
                for item in items:
                    if (item.get("role") == "feedback" and not first[item["id"]]["correct"]
                            and first[item["id"]]["outcome"] != "agent_failure"):
                        give_feedback(args, memory, version, item, first[item["id"]])
                if not args.no_retest:
                    for item in items:
                        if item.get("role", "held_out") == "held_out":
                            ask(system, version, item, memory, "retest")
                active = sum(e["status"] == "active" for e in memory.entries)
                print(f"{system:<14} v{version} memory: {len(memory.entries)} notes, "
                      f"{active} active, {len(memory.entries) - active} retired")

    def table(title, phase, group_key, groups, label):
        rows = [r for r in records if r["phase"] == phase]
        if not rows:
            return
        print(f"\n{title}")
        print(f"{'system':<14}" + "".join(f"{label(g):>9}" for g in groups) + f"{'all':>9}")
        for system in systems:
            mine = [r for r in rows if r["system"] == system]
            if not mine:
                continue
            cells = []
            for g in groups:
                rs = [r for r in mine if r[group_key] == g]
                cells.append(f"{sum(r['correct'] for r in rs)}/{len(rs)}")
            cells.append(f"{sum(r['correct'] for r in mine)}/{len(mine)}")
            print(f"{system:<14}" + "".join(f"{c:>9}" for c in cells))

    lv = sorted({r["level"] for r in records if r["level"] is not None})
    table("Accuracy before feedback, by database version (correct / asked)",
          "test", "version", versions, lambda v: f"V{v}")
    table("Accuracy after feedback on held-out questions, by database version",
          "retest", "version", versions, lambda v: f"V{v}")
    if lv:
        table("Accuracy before feedback, by difficulty level", "test", "level", lv,
              lambda x: f"L{x}")
        table("Accuracy after feedback on held-out questions, by difficulty level",
              "retest", "level", lv, lambda x: f"L{x}")

    print(f"\n{'system':<14}{'stale':>8}{'retries':>9}{'avg chars':>11}{'avg secs':>10}")
    for system in systems:
        mine = [r for r in records if r["system"] == system]
        if mine:
            print(f"{system:<14}{sum(r['stale'] for r in mine):>8}"
                  f"{sum(r['retries_used'] for r in mine):>9}"
                  f"{round(sum(r['message_chars'] for r in mine) / len(mine)):>11}"
                  f"{round(sum(r['seconds'] for r in mine) / len(mine), 1):>10}")
    print(f"\nResults: {results_path}\nMemory files and events log are in {out_dir}")


if __name__ == "__main__":
    main()
