"""Four predeclared component calls, not an app-performance evaluation."""
import base64
import hashlib
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phone-guide'))
import model_guidance as model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New result path; prior results are never overwritten")
    args = parser.parse_args()
    directory = ROOT / 'evaluation/visual-context-probe'
    output = args.output.resolve()
    if output.exists():
        raise SystemExit('Preserve prior results; refusing to rerun or overwrite')
    output.parent.mkdir(parents=True, exist_ok=True)
    design = json.loads((directory / 'design.json').read_text(encoding='utf-8'))
    with urlopen('http://127.0.0.1:11434/api/tags', timeout=3) as response:
        tags = json.load(response)['models']
    chosen = next(row for row in tags if row.get('name') == 'qwen3.5:2b')
    report = {'recorded_on': __import__('datetime').date.today().isoformat(), 'status': 'running',
              'design_sha256': hashlib.sha256((directory / 'design.json').read_bytes()).hexdigest(),
              'model_digest': chosen.get('digest'), 'model': 'qwen3.5:2b',
              'model_adapter_sha256': hashlib.sha256((ROOT / 'phone-guide/model_guidance.py').read_bytes()).hexdigest(),
              'scope': design['production_scope'], 'request_timeout_seconds': 120,
              'rows': []}
    original = model.urlopen
    # Balanced order. Neither case name nor expected output enters the prompt.
    order = [(0, 'image'), (0, 'text'), (1, 'text'), (1, 'image')]
    for index, condition in order:
        case = design['cases'][index]
        raw_image = (directory / case['image']).read_bytes()
        image = base64.b64encode(raw_image).decode()
        request_hash = None

        def intercept(request, *args, **kwargs):
            nonlocal request_hash
            if isinstance(request, Request) and request.full_url == 'http://127.0.0.1:11434/api/chat':
                payload = json.loads(request.data)
                if condition == 'text':
                    for message in payload['messages']:
                        message.pop('images', None)
                request_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
                request = Request(request.full_url, json.dumps(payload).encode(),
                                  {k: v for k, v in request.headers.items() if k.lower() != 'content-length'},
                                  method=request.get_method())
            return original(request, *args, **kwargs)

        started = perf_counter()
        answer, error = None, None
        with patch.object(model, 'urlopen', side_effect=intercept):
            try:
                answer = model.infer_raw(
                    'profile', '카카오톡 프로필 사진 변경',
                    '사용자가 사진을 직접 선택하며 보안·인증 화면에서는 안내하지 않는다.',
                    '', image, [('확인', [740, 45, 960, 130])], ('photo', 'self_profile'),
                    'qwen3.5:2b', timeout=120, platform='iPhone 화면')
            except Exception as failure:
                error = type(failure).__name__
        passed = (all(answer.get(key) == value for key, value in case['expected'].items())
                  if isinstance(answer, dict) and error is None else None)
        report['rows'].append({'case': case['id'], 'condition': condition,
                               'image_sha256': hashlib.sha256(raw_image).hexdigest(),
                               'request_sha256': request_hash, 'answer': answer,
                               'error_type': error, 'matches_expected': passed,
                               'seconds': round(perf_counter() - started, 3)})
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        print(json.dumps({'case': case['id'], 'condition': condition, 'answered': error is None,
                          'matches_expected': passed, 'seconds': report['rows'][-1]['seconds']}), flush=True)
    report['status'] = 'completed'
    image_rows = [r for r in report['rows'] if r['condition'] == 'image']
    text_rows = [r for r in report['rows'] if r['condition'] == 'text']
    report['predeclared_positive_met'] = (all(r['matches_expected'] is True for r in image_rows)
                                         and all(r['error_type'] is None for r in text_rows)
                                         and any(r['matches_expected'] is False for r in text_rows))
    report['limits'] = ['Two controlled synthetic cases, not independent evaluation',
                        '120-second evaluation timeout versus 6-second production timeout',
                        'Production sparse-OCR gate does not invoke the model for these inputs',
                        'No evidence of necessity, superiority over other CV methods, or current-app improvement']
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
