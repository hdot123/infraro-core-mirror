#!/usr/bin/env python3
"""Wrapper: delegates to infra_core.engine.droid_review.adapt_validated.

Matches the scripts/droid_review wrapper convention (engine copy is the
single source of truth; this stub lets the aggregate job invoke the
validated→findings adapter via the scripts/ path). Fail-closed contract:
the engine main()'s non-zero return codes (unreadable/non-JSON input,
invalid structure, usage error) must propagate — swallowing them makes
the aggregate job green on no/partial findings.
"""

import sys

from infra_core.engine.droid_review.adapt_validated import adapt_validated, main

__all__ = ["adapt_validated", "main"]

if __name__ == "__main__":
    sys.exit(main())
