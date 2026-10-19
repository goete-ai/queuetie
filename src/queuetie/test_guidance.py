"""Data-only testing guidance; never schedules, executes or certifies tests."""
from .errors import require

DECISIONS = frozenset({'inherit', 'required', 'not_needed'})
FIELDS = frozenset({'run_tests', 'new_tests', 'rationale'})
RATIONALE_MAX_BYTES = 4096


def validate(value, *, name='test_guidance', code='invalid_data'):
    require(type(value) is dict and set(value) <= FIELDS,
            f'{name}: expected an object with run_tests, new_tests and/or rationale', code=code)
    result = dict(value)
    for key in ('run_tests', 'new_tests'):
        if key in result:
            require(type(result[key]) is str and result[key] in DECISIONS,
                    f'{name}.{key}: choose inherit, required or not_needed', code=code)
    rationale = result.get('rationale')
    if 'rationale' in result:
        require(type(rationale) is str and len(rationale) <= RATIONALE_MAX_BYTES and
                bool(rationale.strip()) and '\0' not in rationale and
                not any(0xD800 <= ord(c) <= 0xDFFF for c in rationale),
                f'{name}.rationale: expected nonblank Unicode text without NUL', code=code)
        require(len(rationale.encode('utf-8')) <= RATIONALE_MAX_BYTES,
                f'{name}.rationale: exceeds {RATIONALE_MAX_BYTES} UTF-8 bytes', code=code)
    require(not any(result.get(key) == 'not_needed' for key in ('run_tests', 'new_tests')) or rationale is not None,
            f'{name}: not_needed requires a rationale', code=code)
    return result


def report(value):
    """Resolve only omission; inherit delegates to the runner, never a parent."""
    return dict(source='inherited' if value is None else 'task',
                run_tests=(value or {}).get('run_tests', 'inherit'),
                new_tests=(value or {}).get('new_tests', 'inherit'),
                rationale=(value or {}).get('rationale'))
