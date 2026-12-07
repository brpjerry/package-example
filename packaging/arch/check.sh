#!/usr/bin/env bash
set -euo pipefail

PACKAGE_EXAMPLE_BIN=/usr/bin/package-example \
    python -B -m unittest discover -s /usr/share/doc/package-example/tests -v
