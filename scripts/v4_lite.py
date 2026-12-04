#!/usr/bin/env python3
"""Lite delivery handoff over the existing Store; use within reviewed isolation.

export-delivery --root PROJECT --input REQUEST prints a read-only JSON capture.
REQUEST contains registration, authorization and submission, each with the
original operation_id and exact payload used by v4_local.py. Preserve these
original requests; do not reconstruct an approval or submit a new operation.
The independent collector must freeze the exported bytes/binding and supply a
separately specified oracle and Gate. Export is not engineering acceptance.

prepare-quality --root PROJECT --input REQUEST prints existing quality-plan/1.
REQUEST is lite-quality-request/1 with original delivery operation requests and
the reviewed quality helper inputs; see docs/v4/LITE_QUALITY_CLI.md. Preserve the
input file as provenance. This command neither creates review pins nor launches
the collector, and refuses a capsule that differs from the current delivery.
"""
import argparse
import base64
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from framework.lite.delivery import extract_document_delivery, regular, strict_json
from framework.lite.quality_handoff import prepare_quality_plan


def prepare_quality(root, request):
    if (type(request) is not dict or set(request) != {'format', 'delivery', 'quality'}
            or request['format'] != 'lite-quality-request/1'):
        raise ValueError('exact lite-quality-request/1 fields required')
    quality = request['quality']
    if type(quality) is not dict or set(quality) != {
            'trusted_root', 'scratch_root', 'run_id', 'capsule', 'oracle', 'reviewed', 'python_version'}:
        raise ValueError('exact reviewed quality helper inputs required')
    captured = extract_document_delivery(root, request['delivery'])

    def check_capsule():
        source = Path(quality['trusted_root']) / 'subject'
        binding = strict_json(regular(source / 'delivery-binding.json', 65536))
        if (binding != captured['binding']
                or regular(source / 'artifact.txt', 65536) != captured['delivery_bytes']):
            raise ValueError('frozen capsule differs from current original delivery')

    check_capsule()
    plan = prepare_quality_plan(**quality)
    if extract_document_delivery(root, request['delivery']) != captured:
        raise ValueError('current delivery changed during quality preparation')
    check_capsule()
    if prepare_quality_plan(**quality) != plan:
        raise ValueError('reviewed quality plan changed during preparation')
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['export-delivery', 'prepare-quality'])
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--input', required=True, type=Path)
    args = parser.parse_args()
    request = strict_json(regular(args.input.absolute(), 1024 * 1024))
    if args.action == 'prepare-quality':
        return prepare_quality(args.root, request)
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
