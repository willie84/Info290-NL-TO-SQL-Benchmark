#!/usr/bin/env python3
"""Read-only SQL query service for the INFO 290 retail text-to-SQL benchmark.

Runs one SELECT statement against one of the retail_vN.sqlite snapshots and
returns the rows or the database error. Standard library only.

It serves the snapshots in ./data (or --data-dir):

    python3 query_service.py

From n8n running in Docker, call it at http://host.docker.internal:8765

    POST /query   {"version": 3, "sql": "SELECT ...", "hint": true}
    GET  /health

Responses:
    {"ok": true,  "columns": [...], "rows": [[...]], "row_count": n, "truncated": false}
    {"ok": false, "error": "no such column: amount", "error_type": "OperationalError",
     "agent_error": "no such column: amount. Table orders has columns: ..."}

"agent_error" is the text to show the agent. With "hint": true (the default),
a "no such column" error adds the current columns of the tables the query
used, and a "no such table" error adds the table names. The agent only ever
sees this after its own query fails. Send "hint": false for the strict
errors-only condition, where agent_error is the bare database error.
"""
import argparse
import json
import os
import re
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_ROWS = 500
MAX_SECONDS = 3.0
MAX_BODY_BYTES = 100_000
VERSIONS = (1, 2, 3, 4)

ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}


def db_path(data_dir, version):
    return os.path.join(data_dir, f"retail_v{version}.sqlite")


def authorizer(action, arg1, arg2, db_name, trigger):
    """Allow plain reads of the benchmark tables and nothing else."""
    if action not in ALLOWED_ACTIONS:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_READ and arg1:
        name = arg1.lower()
        if name.startswith("sqlite_") or name.startswith("pragma_"):
            return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def open_readonly(path):
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=2)


def current_schema(path):
    """Tables and columns as they are now. Used only for the optional hint."""
    con = open_readonly(path)
    try:
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {t: [r[1] for r in con.execute(f'PRAGMA table_info("{t}")')]
                for t in tables}
    finally:
        con.close()


def hint_text(message, statement, schema):
    """One line the agent may see after its own query fails on a missing name.

    A missing column lists the current columns of the tables the query used.
    A missing table lists the table names only.
    """
    if "no such table" in message:
        return "Tables available: " + ", ".join(schema) + "."
    used = [t for t in schema if re.search(rf"(?i)\b{re.escape(t)}\b", statement)]
    return " ".join(f"Table {t} has columns: {', '.join(schema[t])}."
                    for t in (used or list(schema)))


def run_query(data_dir, version, sql, hint=True):
    if version not in VERSIONS:
        return {"ok": False, "error_type": "BadRequest",
                "error": f"version must be one of {list(VERSIONS)}"}
    if not isinstance(sql, str) or not sql.strip():
        return {"ok": False, "error_type": "BadRequest", "error": "sql is empty"}
    path = db_path(data_dir, version)
    if not os.path.exists(path):
        return {"ok": False, "error_type": "BadRequest",
                "error": f"retail_v{version}.sqlite not found in data folder"}

    statement = sql.strip().rstrip(";").strip()
    if not re.match(r"(?is)^\s*(select|with)\b", statement):
        return {"ok": False, "error_type": "NotAllowed",
                "error": "only a single SELECT statement is allowed"}

    con = open_readonly(path)
    started = time.monotonic()
    con.set_progress_handler(
        lambda: 1 if time.monotonic() - started > MAX_SECONDS else 0, 10_000)
    con.set_authorizer(authorizer)
    try:
        cur = con.execute(statement)
        columns = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(MAX_ROWS + 1)
        truncated = len(rows) > MAX_ROWS
        rows = [list(r) for r in rows[:MAX_ROWS]]
        return {"ok": True, "columns": columns, "rows": rows,
                "row_count": len(rows), "truncated": truncated}
    except sqlite3.Warning as exc:  # more than one statement
        return {"ok": False, "error_type": "NotAllowed", "error": str(exc)}
    except sqlite3.Error as exc:
        message = str(exc)
        if message == "interrupted":
            message = f"query took longer than {MAX_SECONDS:.0f} seconds"
        if "not authorized" in message or "prohibited" in message:
            result = {"ok": False, "error_type": "NotAllowed",
                      "error": "only read-only SELECT queries on the data tables are allowed"}
        else:
            result = {"ok": False, "error_type": type(exc).__name__, "error": message}
        result["agent_error"] = result["error"]
        if hint and re.search(r"no such (column|table)", message):
            schema = current_schema(path)
            result["schema_hint"] = schema
            result["agent_error"] = result["error"] + ". " + hint_text(message, statement, schema)
        return result
    finally:
        con.close()


class Handler(BaseHTTPRequestHandler):
    data_dir = "."

    def _send(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/health":
            found = [v for v in VERSIONS if os.path.exists(db_path(self.data_dir, v))]
            self._send(200, {"ok": True, "versions_found": found})
        else:
            self._send(404, {"ok": False, "error": "use POST /query or GET /health"})

    def do_POST(self):
        if self.path.split("?")[0] != "/query":
            self._send(404, {"ok": False, "error": "use POST /query"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > MAX_BODY_BYTES:
                self._send(413, {"ok": False, "error": "request too large"})
                return
            body = json.loads(self.rfile.read(length) or b"{}")
            version = int(body.get("version"))
            sql = body.get("sql")
            hint = bool(body.get("hint", True))
        except (ValueError, TypeError):
            self._send(400, {"ok": False, "error_type": "BadRequest",
                             "error": 'send JSON like {"version": 1, "sql": "SELECT ..."}'})
            return
        self._send(200, run_query(self.data_dir, version, sql, hint))

    def log_message(self, fmt, *args):
        print(f"{self.log_date_time_string()}  {fmt % args}")


def default_data_dir(here):
    """Use ./data next to this script when it exists, else the script's own folder."""
    data = os.path.join(here, "data")
    return data if os.path.exists(os.path.join(data, "retail_v1.sqlite")) else here


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data-dir", default=default_data_dir(here),
                        help="folder holding retail_vN.sqlite (default: ./data)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    Handler.data_dir = args.data_dir
    found = [v for v in VERSIONS if os.path.exists(db_path(args.data_dir, v))]
    print(f"Data folder: {args.data_dir}")
    print(f"Snapshots found: {found if found else 'NONE - check --data-dir'}")
    print(f"Listening on http://{args.host}:{args.port}  (Ctrl+C to stop)")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
