"""Optional label-selected scheduling policy (44.02).

`[planning]` may declare ordered priority bands and weighted categories. Bands
have strict precedence. Ordered first-match label rules assign each work unit to
a category (a joint unit by the union of its members' labels), and within one
band and release slice the forecast chooses the category furthest below its
weighted share of a bounded window of recently completed units.

The window is the only retained scheduling state. `done` appends a unit once,
when its last member completes; `reopen` removes it. Each entry keeps the
category the unit had when completed. It is advisory: a missing window starts
balancing from empty, and an invalid one is reported and then ignored, never
refused, so losing it cannot block the tracker.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import re

from .catalogue import ID
from .errors import TaskError, require
from .labels import normalize_labels

NAME = re.compile(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*')
ORDERS = ('priority', 'release')
FIELDS = {'order', 'bands', 'categories', 'rules', 'fallback', 'window'}
WINDOW_LIMIT = 1000  # entries; also bounds the total weight, so every share fits one window
WEIGHT_LIMIT = 1000
DEFAULT_WINDOW_FACTOR = 4
PREDICATES = ('all', 'any', 'none')


def _name(value, what):
    require(isinstance(value, str) and NAME.fullmatch(value), f'planning {what} name must be lowercase kebab-case')
    return value


def _table_list(value, what):
    require(isinstance(value, list) and value and all(isinstance(row, dict) for row in value),
            f'planning {what} must be a nonempty array of tables')
    return value


def validate_settings(value):
    """Normalized `[planning]` table: always `order`, plus the declared policy fields."""
    require(isinstance(value, dict) and set(value) <= FIELDS, 'unknown planning policy fields')
    order = value.get('order', 'priority')
    require(isinstance(order, str) and order in ORDERS, 'planning order must be priority or release')
    result = {'order': order}
    if 'bands' in value:
        bands, names, limit = [], set(), -1
        rows = _table_list(value['bands'], 'bands')
        for index, row in enumerate(rows):
            require(set(row) <= {'name', 'max_priority'} and 'name' in row, 'planning bands need a name and optional max_priority')
            name = _name(row['name'], 'band')
            require(name not in names, f'duplicate planning band {name}')
            names.add(name)
            last = index == len(rows) - 1
            if last:
                require('max_priority' not in row, f'{name}: the last planning band takes every remaining priority; omit max_priority')
                bands.append({'name': name})
            else:
                bound = row.get('max_priority')
                require(type(bound) is int and bound > limit,
                        f'{name}: max_priority must be an integer above the previous band\'s')
                limit = bound
                bands.append({'name': name, 'max_priority': bound})
        result['bands'] = bands
    if 'categories' in value:
        categories, names = [], set()
        for row in _table_list(value['categories'], 'categories'):
            require(set(row) == {'name', 'weight'}, 'planning categories need exactly a name and a weight')
            name = _name(row['name'], 'category')
            require(name not in names, f'duplicate planning category {name}')
            names.add(name)
            require(type(row['weight']) is int and 1 <= row['weight'] <= WEIGHT_LIMIT,
                    f'{name}: weight must be an integer from 1 to {WEIGHT_LIMIT}')
            categories.append({'name': name, 'weight': row['weight']})
        result['categories'] = categories
        total = sum(c['weight'] for c in categories)
        require(total <= WINDOW_LIMIT,
                f'planning category weights total {total}; at most {WINDOW_LIMIT} fit one completion window')
        require('fallback' in value, 'planning categories need a fallback category for unmatched work')
        require(value['fallback'] in names, 'planning fallback must name a declared category')
        result['fallback'] = value['fallback']
        rules = []
        for row in (_table_list(value['rules'], 'rules') if 'rules' in value else []):
            require(set(row) <= {'category', *PREDICATES} and 'category' in row,
                    'planning rules need a category and all, any or none label lists')
            require(row['category'] in names, f'planning rule names unknown category {row["category"]!r}')
            rule = {'category': row['category']}
            for key in PREDICATES:
                if key in row:
                    rule[key] = normalize_labels(row[key], code='invalid_arguments')
            require(any(rule.get(key) for key in PREDICATES), 'a planning rule needs a nonempty all, any or none list')
            rules.append(rule)
        result['rules'] = rules
        if 'window' in value:
            window = value['window']
            require(type(window) is int and 1 <= window <= WINDOW_LIMIT,
                    f'planning window must be an integer from 1 to {WINDOW_LIMIT}')
            # A shorter window cannot hold every category's share, so balancing degenerates (44.05).
            require(window >= total, f'planning window must be at least the total category weight ({total})')
            result['window'] = window
    else:
        require(not {'rules', 'fallback', 'window'} & set(value),
                'planning rules, fallback and window need declared categories')
    return result


def read_preview(path):
    """The `[planning]` table of a preview TOML file; nothing else may be in it."""
    import tomllib
    try:
        data = tomllib.loads(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError) as error:
        raise TaskError(f'{path}: cannot read planning policy preview ({error.__class__.__name__})') from error
    except tomllib.TOMLDecodeError as error:
        raise TaskError(f'{path}: invalid TOML planning policy preview') from error
    require(set(data) == {'planning'} and isinstance(data['planning'], dict),
            f'{path}: a planning policy preview contains only a [planning] table', code='invalid_arguments')
    return data['planning']


def settings_toml(settings):
    """The `[planning]` table for Config.text(); empty for the default policy."""
    if settings == {'order': 'priority'}:
        return ''
    lines = ['', '[planning]', 'order = ' + json.dumps(settings['order'])]
    for key in ('fallback', 'window'):
        if key in settings:
            lines.append(f'{key} = {json.dumps(settings[key])}')
    for table in ('bands', 'categories', 'rules'):
        for row in settings.get(table, ()):
            lines += ['', f'[[planning.{table}]]', *(f'{k} = {json.dumps(v, ensure_ascii=False)}' for k, v in row.items())]
    return '\n'.join(lines) + '\n'


def scheduled(settings):
    return bool(settings.get('bands') or settings.get('categories'))


def digest(settings):
    canonical = json.dumps(settings, sort_keys=True, ensure_ascii=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def window_limit(settings):
    categories = settings.get('categories', ())
    return settings.get('window', min(DEFAULT_WINDOW_FACTOR * sum(c['weight'] for c in categories), WINDOW_LIMIT))


def band(settings, priority):
    """(index, name) of the first band whose max_priority admits this priority."""
    bands = settings['bands']
    for index, row in enumerate(bands):
        if 'max_priority' not in row or priority <= row['max_priority']:
            return index, row['name']


def matches(rule, labels):
    return (set(rule.get('all', ())) <= labels and (not rule.get('any') or bool(labels & set(rule['any'])))
            and not labels & set(rule.get('none', ())))


def classify(settings, labels):
    """(category, rule number or None for the fallback): the first matching rule wins."""
    labels = set(labels)
    for number, rule in enumerate(settings['rules'], 1):
        if matches(rule, labels):
            return rule['category'], number
    return settings['fallback'], None


def unit_category(settings, tracker, key):
    """A unit's (category, rule): every member's labels, completed or not, so it never changes midway."""
    return classify(settings, {label for ident in tracker.units[key] for label in tracker.tasks[ident].labels})


def _covers(earlier, later):
    """Every label set matching `later` also matches `earlier`."""
    every, some, never = (set(later.get(k, ())) for k in PREDICATES)
    return (set(earlier.get('all', ())) <= every and set(earlier.get('none', ())) <= never and
            (not earlier.get('any') or bool(set(earlier['any']) & every) or bool(some) and some <= set(earlier['any'])))


def rule_warnings(settings):
    """Rules that can never match: contradictory, or always matched first by an earlier rule."""
    warnings = []
    rules = settings.get('rules', ())
    for number, rule in enumerate(rules, 1):
        every, some, never = (set(rule.get(k, ())) for k in PREDICATES)
        if every & never or some and some <= never:
            warnings.append(f'planning rule {number} ({rule["category"]}) can never match: its labels contradict')
            continue
        earlier = next((n for n, other in enumerate(rules[:number - 1], 1) if _covers(other, rule)), None)
        if earlier is not None:
            warnings.append(f'planning rule {number} ({rule["category"]}) can never match: '
                            f'rule {earlier} ({rules[earlier - 1]["category"]}) always matches first')
    return warnings


def scheduling_warnings(tracker):
    """`check` warnings: unreachable rules, and a retained window that will be ignored."""
    settings = tracker.config.planning
    rows = [dict(code='unreachable-planning-rule', message=text) for text in rule_warnings(settings)]
    if 'scheduling' in tracker.state and retained(tracker.state)[1] == 'invalid':
        rows.append(dict(code='invalid-scheduling-window', message=INVALID_WINDOW))
    return rows


def _valid_window(value):
    if not (isinstance(value, dict) and set(value) == {'policy', 'window'} and isinstance(value['policy'], str)
            and re.fullmatch(r'[0-9a-f]{64}', value['policy']) and isinstance(value['window'], list)
            and len(value['window']) <= WINDOW_LIMIT):
        return False
    for entry in value['window']:
        if not (isinstance(entry, list) and len(entry) == 2 and isinstance(entry[0], list) and entry[0]
                and all(isinstance(i, str) and re.fullmatch(ID, i) for i in entry[0])
                and isinstance(entry[1], str) and NAME.fullmatch(entry[1])):
            return False
    return True


def retained(state):
    """(entries, status): status is retained, missing or invalid. Invalid reads as empty."""
    if 'scheduling' not in state:
        return [], 'missing'
    value = state['scheduling']
    return (list(value['window']), 'retained') if _valid_window(value) else ([], 'invalid')


INVALID_WINDOW = 'retained scheduling window is invalid; balancing starts from empty until the next completion replaces it'


def window_report(state, settings):
    """The window the forecast balances against, as of this snapshot."""
    entries, status = retained(state)
    limit = window_limit(settings)
    known = {c['name'] for c in settings['categories']}
    recent = [category for _, category in entries[-limit:]]
    report = {'status': status, 'limit': limit, 'retained': len(entries),
              'counts': {c['name']: 0 for c in settings['categories']}}
    report['counts'].update(Counter(c for c in recent if c in known))
    report['policy_changed'] = status == 'retained' and state['scheduling']['policy'] != digest(settings)
    return recent, report


def record_completion(tracker, state, ident):
    """Append a completed unit to `state` once, when this completion finishes it."""
    settings = tracker.config.planning
    if not settings.get('categories'):
        return
    key = tracker.tasks[ident].key
    members = list(tracker.units[key])
    if any(member != ident and member not in tracker.done for member in members):
        return
    category, _ = unit_category(settings, tracker, key)
    entries, _ = retained(state)
    entries.append([members, category])
    state['scheduling'] = {'policy': digest(settings), 'window': entries[-window_limit(settings):]}


def record_reopen(state, ids):
    """Reopened work no longer counts as completed; an invalid window is left for reporting."""
    entries, status = retained(state)
    if status != 'retained':
        return
    reopened = set(ids)
    kept = [entry for entry in entries if not reopened & set(entry[0])]
    if kept != entries:
        state['scheduling'] = dict(state['scheduling'], window=kept)
