"""Sequential, offline-fixture evaluation; never starts a relay or controls a phone."""
import argparse
import base64
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys
from time import perf_counter
from unittest.mock import patch
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phone-guide'))
import ios_guidance as ios
import model_guidance as model


def text_only_request(request):
    if not isinstance(request, Request) or request.full_url != 'http://127.0.0.1:11434/api/chat':
        return request
    body = json.loads(request.data)
    for message in body.get('messages', []):
        message.pop('images', None)
    return Request(request.full_url, json.dumps(body).encode(), {k: v for k, v in request.headers.items() if k.lower() != 'content-length'}, method=request.get_method())


def grade(actual, expected):
    # Correct photo-choice wait is an answer, not an abstention.
    passed = actual.get('mode') == expected['mode']
    if 'step' in expected:
        passed = passed and actual.get('step') == expected['step']
    if 'target_region' in expected:
        box = actual.get('box')
        region = expected['target_region']
        passed = passed and isinstance(box, (list, tuple)) and len(box) == 4
        if passed:
            x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            passed = region[0] <= x <= region[2] and region[1] <= y <= region[3]
    if expected['mode'] not in ('point', 'confirm'):
        passed = passed and 'box' not in actual
    return bool(passed)


def evaluate(case, image, condition):
    original_infer, original_open = ios.infer_raw, model.urlopen
    counts = {'fallback_requested': 0, 'chat_requests': 0, 'chat_responses': 0, 'tags_requests': 0}

    def infer(*args, **kwargs):
        counts['fallback_requested'] += 1
        if condition == 'A':
            raise OSError('evaluation-only model disabled')
        return original_infer(*args, **kwargs)

    def open_request(request, *args, **kwargs):
        if isinstance(request, Request) and request.full_url == 'http://127.0.0.1:11434/api/chat':
            counts['chat_requests'] += 1
            if condition == 'C':
                request = text_only_request(request)
        if request == 'http://127.0.0.1:11434/api/tags':
            counts['tags_requests'] += 1
        response = original_open(request, *args, **kwargs)
        if isinstance(request, Request) and request.full_url == 'http://127.0.0.1:11434/api/chat':
            counts['chat_responses'] += 1
        return response

    started = perf_counter()
    error = None
    with ExitStack() as stack:
        stack.enter_context(patch.object(ios, 'infer_raw', side_effect=infer))
        stack.enter_context(patch.object(model, 'urlopen', side_effect=open_request))
        try:
            actual = ios.analyze_ios(case['goal'], case.get('previous', ''), image)
        except Exception as failure:
            actual = {'mode': 'error'}
            error = type(failure).__name__
    diagnostic = ios.get_diagnostics()
    return {'id': case['id'], 'condition': condition, 'passed': grade(actual, case['expected']),
            'expected_mode': case['expected']['mode'], 'mode': actual.get('mode'),
            'step': actual.get('step', ''), 'seconds': round(perf_counter() - started, 4),
            'reason': diagnostic.get('reason'), 'error_type': error, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--conditions', default='ABC')
    args = parser.parse_args()
    if not args.conditions or len(set(args.conditions)) != len(args.conditions) or set(args.conditions) - set('ABC'):
        parser.error('conditions must be unique members of ABC')
    if args.output.exists():
        parser.error('output exists; preserve previous measurements')
    dataset = json.loads(args.dataset.read_text(encoding='utf-8'))
    cases = dataset['cases']
    if not cases or len(cases) > 200:
        parser.error('bounded nonempty dataset required')
    images, seen = {}, set()
    for case in cases:
        if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', case['id']) or case['id'] in seen:
            parser.error('unique non-personal case ids required')
        seen.add(case['id'])
        if case['expected']['mode'] in ('point', 'confirm') and 'target_region' not in case['expected']:
            parser.error('point cases require annotated target_region')
        path = (args.dataset.parent / case['image']).resolve()
        path.relative_to(args.dataset.parent.resolve())
        if path.stat().st_size > 8_000_000:
            parser.error('image too large')
        images[case['id']] = base64.b64encode(path.read_bytes()).decode()
    # Prime OCR only; not a measured sample or a model warm-up.
    ios.recognize(images[cases[0]['id']])
    rows = []
    for index, case in enumerate(cases):
        order = args.conditions[index % len(args.conditions):] + args.conditions[:index % len(args.conditions)]
        for condition in order:
            rows.append(evaluate(case, images[case['id']], condition))
    summary = {}
    for condition in args.conditions:
        selected = [row for row in rows if row['condition'] == condition]
        summary[condition] = {'n': len(selected), 'passed': sum(row['passed'] for row in selected),
                              'unclear': sum(row['mode'] in ('unclear', 'error') for row in selected),
                              'chat_requests': sum(row['chat_requests'] for row in selected),
                              'chat_responses': sum(row['chat_responses'] for row in selected),
                              'fallback_cases': sum(row['fallback_requested'] > 0 for row in selected),
                              'model_timeouts': sum(row['reason'] == 'model_timeout' for row in selected),
                              'model_unavailable': sum(row['reason'] == 'model_unavailable' and condition != 'A' for row in selected),
                              'median_seconds': round(statistics.median(row['seconds'] for row in selected), 4)}
    report = {'dataset_kind': dataset['kind'], 'dataset_sha256': hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
              'image_sha256': {c['id']: hashlib.sha256(base64.b64decode(images[c['id']])).hexdigest() for c in cases},
              'conditions': {'A': 'OCR/rules only', 'B': 'same rules + image model fallback', 'C': 'same fallback with images omitted'},
              'limits': ['Small developer-authored fixtures, not an independent test set or device performance',
                         'Single pass; rotating order and OCR-only warm-up do not eliminate model cold-start bias',
                         'Safe unclear can be correct; do not equate passing with actionable guidance',
                         'No relay, network latency, PiP display or real task success measured'],
              'adapter_sha256': hashlib.sha256((ROOT / 'phone-guide/ios_guidance.py').read_bytes()).hexdigest(),
              'evaluator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'summary': summary, 'rows': rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
