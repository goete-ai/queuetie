"""Project discovery, configurable relative paths, and optional-group policy."""
from __future__ import annotations
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import tomllib
from urllib.parse import quote
from .errors import TaskError, require
from .configuration_schema import (ProviderSettings, parse_provider_settings,
                                provider_settings_toml, CONFIG_MAX_BYTES)
from .storage import decode_json, optional_bytes, optional_regular_bytes

CONFIG_NAME = 'queuetie.toml'
DEFAULTS = {'forecast_length': 10, 'priority': 100, 'group': '01'}
PLANNING = {'order': 'priority'}
DEFAULT_FILES = {'tasks': 'TASKS.md', 'todo': 'TODO.md', 'done': 'DONE.md',
                 'state': 'task-state.json', 'policy': 'task-policy.json'}


@dataclass(frozen=True)
class Config:
    root: Path
    names: dict[str, str]
    raw: bytes | None = None
    defaults: dict = field(default_factory=lambda: dict(DEFAULTS))
    views: dict = field(default_factory=dict)
    providers: ProviderSettings = field(default_factory=ProviderSettings)
    delivery: dict = field(default_factory=lambda: {'ownership': 'off'})
    sequence_size: dict = field(default_factory=dict)
    planning: dict = field(default_factory=lambda: dict(PLANNING))

    def __post_init__(self):
        object.__setattr__(self, 'root', Path(self.root).resolve())
        require(set(self.names) == set(DEFAULT_FILES), 'invalid configured file fields')
        require(isinstance(self.defaults, dict) and set(self.defaults) == set(DEFAULTS),
                'invalid project defaults fields')
        require(type(self.defaults['forecast_length']) is int and self.defaults['forecast_length'] > 0,
                'forecast_length must be a positive integer')
        require(type(self.defaults['priority']) is int and self.defaults['priority'] >= 0,
                'default priority must be a nonnegative integer')
        require(isinstance(self.defaults['group'], str) and re.fullmatch(r'[0-9]{2}', self.defaults['group']),
                'default group must be an ASCII two-digit string')
        object.__setattr__(self, 'defaults', dict(self.defaults))
        from .views import validate_settings
        object.__setattr__(self, 'views', validate_settings(self.views))
        provider_data = self.providers.as_dict() if type(self.providers) is ProviderSettings else self.providers
        object.__setattr__(self, 'providers', parse_provider_settings(provider_data))
        require(isinstance(self.delivery, dict) and set(self.delivery) <= {'ownership'}, 'unknown delivery policy fields')
        delivery = {'ownership': 'off', **self.delivery}
        require(isinstance(delivery['ownership'], str) and delivery['ownership'] in {'off', 'report', 'required'},
                'delivery ownership must be off, report or required')
        object.__setattr__(self, 'delivery', delivery)
        from .sequence_size import validate_settings as validate_sequence_size
        object.__setattr__(self, 'sequence_size', validate_sequence_size(self.sequence_size))
        require(isinstance(self.planning, dict) and set(self.planning) <= set(PLANNING), 'unknown planning policy fields')
        planning = {**PLANNING, **self.planning}
        require(isinstance(planning['order'], str) and planning['order'] in {'priority', 'release'},
                'planning order must be priority or release')
        object.__setattr__(self, 'planning', planning)
        self.validate_paths()

    @classmethod
    def load(cls, root: Path):
        root = Path(root).resolve()
        path = root / CONFIG_NAME
        require(not path.is_symlink(), f'refusing symlink configuration: {path}')
        raw = optional_regular_bytes(path, max_bytes=CONFIG_MAX_BYTES)
        names = dict(DEFAULT_FILES)
        defaults = dict(DEFAULTS)
        views = {}
        providers = {}
        delivery = {}
        sequence_size = {}
        planning = {}
        if raw is not None:
            try:
                data = tomllib.loads(raw.decode('utf-8'))
            except (ValueError, RecursionError) as error:
                raise TaskError(f'{path}: invalid TOML configuration') from error
            require(isinstance(data, dict) and set(data) <= {'schema', 'files', 'defaults', 'views', 'providers', 'delivery', 'sequence_size', 'planning'},
                    f'{path}: unknown configuration fields')
            require(type(data.get('schema')) is int and data['schema'] == 1,
                    f'{path}: unsupported configuration schema (expected 1)')
            files = data.get('files', {})
            require(isinstance(files, dict) and set(files) <= set(DEFAULT_FILES),
                    f'{path}: unknown file configuration fields')
            names.update(files)
            settings = data.get('defaults', {})
            require(isinstance(settings, dict) and set(settings) <= set(DEFAULTS),
                    f'{path}: unknown project defaults fields')
            defaults.update(settings)
            views = data.get('views', {})
            providers = data.get('providers', {})
            delivery = data.get('delivery', {})
            sequence_size = data.get('sequence_size', {})
            planning = data.get('planning', {})
        return cls(root, names, raw, defaults, views, parse_provider_settings(providers), delivery, sequence_size, planning)

    def path(self, key: str) -> Path:
        return self.root / self.names[key]

    @property
    def tasks(self): return self.path('tasks')
    @property
    def todo(self): return self.path('todo')
    @property
    def done(self): return self.path('done')
    @property
    def state(self): return self.path('state')
    @property
    def policy(self): return self.path('policy')
    @property
    def config_file(self): return self.root / CONFIG_NAME

    def managed_paths(self):
        from .views import split_files
        return [self.config_file, *(self.path(key) for key in DEFAULT_FILES),
                *(self.root / name for name in self.view_paths().values()), *split_files(self)]

    def view_paths(self):
        from .views import path_settings
        return path_settings(self.views)

    def validate_paths(self):
        paths = [self.root / CONFIG_NAME, self.root / '.task-state.lock']
        for key, name in {**self.names, **self.view_paths()}.items():
            require(isinstance(name, str) and bool(name.strip()) and
                    not any(c in name for c in '\0\r\n\\'),
                    f'{key}: expected a nonempty relative file path')
            relative = Path(name)
            require(not relative.is_absolute() and '..' not in relative.parts and relative.parts,
                    f'{key}: path must stay within the project root')
            require('.git' not in relative.parts, f'{key}: cannot use a Git metadata path')
            paths.append(self.root / relative)
        for index, path in enumerate(paths):
            for other in paths[:index]:
                require(path != other and path not in other.parents and other not in path.parents,
                        f'tracker paths collide: {path} and {other}')
                if path.exists() and other.exists():
                    require(not path.samefile(other), f'tracker paths refer to the same file: {path} and {other}')
            for ancestor in [path, *path.parents]:
                if ancestor == self.root:
                    break
                require(not ancestor.is_symlink(), f'refusing symlink in tracker path: {ancestor}')
            require(not path.exists() or path.is_file(), f'expected a file, not a directory: {path}')

    def text(self):
        from .views import settings_toml
        from .sequence_size import settings_toml as sequence_size_toml
        return ('# queuetie project configuration\nschema = 1\n\n[files]\n' +
                ''.join(f'{key} = {json.dumps(name, ensure_ascii=False)}\n'
                        for key, name in self.names.items()) + '\n[defaults]\n' +
                ''.join(f'{key} = {json.dumps(value, ensure_ascii=False)}\n'
                        for key, value in self.defaults.items()) +
                ('\n[views]\n' + settings_toml(self.views) if self.views else '') +
                provider_settings_toml(self.providers) +
                ('\n[delivery]\nownership = ' + json.dumps(self.delivery['ownership']) + '\n'
                 if self.delivery['ownership'] != 'off' else '') +
                sequence_size_toml(self.sequence_size) +
                ('\n[planning]\norder = ' + json.dumps(self.planning['order']) + '\n'
                 if self.planning != PLANNING else ''))

    def link(self, target: str, source: str) -> str:
        relative = os.path.relpath(self.path(target), self.path(source).parent)
        return quote(Path(relative).as_posix(), safe='/.-_~')


def discover_root(start: Path | None = None) -> Path:
    start = Path.cwd() if start is None else Path(start)
    start = start.resolve()
    for directory in [start, *start.parents]:
        if (directory / CONFIG_NAME).exists() or (directory / 'TASKS.md').exists():
            return directory
        if (directory / '.git').exists():
            break
    return start


def policy_bytes(root):
    config = root if isinstance(root, Config) else Config.load(root)
    return optional_bytes(config.policy)


def validate_policy(value, name='task policy'):
    require(isinstance(value, dict) and set(value) == {'schema', 'optional_groups'},
            f'{name}: policy fields must be schema and optional_groups')
    require(type(value['schema']) is int and value['schema'] == 1,
            f'{name}: unsupported task policy schema (expected 1)')
    groups = value['optional_groups']
    require(isinstance(groups, list) and all(isinstance(group, str) and
            re.fullmatch(r'[0-9]{2}', group) for group in groups),
            f'{name}: optional_groups must be a list of ASCII two-digit group IDs')
    require(len(groups) == len(set(groups)), f'{name}: duplicate optional group')
    return {'schema': 1, 'optional_groups': sorted(groups)}


def read_policy(root):
    config = root if isinstance(root, Config) else Config.load(root)
    raw = policy_bytes(config)
    if raw is None:
        return {'schema': 1, 'optional_groups': []}, None
    return validate_policy(decode_json(raw, str(config.policy)), str(config.policy)), raw
