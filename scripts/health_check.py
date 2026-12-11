"""Health check script for CementIQ backend API and readiness dependencies."""

from __future__ import annotations

import sys
import urllib.request
import json


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    for path in ("/health", "/ready"):
        url = f"{base.rstrip('/')}{path}"
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                print(f"GET {url} -> {resp.status}: {body}")
        except Exception as exc:
            print(f"GET {url} -> FAILED: {exc}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

