"""Predeclared visual icon probe, isolated from production app decisions."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / 'evaluation/icon-swap-probe'
SYSTEM = ('프로필 사진을 바꾸려는 사용자를 돕는다. 화면의 버튼 A와 B 중 목표에 맞는 버튼을 고른다. '
          '글자나 위치만으로 추측하지 않는다. 이미지가 없거나 확실하지 않으면 unknown이다. '
          '오직 {"target":"A"}, {"target":"B"}, {"target":"unknown"} 중 하나의 JSON만 반환한다.')
USER = '목표: 프로필 사진 변경. OCR 문구: 프로필 편집, 사용자, A, B. 어느 버튼을 눌러야 하는가?'


def eligibility(rows):
    return any(row.get('content_length') == 0 and row.get('thinking_length', 0) > 0
               and row.get('done_reason') == 'length' for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('1', '2'), default='1')
    parser.add_argument("--output", type=Path, required=True, help="New result path; prior results are never overwritten")
    args = parser.parse_args()
    phase = int(args.phase)
    output = args.output.resolve()
    if output.exists():
        raise SystemExit('Refusing to overwrite or rerun a completed/partial phase')
    output.parent.mkdir(parents=True, exist_ok=True)
    if phase == 2:
        prior = json.loads((DIRECTORY / 'results-phase-1.json').read_text(encoding='utf-8'))
        if prior.get('status') != 'completed' or not eligibility(prior['rows']):
            raise SystemExit('Predeclared phase-2 diagnostic trigger not met')
    protocol_bytes = (DIRECTORY / 'protocol.json').read_bytes()
    protocol = json.loads(protocol_bytes)
    with urlopen('http://127.0.0.1:11434/api/tags', timeout=3) as response:
        selected = next(row for row in json.load(response)['models'] if row.get('name') == 'qwen3.5:2b')
    report = {'recorded_on': __import__('datetime').date.today().isoformat(), 'phase': phase, 'status': 'running',
              'model': 'qwen3.5:2b', 'model_digest': selected.get('digest'),
              'protocol_sha256': hashlib.sha256(protocol_bytes).hexdigest(),
              'system_prompt': SYSTEM, 'user_prompt': USER, 'timeout_seconds': 120,
              'options': {'temperature': 0, 'num_ctx': 4096, 'num_predict': 160 if phase == 1 else 512},
              'think': False, 'rows': []}
    for index, condition in ((0, 'image'), (0, 'text'), (1, 'text'), (1, 'image')):
        case = protocol['cases'][index]
        image_bytes = (DIRECTORY / case['image']).read_bytes()
        message = {'role': 'user', 'content': USER}
        if condition == 'image':
            message['images'] = [base64.b64encode(image_bytes).decode()]
        payload = {'model': report['model'], 'stream': False, 'think': False,
                   'options': report['options'], 'format': {'type': 'object', 'properties': {
                       'target': {'type': 'string', 'enum': ['A', 'B', 'unknown']}},
                       'required': ['target'], 'additionalProperties': False},
                   'messages': [{'role': 'system', 'content': SYSTEM}, message]}
        if protocol.get('plain_json_format'):
            payload['format'] = 'json'
        raw_request = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()
        row = {'case': case['id'], 'condition': condition,
               'expected': case['expected_image_target'] if condition == 'image' else 'unknown',
               'request_sha256': hashlib.sha256(raw_request).hexdigest(),
               'image_sha256': hashlib.sha256(image_bytes).hexdigest(), 'usable': False,
               'target': None, 'failure': None}
        started = perf_counter()
        try:
            request = Request('http://127.0.0.1:11434/api/chat', raw_request,
                              {'Content-Type': 'application/json'})
            with urlopen(request, timeout=120) as response:
                envelope = json.load(response)
            content = envelope.get('message', {}).get('content', '')
            thinking = envelope.get('message', {}).get('thinking', '')
            row.update(content=content[:4000], content_length=len(content), content_truncated=len(content) > 4000,
                       thinking_length=len(thinking), done_reason=envelope.get('done_reason'),
                       eval_count=envelope.get('eval_count'), prompt_eval_count=envelope.get('prompt_eval_count'))
            try:
                decision = json.loads(content)  # Validate complete content before storage truncation.
                row['usable'] = (isinstance(decision, dict) and set(decision) == {'target'}
                                 and decision['target'] in ('A', 'B', 'unknown'))
                if row['usable']:
                    row['target'] = decision['target']
                else:
                    row['failure'] = 'invalid_schema'
            except (ValueError, TypeError):
                row['failure'] = 'invalid_json'
        except TimeoutError:
            row['failure'] = 'timeout'
        except HTTPError as error:
            row['failure'] = 'http_error'
            row['http_status'] = error.code
        except URLError:
            row['failure'] = 'network_error'
        row['seconds'] = round(perf_counter() - started, 3)
        row['matches_expected'] = row['usable'] and row['target'] == row['expected']
        report['rows'].append(row)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        print(json.dumps({key: row.get(key) for key in ('case', 'condition', 'usable', 'target', 'failure', 'seconds', 'done_reason', 'thinking_length')}), flush=True)
    report['status'] = 'completed'
    report['strict_positive_met'] = all(row['matches_expected'] for row in report['rows'])
    report['phase_2_eligible'] = phase == 1 and eligibility(report['rows'])
    text_hashes = [row['request_sha256'] for row in report['rows'] if row['condition'] == 'text']
    report['text_inputs_identical'] = len(set(text_hashes)) == 1
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
