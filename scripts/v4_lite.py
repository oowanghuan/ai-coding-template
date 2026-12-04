#!/usr/bin/env python3
"""Lite delivery handoff over the existing Store; use within reviewed isolation.

export-delivery --root PROJECT --input REQUEST prints a read-only JSON capture.
REQUEST contains registration, authorization and submission, each with the
original operation_id and exact payload used by v4_local.py. Preserve these
original requests; do not reconstruct an approval or submit a new operation.
The independent collector must freeze the exported bytes/binding and supply a
separately specified oracle and Gate. Export is not engineering acceptance.
"""
import argparse
import base64
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from framework.lite.delivery import extract_document_delivery, regular, strict_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['export-delivery'])
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--input', required=True, type=Path)
    args = parser.parse_args()
    request = strict_json(regular(args.input.absolute(), 1024 * 1024))
    extracted = extract_document_delivery(args.root, request)
    return dict(format='lite-delivery-export/1', binding=extracted['binding'],
        authority_sha256=extracted['authority_sha256'],
        content_base64=base64.b64encode(extracted['delivery_bytes']).decode(),
        evidence_level='synthetic_fixture', provider_live=False, engineering_accepted=False,
        acceptance_status='awaiting_independent_collector_and_gate', authority_written=False)


if __name__ == '__main__':
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({'error': str(error)}), file=sys.stderr)
        sys.exit(2)
