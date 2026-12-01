#!/usr/bin/env python3
"""Ask the NL-TO-SQL agent questions in plain English and see the answer.

Needs query_service.py running in another terminal tab. Then:

    python3 ask.py                 # asks against version 1 of the database
    python3 ask.py --version 3     # asks against version 3

Type a question and press Enter. Type "v2" (or v1, v3, v4) to switch database
version, and "quit" to stop. Each question starts a fresh agent session.
"""
import argparse
import json
import os
import re
import ssl
import urllib.error
import urllib.request
import uuid

REPORTING_DATE = "2026-11-25"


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


def extract_sql(text):
    blocks = re.findall(r"```(?:sql)?\s*(.*?)```", text or "", flags=re.S | re.I)
    return (blocks[-1] if blocks else (text or "")).strip().rstrip(";").strip()


def print_table(columns, rows):
    cells = [[str(c) for c in columns]] + [["" if v is None else str(v) for v in r] for r in rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(columns))]
    for n, row in enumerate(cells):
        print("  " + "  ".join(v.ljust(w) for v, w in zip(row, widths)))
        if n == 0:
            print("  " + "  ".join("-" * w for w in widths))


def ask(args, version, question):
    session_id = f"ask-{uuid.uuid4().hex[:10]}"
    message = f"QUESTION: {question}\nREPORTING_DATE: {REPORTING_DATE}"
    for attempt in range(args.retries + 1):
        print("  thinking..." if attempt == 0 else "  fixing the query...")
        reply = post_json(args.agent_url, {"session_id": session_id, "message": message},
                          args.agent_timeout)
        sql = extract_sql(reply.get("text"))
        print(f"\n  SQL:\n    " + sql.replace("\n", "\n    "))
        if not sql or sql.lstrip().startswith("--"):
            return
        try:
            result = post_json(args.query_url, {"version": version, "sql": sql, "hint": True}, 30)
        except (urllib.error.URLError, OSError):
            print("\n  The query service did not answer. Check that query_service.py is "
                  "still running in its own terminal tab\n  (not stopped with Ctrl+Z), "
                  "then ask again.")
            return
        if result.get("ok"):
            print(f"\n  Answer (database version {version}):")
            print_table(result["columns"], result["rows"])
            if result.get("truncated"):
                print("  (first 500 rows shown)")
            return
        error = result.get("agent_error") or result.get("error")
        print(f"\n  Database error: {error}")
        message = f"ERROR: {error}\nYour previous query was:\n{sql}"
    print("  Gave up after the allowed retries.")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--version", type=int, default=1, choices=[1, 2, 3, 4])
    p.add_argument("--retries", type=int, default=2)
    p.add_argument("--agent-url", default=os.environ.get("NL2SQL_AGENT_URL",
                                          "http://localhost:5678/webhook/nl2sql-ask"),
                   help="n8n webhook for the agent (or set NL2SQL_AGENT_URL)")
    p.add_argument("--query-url", default="http://127.0.0.1:8765/query")
    p.add_argument("--agent-timeout", type=int, default=600)
    args = p.parse_args()

    version = args.version
    print(f"Ask a question about the retail data (database version {version}).")
    print('Type v1, v2, v3 or v4 to switch version, or "quit" to stop.\n')
    while True:
        try:
            question = input(f"[v{version}] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not question:
            continue
        if question.lower() in ("quit", "exit", "q"):
            break
        if re.fullmatch(r"v[1-4]", question.lower()):
            version = int(question[1])
            print(f"  Now using database version {version}.\n")
            continue
        try:
            ask(args, version, question)
        except (urllib.error.URLError, OSError) as exc:
            print(f"  Could not reach the agent in n8n: {exc}. "
                  "Check that n8n is running and the workflow is published.")
        print()


if __name__ == "__main__":
    main()
