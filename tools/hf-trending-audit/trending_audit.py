#!/usr/bin/env python3
"""Alias entry point: the implementation lives in hf_trending_audit.py."""
import sys

from hf_trending_audit import *  # noqa: F401,F403
from hf_trending_audit import main

if __name__ == "__main__":
    sys.exit(main())
