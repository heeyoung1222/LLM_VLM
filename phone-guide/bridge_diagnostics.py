"""Allowlisted bridge telemetry. Never proof that a cursor physically arrived."""
import uuid

FIELDS = {'version', 'session_id', 'sequence', 'connected', 'calibrated', 'host_count',
          'phase', 'command_id', 'attempted_reports', 'queued_reports', 'rejected_reports'}
PHASES = {'idle', 'needs_calibration', 'disconnected', 'stopped', 'server_error',
          'expired', 'cancelled', 'moving', 'queued', 'manual'}


def validate_snapshot(data):
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ValueError('invalid diagnostics fields')
    if data['version'] != '0.2' or (not isinstance(data['phase'], str) or data['phase'] not in PHASES):
        raise ValueError('invalid diagnostics version or phase')
    session = data['session_id']
    if not isinstance(session, str) or len(session) != 36:
        raise ValueError('invalid diagnostics session')
    try:
        if str(uuid.UUID(session)) != session.lower():
            raise ValueError('invalid diagnostics session')
    except (ValueError, AttributeError):
        raise ValueError('invalid diagnostics session') from None
    if type(data['sequence']) is not int or not 1 <= data['sequence'] <= 9007199254740991:
        raise ValueError('invalid diagnostics sequence')
    if any(type(data[k]) is not bool for k in ('connected', 'calibrated')):
        raise ValueError('invalid diagnostics flag')
    if type(data['host_count']) is not int or not 0 <= data['host_count'] <= 128:
        raise ValueError('invalid diagnostics host count')
    if data['connected'] != (data['host_count'] == 1) or (data['calibrated'] and not data['connected']):
        raise ValueError('inconsistent diagnostics connection')
    cmd = data['command_id']
    if not isinstance(cmd, str) or len(cmd) > 64 or any(c not in '0123456789abcdef' for c in cmd):
        raise ValueError('invalid diagnostics command')
    for key in ('attempted_reports', 'queued_reports', 'rejected_reports'):
        if type(data[key]) is not int or not 0 <= data[key] <= 1000000000:
            raise ValueError('invalid diagnostics counter')
    if data['attempted_reports'] != data['queued_reports'] + data['rejected_reports']:
        raise ValueError('inconsistent diagnostics counters')
    return dict(data)
