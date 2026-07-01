#!/usr/bin/env python3
"""Load demo tenant with rich mock hiring data."""

from __future__ import annotations

import asyncio
import json
import os
import sys

# Allow running from backend/ with `python scripts/seed_demo.py`.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app.services.demo_seed import seed_demo  # noqa: E402


async def main() -> None:
    force = os.getenv("FORCE_RESEED", "").lower() in {"1", "true", "yes"}
    result = await seed_demo(force=force)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
