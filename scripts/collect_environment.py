"""Record reproducibility metadata without identities, credentials or screenshots."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
from urllib.request import urlopen


def windows_hardware():
    if platform.system() != 'Windows':
        return {'status': 'automatic hardware collection is Windows-only'}
    command = """[Console]::OutputEncoding=[Text.UTF8Encoding]::new(); $c=Get-CimInstance Win32_ComputerSystem;
    @{cpu=@(Get-CimInstance Win32_Processor | ForEach-Object Name);
      gpu=@(Get-CimInstance Win32_VideoController | ForEach-Object Name);
      ram_gib=[math]::Round($c.TotalPhysicalMemory/1GB,1);
      os_caption=(Get-CimInstance Win32_OperatingSystem).Caption} | ConvertTo-Json -Compress"""
    result = subprocess.run(['powershell.exe', '-NoProfile', '-Command', command],
                            capture_output=True, timeout=30)
    return json.loads(result.stdout.decode('utf-8', errors='replace')) if result.returncode == 0 else {'status': 'unavailable'}


def model_metadata(binary_override=None):
    root = Path(os.environ.get('OLLAMA_MODELS', str(Path.home() / '.ollama/models')))
    path = root / 'manifests/registry.ollama.ai/library/qwen3.5/2b'
    result = {'tag': 'qwen3.5:2b', 'manifest_status': 'not found'}
    if path.is_file():
        raw = path.read_bytes()
        manifest = json.loads(raw)
        result.update(manifest_status='offline file observed',
                      local_manifest_sha256=hashlib.sha256(raw).hexdigest(),
                      layers=[{key: layer.get(key) for key in ('mediaType', 'digest', 'size')}
                              for layer in manifest.get('layers', [])])
    result['interpretation'] = 'Current local manifest only; not proof of the model loaded during earlier device tests'
    try:
        with urlopen('http://127.0.0.1:11434/api/version', timeout=2) as response:
            result['running_server_version'] = json.load(response).get('version')
    except Exception:
        result['running_server_version'] = None
    binary = binary_override or shutil.which('ollama')
    if not binary and platform.system() == 'Windows':
        local = Path(os.environ.get('LOCALAPPDATA', ''))
        candidates = [local / 'Programs/Ollama/ollama.exe']
        binary = next((str(p) for p in candidates if p.is_file()), None)
    if binary:
        output = subprocess.run([binary, '--version'], capture_output=True, text=True, timeout=10)
        # Keep only version tokens, never filesystem paths or arbitrary CLI output.
        import re
        matches = re.findall(r'\b\d+\.\d+\.\d+\b', output.stdout + output.stderr)
        result['version_command_tokens'] = sorted(set(matches))
        client = re.search(r'client version is\s+(\d+\.\d+\.\d+)', output.stdout + output.stderr)
        result['explicit_client_version'] = client.group(1) if client else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recorded-on', required=True, help='Observation date YYYY-MM-DD')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--ollama-bin', type=Path, help='Optional local CLI path; path is not recorded')
    args = parser.parse_args()
    from datetime import date
    date.fromisoformat(args.recorded_on)
    packages = {}
    for name in ('Pillow', 'rapidocr', 'onnxruntime', 'numpy', 'opencv-python-headless'):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    data = {'recorded_on': args.recorded_on, 'scope': 'Current PC observation, not a reconstruction of earlier test conditions',
            'python': platform.python_version(), 'os': platform.system(), 'os_version': platform.version(),
            'architecture': platform.machine(), 'hardware': windows_hardware(), 'packages': packages,
            'ollama': model_metadata(str(args.ollama_bin) if args.ollama_bin else None), 'historical_device_test': {
                'device': 'iPhone 16 (user-confirmed)', 'ios_version': None, 'kakaotalk_version': None,
                'model_digest_at_test': None, 'note': 'Not recorded; do not infer from current PC metadata'}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print('Saved allowlisted environment metadata; no device identifiers or secrets collected')


if __name__ == '__main__':
    main()
