#!/usr/bin/env python3
"""Entry point: python3 scan.py IMAGE [IMAGE...]  (see armv6scan/scan.py)."""
import sys

from armv6scan.scan import main

sys.exit(main())
