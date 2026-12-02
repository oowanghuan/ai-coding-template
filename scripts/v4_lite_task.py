#!/usr/bin/env python3
"""Draft a Lite document task from goal, literal paths and acceptance criteria.

Use only within the reviewed execution boundary. Prints a proposal; does not
initialize a project, change its authority, grant rights or start a Worker.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from framework.core.protocol import load_json
from framework.local.intake import plan_document_task


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--request', required=True, type=Path)
    args = parser.parse_args()
    if args.request.stat().st_size > 65536:
        raise ValueError('request exceeds 64 KiB')
    return plan_document_task(args.root, load_json(args.request))


if __name__ == '__main__':
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as error:
        print(json.dumps({'error': str(error)}), file=sys.stderr)
        sys.exit(2)
