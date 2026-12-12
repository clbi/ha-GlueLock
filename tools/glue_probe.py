#!/usr/bin/env python3
"""Probe the Glue Home REST API to see what data it returns for your lock(s).

Uses only the Python standard library (Python 3.9+).

Usage:
    python3 glue_probe.py                 # asks for Glue username/password, creates an API key
    python3 glue_probe.py --api-key KEY   # reuse an API key you already have
    python3 glue_probe.py --api-key KEY --operation lock     # also send a lock command
    python3 glue_probe.py --api-key KEY --operation unlock   # also send an unlock command

By default the script only reads data. It never stores your password.
The raw API responses are written to glue_probe_output.json (the API key is
not included) so they can be shared and used to design the integration.
"""

from __future__ import annotations

import argparse
import base64
import getpass
import json
import sys
import time
import urllib.error
import urllib.request

API_URL = "https://user-api.gluehome.com"
USER_AGENT = "ha-gluelock-probe/0.1"
SCOPES = ["locks.write", "locks.read", "events.read"]

# Endpoints we try to discover the event log. Only GET requests, so harmless.
EVENT_CANDIDATES = [
    "/v1/events",
    "/v1/locks/{id}/events",
    "/v1/locks/{id}/history",
]


def request(method: str, path: str, *, api_key: str | None = None,
            basic: tuple[str, str] | None = None, body: dict | None = None):
    """Return (status, parsed_json_or_text)."""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if api_key:
        headers["Authorization"] = f"Api-Key {api_key}"
    if basic:
        token = base64.b64encode(f"{basic[0]}:{basic[1]}".encode()).decode()
        headers["Authorization"] = f"Basic {token}"

    req = urllib.request.Request(API_URL + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            status, raw = resp.status, resp.read()
    except urllib.error.HTTPError as err:
        status, raw = err.code, err.read()
    text = raw.decode(errors="replace")
    try:
        return status, json.loads(text) if text else None
    except json.JSONDecodeError:
        return status, text


def create_api_key(username: str, password: str) -> str:
    status, data = request("POST", "/v1/api-keys", basic=(username, password),
                           body={"name": "home-assistant", "scopes": SCOPES})
    if status >= 300 or not isinstance(data, dict) or "apiKey" not in data:
        sys.exit(f"Could not create API key (HTTP {status}): {data}")
    return data["apiKey"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api-key", help="existing Glue API key")
    parser.add_argument("--operation", choices=["lock", "unlock"],
                        help="also send this command to the first lock (or --lock-id)")
    parser.add_argument("--lock-id", help="lock to use with --operation")
    parser.add_argument("--output", default="glue_probe_output.json")
    args = parser.parse_args()

    api_key = args.api_key
    if not api_key:
        username = input("Glue username (email): ").strip()
        password = getpass.getpass("Glue password: ")
        api_key = create_api_key(username, password)
        print("\nCreated a new API key. Save it somewhere safe, you can reuse it with --api-key:")
        print(f"  {api_key}\n")

    out: dict = {}

    status, locks = request("GET", "/v1/locks", api_key=api_key)
    out["GET /v1/locks"] = {"status": status, "body": locks}
    if status >= 300 or not isinstance(locks, list):
        print(json.dumps(out, indent=2, ensure_ascii=False))
        sys.exit(f"Listing locks failed (HTTP {status}).")

    print(f"Found {len(locks)} lock(s):")
    for lock in locks:
        print(f"  - {lock.get('description')!r} id={lock.get('id')} "
              f"battery={lock.get('batteryStatus')} connection={lock.get('connectionStatus')} "
              f"last={lock.get('lastLockEvent')}")

    for lock in locks:
        lock_id = lock.get("id")
        status, body = request("GET", f"/v1/locks/{lock_id}", api_key=api_key)
        out[f"GET /v1/locks/{lock_id}"] = {"status": status, "body": body}

    first_id = locks[0]["id"] if locks else None
    print("\nLooking for an event log endpoint:")
    for template in EVENT_CANDIDATES:
        if "{id}" in template and not first_id:
            continue
        path = template.format(id=first_id)
        status, body = request("GET", path, api_key=api_key)
        out[f"GET {path}"] = {"status": status, "body": body}
        print(f"  {path}: HTTP {status}")

    if args.operation:
        lock_id = args.lock_id or first_id
        if not lock_id:
            sys.exit("No lock to operate on.")
        print(f"\nSending '{args.operation}' to {lock_id} ...")
        status, op = request("POST", f"/v1/locks/{lock_id}/operations",
                             api_key=api_key, body={"type": args.operation})
        out[f"POST /v1/locks/{lock_id}/operations"] = {"status": status, "body": op}
        if status < 300 and isinstance(op, dict) and op.get("id"):
            for _ in range(30):
                time.sleep(2)
                status, op = request("GET", f"/v1/locks/{lock_id}/operations/{op['id']}",
                                     api_key=api_key)
                print(f"  status: {op.get('status') if isinstance(op, dict) else op}")
                if not isinstance(op, dict) or op.get("status") != "pending":
                    break
            out[f"GET /v1/locks/{lock_id}/operations/<id>"] = {"status": status, "body": op}
        else:
            print(f"  failed: HTTP {status} {op}")

    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False, default=str)
    print(f"\nRaw responses written to {args.output} (no API key or password in it).")


if __name__ == "__main__":
    main()
