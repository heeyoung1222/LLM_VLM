"""Explicit development rule reload. No HTTP control, image or token storage."""
import inspect
from pathlib import Path
from types import ModuleType


class GuidanceReloader:
    def __init__(self, path, state):
        self.path = Path(path)
        self.state = state
        self.module = None
        self.signature = None
        self.loads = 0
        self.rejections = 0
        self.last_result = 'waiting'

    def poll(self, *, force=False):
        try:
            stat = self.path.stat()
            signature = (stat.st_mtime_ns, stat.st_size)
        except OSError:
            signature = ('unavailable',)
        if not force and signature == self.signature:
            return False
        self.signature = signature
        try:
            # Compile exact source bytes, bypassing stale timestamp-based pyc.
            module = ModuleType('_phoneguide_live_adapter')
            module.__file__ = str(self.path)
            exec(compile(self.path.read_bytes(), str(self.path), 'exec'), module.__dict__)
            analyze = getattr(module, 'analyze_ios', None)
            diagnostics = getattr(module, 'get_diagnostics', None)
            if not callable(analyze) or not callable(diagnostics):
                raise ValueError('invalid adapter')
            inspect.signature(analyze).bind('goal', 'previous', 'image')
            inspect.signature(diagnostics).bind()
        except Exception:
            self.rejections += 1
            self.last_result = 'rejected'
            print('Guidance reload rejected; previous adapter retained.', flush=True)
            return False
        self.state.replace_analyzer(analyze, diagnostics)
        self.module = module
        self.loads += 1
        self.last_result = 'loaded'
        print('Guidance adapter reloaded; in-memory source and history preserved.', flush=True)
        return True

    def status(self):
        return {'enabled': True, 'loads': self.loads,
                'rejections': self.rejections, 'last_result': self.last_result}
