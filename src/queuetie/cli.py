"""Maintain a Markdown task catalogue, pending queue, and completion journal."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import sys
from . import __version__
from .config import discover_root
from .errors import TaskError, require
from .operations import add_task, done_task, edit_task, initialize, change_state
from .removal import remove_tasks
from .sequence_ops import change_sequence
from .tracker import Tracker
from .deferrals import wait_label, record_label
from .planning import policy_label, skipped_label
from .contract import JSONArgumentParser, error_exit_code, report_error, success, wants_json, write_json
from .model_presentation import (model_text, model_indicator, display_definition, display_diff,
                                 unit_model_text, unit_model_indicator, diagnostic_text)


# Commands whose --expected-revision is the whole-generation token (45.03).
GENERATION_COMMANDS = frozenset({'add', 'edit', 'remove', 'reopen', 'restore', 'note', 'done', 'rename', 'reorder'})


def _common(parser, *, suppress=False):
    default = argparse.SUPPRESS if suppress else None
    parser.add_argument('--root', type=Path, default=default,
                        help='project directory (default: discover from the working directory)')
    parser.add_argument('--json', action='store_true', default=argparse.SUPPRESS if suppress else False,
                        help='write machine-readable JSON')
    parser.add_argument('--include-optional', action='store_true',
                        default=argparse.SUPPRESS if suppress else False,
                        help='include explicitly optional groups in selection/planning/completion')
    parser.add_argument('--progress', action='store_true', default=argparse.SUPPRESS if suppress else False,
                        help='report each phase (validation, report, rendering, publication, views) as one '
                             'JSON line on stderr; stdout is unchanged')


class _Once(argparse.Action):
    """An atomic request must not silently accept last-option-wins input."""
    def __call__(self, parser, namespace, values, option_string=None):
        # Empty strings are supplied values too, so use a separate seen marker.
        marker = '_seen_' + self.dest
        if getattr(namespace, marker, False):
            parser.error(f'{option_string} may only be supplied once')
        setattr(namespace, marker, True)
        setattr(namespace, self.dest, self.const if self.nargs == 0 else values)


def _fields(parser, *, add=False):
    parser.add_argument('--title', required=add, help='single-line title')
    description = parser.add_mutually_exclusive_group()
    description.add_argument('--description', help='Markdown description; an empty string clears it')
    description.add_argument('--description-file', help='UTF-8 Markdown file, or - for stdin')
    description.add_argument('--editor', action='store_true', help='explicitly edit the description using VISUAL or EDITOR')
    parser.add_argument('--priority', type=int, default=None,
                        help='nonnegative integer; lower numbers are more urgent (project default, otherwise 100)')
    for name in ('requires', 'after'):
        parser.add_argument('--' + name, nargs='*', metavar='ID',
                            help=f'replace {name} dependencies; pass no IDs to clear')
    parser.add_argument('--labels', nargs='*', metavar='LABEL',
                        help='replace the task label set; pass no labels to clear; no scheduling effect')
    if not add:
        parser.add_argument('--add-labels', nargs='*', action=_Once, metavar='LABEL',
                            help='add normalized labels on each explicit task; preserve unrelated labels')
        parser.add_argument('--remove-labels', nargs='*', action=_Once, metavar='LABEL',
                            help='remove normalized labels on each explicit task; absent labels are a no-op')
    guidance = parser.add_mutually_exclusive_group()
    guidance.add_argument('--test-guidance', action=_Once, metavar='JSON',
                          help='testing guidance object: run_tests/new_tests inherit|required|not_needed; not_needed requires rationale')
    guidance.add_argument('--clear-test-guidance', action=_Once, nargs=0, const=True, default=False,
                          help='remove task testing guidance and inherit runner defaults')
    parser.add_argument('--aliases', nargs='*', metavar='TOKEN',
                        help='replace explicit alternate task IDs; pass no tokens to clear')
    parser.add_argument('--model-provider', action=_Once, metavar='PROVIDER',
                        help='provider identifier; requires one model specification source (validated by the authoring policy)')
    model = parser.add_mutually_exclusive_group()
    model.add_argument('--model-spec', action=_Once, metavar='SPEC',
                       help='exact opaque Unicode model specification; replace the whole pair')
    model.add_argument('--model-spec-file', action=_Once, metavar='FILE',
                       help='UTF-8 model specification file, or - for stdin; preserve all text (16384 bytes maximum)')
    model.add_argument('--clear-model', action=_Once, nargs=0, const=True, default=False,
                       help='remove the entire model override; do not change other fields')
    parser.add_argument('--model-validation', action=_Once, choices=('auto', 'required', 'skip'),
                        help='validation for an explicitly supplied pair (default: user/project policy, otherwise auto)')
    unit = parser.add_mutually_exclusive_group()
    unit.add_argument('--unit', help='joint work-unit name (lowercase kebab-case)')
    if not add:
        unit.add_argument('--clear-unit', action='store_true', help='remove joint work-unit membership')


# Data-only parser declarations: building help/completion never imports provider
# discovery, authorization, conformance or worker modules.
PROVIDER_ACTIONS = {
    'list': 'list nonexecuting discovery and recorded authorization metadata',
    'show': 'inspect a provider; --review reads its files, --load imports its approved interface',
    'check': 'check an approved interface and optionally a supplied conformance corpus',
    'approve': 'explicitly approve a reviewed artifact or a deliberate user-directory policy',
    'revoke': 'explicitly revoke a stored artifact approval or directory policy',
}


def _provider_common(parser, *, suppress=False):
    default = argparse.SUPPRESS if suppress else None
    parser.add_argument('--provider-directory', action='append', default=default, metavar='DIR',
                        dest='provider_directory_after' if suppress else 'provider_directory',
                        help='additional absolute provider directory; does not grant trust')
    user = parser.add_mutually_exclusive_group()
    user.add_argument('--user-config', type=Path, action=_Once, default=default, metavar='FILE',
                      dest='user_config_after' if suppress else 'user_config',
                      help='explicit absolute user provider TOML, outside the project')
    user.add_argument('--no-user-config', action='store_true', default=argparse.SUPPRESS if suppress else False,
                      help='do not capture user provider TOML')
    for flag, help_ in (('no-user-directory', 'omit the default user provider directory, never the bundled root'),
                        ('no-entry-points', 'omit installed entry-point discovery'),
                        ('no-project', 'operate without project configuration or project approval scope')):
        parser.add_argument('--' + flag, action='store_true', default=argparse.SUPPRESS if suppress else False, help=help_)
    parser.add_argument('--trust-store', type=Path, action=_Once, default=default, metavar='DIR',
                        dest='trust_store_after' if suppress else 'trust_store',
                        help='explicit absolute user-owned trust directory, never project configuration')


def _merge_provider_options(args, parser):
    """Argparse child namespaces must not discard options before the action."""
    later = getattr(args, 'provider_directory_after', None)
    if later is not None:
        args.provider_directory = [*(args.provider_directory or ()), *later]
    for name in ('user_config', 'trust_store'):
        later = getattr(args, name + '_after', None)
        if later is not None:
            if getattr(args, name) is not None:
                parser.error('--' + name.replace('_', '-') + ' may only be supplied once')
            setattr(args, name, later)


def _provider_commands(parser, *, json_mode=False):
    _provider_common(parser)
    actions = parser.add_subparsers(dest='provider_action', required=True)
    for name, description in PROVIDER_ACTIONS.items():
        sub = actions.add_parser(name, help=description, description=description, allow_abbrev=False)
        sub.json_mode, sub.command = json_mode, 'providers'
        _common(sub, suppress=True)
        _provider_common(sub, suppress=True)
        if name == 'list':
            sub.add_argument('--provider', metavar='PROVIDER', help='limit candidate/provider metadata to this identifier')
        elif name in {'show', 'check'}:
            sub.add_argument('provider', metavar='PROVIDER')
            sub.add_argument('--candidate', action=_Once, metavar='ID', help='explicit candidate binding for this invocation, not trust')
            if name == 'show':
                mode = sub.add_mutually_exclusive_group()
                mode.add_argument('--load', action='store_true', help='explicitly import the selected approved provider; never parse')
                mode.add_argument('--review', action='store_true', help='capture code scope and fingerprint without importing or approving')
            else:
                sub.add_argument('--suite', type=Path, help='explicit data-only conformance corpus; without it, check the interface only')
                sub.add_argument('--repeats', type=int, choices=range(2, 6), default=None, help='fresh repetitions for --suite (default 2)')
                sub.add_argument('--timeout', type=float, default=None, help='overall --suite budget, at most 300 seconds (default 60)')
        else:
            sub.add_argument('provider', nargs='?', metavar='PROVIDER')
            sub.add_argument('--candidate', action=_Once, metavar='ID', help='exact provider registration; never first-match selection')
            sub.add_argument('--trust-directory', type=Path, metavar='DIR', help='explicit broad user-directory policy instead of an artifact pin')
            if name == 'approve':
                sub.add_argument('--fingerprint', action=_Once, metavar='SHA256', help='required reviewed artifact fingerprint from show --review')
            else:
                sub.add_argument('--approval', action=_Once, metavar='KEY', help='revoke a listed approval key even when its code disappeared')


MODEL_ACTIONS = {'describe': 'locally interpret one provider specification without creating a tracker'}


def _model_commands(parser, *, json_mode=False):
    # Keep declarations static: help/flags do not discover; provider-value
    # completion performs separate metadata-only discovery, never loads code.
    _provider_common(parser)
    actions = parser.add_subparsers(dest='model_action', required=True)
    sub = actions.add_parser('describe', help=MODEL_ACTIONS['describe'],
                             description=MODEL_ACTIONS['describe'], allow_abbrev=False)
    sub.json_mode, sub.command = json_mode, 'model'
    sub.epilog = ('Resolution statuses: not_applicable (no override), unchecked (not interpreted), '
                  'unvalidated (provider unavailable/disabled/untrusted), valid (accepted locally), '
                  'invalid (specification rejected), plugin_error (provider/configuration/runtime failure). '
                  'None proves model availability or execution. Specifications/configuration must not contain '
                  'credentials. Help and completion never load provider code.')
    _common(sub, suppress=True)
    _provider_common(sub, suppress=True)
    sub.add_argument('--provider', action=_Once, required=True, metavar='PROVIDER',
                     help='native provider identifier; never inferred from credentials or ambient project files')
    source = sub.add_mutually_exclusive_group(required=True)
    source.add_argument('--spec', action=_Once, metavar='SPEC', help='exact opaque Unicode specification')
    source.add_argument('--spec-file', action=_Once, metavar='FILE',
                        help='UTF-8 file, or - for stdin; preserve all text (16384 bytes maximum)')
    sub.add_argument('--strict', action=_Once, nargs=0, const=True, default=False,
                     help='exit 2 unless resolution is valid; retain the full result in error details')
    sub.add_argument('--candidate', action=_Once, metavar='ID',
                     help='explicit candidate binding for this invocation, not trust')
    # Unlike tracker commands and provider administration, model describe never
    # discovers a project by walking the working directory or its parents.
    for item in (parser, sub):
        next(a for a in item._actions if a.dest == 'root').help = (
            'explicit project directory for native provider configuration and trust scope; default: no project')


# This is the complete public command vocabulary. No aliases or hidden verbs.
COMMANDS = {
    'claim': 'claim a pending work unit with a cooperative expiring lease',
    'renew': 'extend a live lease held by the named claimant',
    'release': 'explicitly release a retained cooperative lease',
    'takeover': 'replace an expired lease, or force a reasoned live takeover',
    'prerequisites': 'inspect typed boundaries or edit their native prerequisite graph',
    'init': 'create missing tracker files or adopt an existing catalogue',
    'add': 'create a pending item, or a named ordered sequence with --sequence',
    'remove': 'retire items, or remove a sequence container while retaining its items',
    'edit': 'change explicit items with shared fields, or edit a sequence container',
    'disposition': 'explicitly withdraw, reject or reconsider work, or make a fresh planned commitment',
    'move': 'atomically transfer existing sequence members with explicit placement and associated decisions',
    'apply': 'preview or publish one bulk proposal from a request file as a single validated change',
    'rename': 'rename releases, milestones and sequences as one previewed change that rewrites references and keeps history continuous',
    'reorder': 'move sequence, milestone or release declarations within their kind, previewing next and forecast changes',
    'reopen': 'return completed work to pending with explicit affected-item decisions',
    'restore': 'recover a removed task as the same archived identity',
    'done': 'record completion and a required message (unless explicitly omitted)',
    'note': 'append a progress observation without changing definitions or completion state',
    'baseline': 'record, list, compare or retire named review baselines over scope history',
    'status': 'inspect or search tasks, sequences, history, and dependency consequences',
    'plan': 'inspect recommendations, or prerequisite-ready units with --ready',
    'next': 'strict next work in declared sequence order; never skip a blocked or deferred unit',
    'select': 'record active work, or clear that selection with --clear',
    'defer': 'postpone work until undefer (default), a UTC date, or an explicit Git commit count',
    'undefer': 'cancel an existing explicit deferral',
    'sync': 'reconcile initialized state and regenerate TODO; recover interrupted publication',
    'check': 'validate tracker files without changing them',
    'compare': 'compare another catalogue without modifying either one',
    'revision': 'print the opaque project revision and change cursor without rebuilding the catalogue',
    'read': 'return one bounded API report with its captured revision identity (JSON only)',
    'watch': 'stream bounded change reports whenever the project revision changes',
    'providers': 'inspect providers, explicitly load/check them, and administer user trust',
    'model': 'describe a standalone model specification with optional explicit project context',
}


def build_parser(*, json_mode=False):
    parser = JSONArgumentParser(prog='queuetie', description=__doc__, allow_abbrev=False)
    parser.json_mode = json_mode
    parser.add_argument('--version', action='version', version=f'queuetie {__version__}')
    _common(parser)
    commands = parser.add_subparsers(dest='command', required=True)
    for name, help_ in COMMANDS.items():
        sub = commands.add_parser(name, help=help_, description=help_, allow_abbrev=False)
        sub.json_mode = json_mode
        sub.command = name
        if name in {'add', 'edit', 'status', 'plan', 'next', 'select', 'check'}:
            sub.epilog = ('Model overrides are exact requested settings, not execution evidence. '
                          'Absence delegates choice to the executor. Raw views and inventory filters '
                          'do not load providers. --resolve-model explicitly interprets displayed '
                          'requests where supported; check --models checks the catalogue. '
                          'See docs/MODEL-PRESENTATION.md for status meanings and safe completion.')
        _common(sub, suppress=True)
        if name == 'read':
            source = sub.add_mutually_exclusive_group(required=True)
            source.add_argument('--method', action=_Once, choices=('status', 'inventory', 'next_task'))
            source.add_argument('--stdin', action='store_true',
                                help='answer one JSON request per line from stdin until end of input, '
                                     'reusing one capture while the project revision is unchanged')
            sub.add_argument('--args', action=_Once, help='JSON array of positional arguments (default [])')
            sub.add_argument('--options', action=_Once, help='JSON object of named arguments (default {})')
        if name in {'claim', 'renew', 'release', 'takeover'}:
            from .claim_operations import add_arguments
            add_arguments(sub, once=_Once, operation=name)
        if name == 'prerequisites':
            from .prerequisite_ops import add_arguments
            add_arguments(sub, once=_Once)
        if name == 'baseline':
            from .baselines import add_arguments
            add_arguments(sub, json_mode=json_mode, common=_common, once=_Once)
        if name == 'disposition':
            from .commitments import add_arguments
            add_arguments(sub, once=_Once)
        if name == 'move':
            from .moves import add_arguments
            add_arguments(sub, once=_Once)
        if name == 'apply':
            from .apply_cli import add_arguments
            add_arguments(sub, once=_Once)
        if name == 'reorder':
            sub.epilog = ('Blocks move among the positions their kind already holds; every block keeps its bytes and '
                          'other kinds, group headings and tasks stay in place. Sequence order drives strict next; '
                          'release order ranks the forecast under [planning] order = "release"; milestone order is '
                          'presentation only. See docs/CONTAINER-RENAMES.md.')
            sub.add_argument('name', nargs='?', metavar='NAME', help='the declaration to move (omit with --order)')
            kinds = sub.add_mutually_exclusive_group(required=True)
            for kind in ('sequence', 'milestone', 'release'):
                kinds.add_argument('--' + kind, dest='reorder_kind', action='store_const', const=kind,
                                   help=f'reorder {kind} declarations')
            where = sub.add_mutually_exclusive_group(required=True)
            where.add_argument('--before', dest='reorder_before', action=_Once, metavar='OTHER',
                               help='place NAME immediately before OTHER in declaration order')
            where.add_argument('--after', dest='reorder_after', action=_Once, metavar='OTHER',
                               help='place NAME immediately after OTHER in declaration order')
            where.add_argument('--first', dest='reorder_first', action='store_true', help='make NAME the first of its kind')
            where.add_argument('--last', dest='reorder_last', action='store_true', help='make NAME the last of its kind')
            where.add_argument('--order', dest='reorder_order', action=_Once, metavar='N1,N2,...',
                               help='the complete comma-separated order of every declaration of the kind')
            sub.add_argument('--chain', dest='reorder_chain', action='store_true',
                             help='with --release and --before/--after: also rewire the release chain links '
                                  '(start barriers, member and gate edges) in the same final graph')
            sub.add_argument('--dry-run', action='store_true',
                             help='preview the new order and its strict next or forecast effects without writes')
            sub.add_argument('--expected-revision', action=_Once, metavar='SHA256',
                             help='apply only the reviewed generation: the generation_revision from --dry-run')
        if name == 'rename':
            sub.epilog = ('Pairs apply simultaneously and may mix kinds, so --release a=b --release b=a swaps two names '
                          'and --release r2=r3 --milestone r2=r3 renames a release with its milestone. '
                          'Typed references, start barriers and roadmap filters in queuetie.toml are rewritten; '
                          'titles, descriptions and retained history are not. Preview with --dry-run, then apply '
                          'with the generation_revision it reports. A container whose gate is complete must be '
                          'reopened first. See docs/CONTAINER-RENAMES.md.')
            sub.add_argument('--release', dest='rename_release', action='append', metavar='OLD=NEW',
                             help='rename release OLD to NEW (repeatable)')
            sub.add_argument('--milestone', dest='rename_milestone', action='append', metavar='OLD=NEW',
                             help='rename milestone OLD to NEW (repeatable); release commitments follow it')
            sub.add_argument('--sequence', dest='rename_sequence', action='append', metavar='OLD=NEW',
                             help='rename sequence OLD to NEW (repeatable)')
            sub.add_argument('--dry-run', action='store_true',
                             help='preview the renames, rewritten references and history event without writes')
            sub.add_argument('--expected-revision', action=_Once, metavar='SHA256',
                             help='required to apply: the generation_revision from --dry-run, or `queuetie revision`')
        if name == 'providers':
            _provider_commands(sub, json_mode=json_mode)
        if name == 'model':
            _model_commands(sub, json_mode=json_mode)
        if name in {'add', 'edit', 'remove', 'status', 'done'}:
            sub.add_argument('--sequence', '--series', '--epoch', dest='sequence', action='store_true',
                             help='address a named sequence instead of a task; status without an ID lists sequences')
        if name in {'add', 'edit', 'status'}:
            sub.add_argument('--milestone', action='store_true',
                             help='address an unordered delivery milestone; status without an ID lists milestones and coverage')
            sub.add_argument('--release', action='store_true', help='address a declared release acceptance scope')
        if name == 'status':
            sub.add_argument('--delivery', action='store_true', help='report delivery coverage, blockers and acceptance')
            from .resolutions import KINDS
            sub.add_argument('--resolution', action=_Once, choices=KINDS, help='with --rejected, filter current resolution kind')
        if name in {'add', 'edit'}:
            sub.add_argument('--commitments-file', action=_Once, metavar='FILE',
                             help='with --release, UTF-8 JSON commitment list; - reads stdin')
            sub.add_argument('--release-version', action=_Once, metavar='VERSION',
                             help='with --release, its declared version (single-line text); an empty string clears it')
            sub.add_argument('--gate', action=_Once, metavar='ID', help='existing acceptance gate for --milestone')
            sub.add_argument('--convert-gate', action=_Once, nargs=0, const=True, default=False,
                             help='explicitly convert a pending legacy gate to the new milestone scope')
            sub.add_argument('--ownership', action=_Once, choices=('off', 'report', 'required'),
                             help='with --milestone, set project-wide prospective ownership policy')
            sub.add_argument('--expected-revision', action=_Once, metavar='SHA256',
                             help='apply only the reviewed generation: the generation_revision from --dry-run '
                                  '(with --milestone/--release or rejected creation, that proposal\'s own revision)')
        if name in {'add', 'edit'}:
            sub.add_argument('--items', nargs='*', metavar='ID', help='member IDs for --sequence (ordered) or --milestone (unordered); empty clears membership')
            for relation in ('requires', 'after'):
                sub.add_argument('--start-' + relation, nargs='*', action=_Once, metavar='REF',
                                 help=f'with --sequence/--milestone/--release, replace the start barrier {relation} list '
                                      'inherited by every member; pass no references to clear')
        if name == 'add':
            location = sub.add_mutually_exclusive_group()
            location.add_argument('--group', metavar='NN', help='allocate in this two-digit group (project default, otherwise 01)')
            location.add_argument('--parent', metavar='ID', help='set organizational parent; omitted ID allocates a child of a non-gate parent; no dependency')
            sub.add_argument('--in-sequence', metavar='NAME', help='append the new task to this sequence atomically')
            sub.add_argument('--in-milestone', action=_Once, metavar='NAME', help='assign a new planned task to this milestone atomically')
            sub.add_argument('--disposition', action=_Once, choices=('planned', 'unplanned', 'rejected'),
                             help='create a task with this planning disposition (default: planned); off-plan work has no delivery obligation')
            reason = sub.add_mutually_exclusive_group()
            reason.add_argument('--reason', action=_Once,
                                help='rationale for unplanned capture; required for rejection (16384 UTF-8 bytes maximum)')
            reason.add_argument('--reason-file', action=_Once, metavar='FILE',
                                help='UTF-8 capture rationale file, or - for stdin (16384 bytes maximum)')
            reason.add_argument('--reason-editor', action=_Once, nargs=0, const=True, default=False,
                                help='explicitly edit a rejected creation reason with VISUAL/EDITOR; no --dry-run')
            from .resolutions import add_arguments as resolution_arguments
            resolution_arguments(sub, once=_Once)
            sub.add_argument('--request-id', action=_Once, metavar='KEY', help='exact retry key for rejected creation')
        if name in {'plan', 'sync', 'check'}:
            sub.add_argument('--next', type=int, default=None,
                             help='forecast length in work units (project default, otherwise 10)')
        if name in {'defer', 'undefer', 'edit', 'done', 'note', 'add', 'reopen', 'restore'}:
            sub.add_argument('task', nargs='?' if name == 'add' else None,
                             help=('task ID (allocated when omitted), or sequence name with --sequence' if name == 'add' else
                                   'task ID, or sequence name with --sequence' if name == 'edit' else 'task ID'))
        if name in {'remove', 'reopen', 'restore', 'note', 'done'}:
            sub.add_argument('--expected-revision', action=_Once, metavar='SHA256',
                             help='apply only if the project still has the generation_revision shown by --dry-run')
        if name in {'reopen', 'restore'}:
            sub.add_argument('--reason', required=name == 'reopen', default='', help='rationale for this correction')
            sub.add_argument('--dry-run', action='store_true', help='inspect changes without writing or recovering files')
            if name == 'reopen':
                sub.add_argument('--also', nargs='+', default=[], metavar='ID', help='explicitly reopen exactly these affected completed items too')
        if name == 'edit':
            parent = sub.add_mutually_exclusive_group()
            parent.add_argument('--parent', metavar='ID', help='set organizational parent; never adds a dependency')
            parent.add_argument('--clear-parent', action='store_true', help='make the task a root without changing dependencies')
            sub.add_argument('--also', nargs='+', action='extend', default=[], metavar='ID',
                             help='apply the same fields to these explicit task IDs too; validate the complete set')
        if name == 'remove':
            sub.add_argument('tasks', nargs='+', metavar='ID', help='explicit item IDs; never cascades')
            sub.add_argument('--allow-done', action='store_true', help='permit removing completed items; keep DONE unchanged')
            sub.add_argument('--dry-run', action='store_true', help='validate and preview removal without writing')
        if name == 'status':
            sub.add_argument('task', nargs='?', help='task ID; omit for a project summary')
            view = sub.add_mutually_exclusive_group()
            view.add_argument('--tree', action='store_true', help='show the organizational forest, or subtree of a task; not dependency order')
            view.add_argument('--all', action='store_true', help='show a task inventory including done, removed, and optional items')
            view.add_argument('--labels', action='store_true', help='discover used labels and grouped current-state counts; groups may overlap')
            view.add_argument('--roadmap', action='store_true',
                              help='release, milestone, member and gate roadmap; display order implies no dependency')
            view.add_argument('--review', action='store_true',
                              help='page through live unplanned items awaiting review; not delivery order (default page: 50)')
            view.add_argument('--rejected', action='store_true',
                              help='page through live rejected decisions with current and prior reasons; '
                                   'not review, implementation or delivery (default page: 50)')
            sub.add_argument('--id', action='store_true',
                             help='with --review or --rejected, print only the displayed IDs, one per line; empty page prints nothing; JSON retains the inventory')
            view.add_argument('--dependencies', action='store_true', help='explain prerequisites, dependants, sequence position and hypothetical completion')
            view.add_argument('--history', action='store_true', help='show retained completion messages and correction history')
            view.add_argument('--impact', action='store_true', help='explain the completed claims affected by reopening this task')
            view.add_argument('--context', action='store_true', help='include full joint-unit definitions, group context, and links')
            sub.add_argument('--search', metavar='TEXT', help='literal case-insensitive title/description phrase, including archives')
            sub.add_argument('--state', action='append', choices=('pending', 'done', 'removed'),
                             help='filter lifecycle state; repeat for OR, combine other filters with AND')
            sub.add_argument('--disposition', action='append', choices=('planned', 'unplanned', 'rejected'),
                             help='filter planning disposition independently of lifecycle; repeat for OR, combine other filters with AND')
            sub.add_argument('--parent', action='append', metavar='ID',
                             help='filter exact direct organizational parent (ID or alias); repeat for OR')
            sub.add_argument('--group', action='append', metavar='NN', help='filter a known numeric group; repeat for OR')
            sub.add_argument('--label', action='append', metavar='LABEL',
                             help='filter exact normalized label membership; repeat for OR, combine other filters with AND')
            sub.add_argument('--label-mode', choices=('any', 'all'),
                             help='match any requested label (default) or all requested labels; empty lists are unrestricted')
            sub.add_argument('--label-scope', choices=('all', 'live', 'archived'),
                             help='with --labels, select all (default), live or archived definitions; intersect lifecycle filters')
            sub.add_argument('--model-provider', action='append', metavar='PROVIDER',
                             help='filter exact stored provider IDs; repeat for OR; no plugin lookup')
            model_presence = sub.add_mutually_exclusive_group()
            model_presence.add_argument('--has-model', dest='has_model', action='store_true', default=None,
                                        help='show tasks with an explicit model override')
            model_presence.add_argument('--no-model', dest='has_model', action='store_false',
                                        help='show tasks without a model override (executor chooses)')
            sub.add_argument('--min-priority', type=int, metavar='N', help='inclusive minimum priority number')
            sub.add_argument('--max-priority', type=int, metavar='N', help='inclusive maximum priority number')
            sub.add_argument('--sort', choices=('catalogue', 'id', 'priority', 'title'), help='inventory order, not a recommendation')
            sub.add_argument('--limit', type=int, metavar='N', help='maximum displayed matches, a positive integer')
            sub.add_argument('--offset', type=int, metavar='N', help='skip N matching rows after sorting (default: 0)')
            if name == 'status':
                detail = sub.add_mutually_exclusive_group()
                detail.add_argument('--blocker-detail', choices=('summary', 'frontier', 'paths'),
                                    help='with --labels, --milestone, --release or --delivery: summary (default) counts and '
                                         'distinct blockers outside the filter or scope; frontier adds each member\'s nearest '
                                         'blockers with paths; paths lists every transitive prerequisite path (can be very large)')
                detail.add_argument('--blocker-paths', dest='blocker_detail', action='store_const', const='paths',
                                    help='shorthand for --blocker-detail paths')
                sub.add_argument('--only-release', action='append', metavar='NAME',
                                 help='with --roadmap, show only this declared release; repeat for several')
                sub.add_argument('--only-milestone', action='append', metavar='NAME',
                                 help='with --roadmap, show only this milestone; repeat for several')
                members = sub.add_mutually_exclusive_group()
                members.add_argument('--member-limit', type=int, metavar='N',
                                     help='with --labels or --roadmap, list at most N members per group or milestone (default: 50); '
                                          'totals stay complete')
                members.add_argument('--all-members', action='store_true',
                                     help='with --labels or --roadmap, list every member of each group or milestone')
        if name in {'status', 'next', 'plan', 'select'}:
            sub.add_argument('--resolve-model', action=_Once, nargs=0, const=True, default=False,
                             help='explicitly interpret displayed model requests using trusted providers; does not change scheduling')
        if name == 'select':
            choice = sub.add_mutually_exclusive_group(required=True)
            choice.add_argument('task', nargs='?', help='ready task ID to select')
            choice.add_argument('--clear', action='store_true', help='clear active selection without removing/completing work')
        if name in {'select', 'defer', 'undefer'}:
            sub.add_argument('--dry-run', action='store_true',
                             help='preview the selection, deferral and recommendation changes without writing or locking')
            sub.add_argument('--expected-revision', action=_Once, metavar='SHA256',
                             help='apply only if the project still has the revision shown by --dry-run')
        if name in {'select', 'defer', 'undefer', 'done'}:
            sub.add_argument('--claimant', action=_Once, metavar='NAME',
                             help='opt into claim-aware admission: refuse if another claimant holds a live lease on the work unit; acquires nothing')
        if name == 'next':
            sub.add_argument('--claimant', action=_Once, metavar='NAME', help='skip other claimants\' live leases; does not change global current selection')
            sub.add_argument('--id', action='store_true', help='print the canonical next ID, or no_task when no authorized planned work remains; retained off-plan items are not completion')
        if name == 'plan':
            view = sub.add_mutually_exclusive_group()
            view.add_argument('--id', action='store_true', help='print one recommended planned ID (or no_task if none remain); JSON retains the one-unit plan')
            view.add_argument('--ready', action='store_true', help='list current prerequisite-ready units, including labeled deferrals')
            sub.add_argument('--policy', action=_Once, metavar='FILE',
                             help='preview the forecast under the [planning] table of this TOML file; changes nothing')
            sub.add_argument('--exclude-model', action='append', nargs=2, dest='exclude_models', default=[],
                             metavar=('PROVIDER', 'SPEC'),
                             help='leave out units needing this exact stored model request, such as one the '
                                  'caller cannot run now; repeatable; changes nothing')
        if name == 'init':
            for field in ('tasks', 'todo', 'done', 'state', 'policy'):
                sub.add_argument('--' + field + '-file', dest=field + '_file',
                                 help='relative project path, persisted in queuetie.toml')
            sub.add_argument('--optional-group', action='append', metavar='NN',
                             help='declare an optional two-digit group; repeat for more groups')
        if name in {'edit', 'add'}:
            _fields(sub, add=name == 'add')
        if name in {'add', 'edit', 'done', 'note'}:
            sub.add_argument('--dry-run', action='store_true', help='validate and explain changes without writing or reserving identities')
        if name in {'done', 'note'}:
            kind = 'completion' if name == 'done' else 'progress note'
            message = sub.add_mutually_exclusive_group(required=True)
            message.add_argument('-m', '--message', help=f'nonempty {kind} message (Markdown)')
            message.add_argument('--message-file', help='nonempty UTF-8 Markdown message file, or - for stdin')
            if name == 'done':
                message.add_argument('--no-message', action='store_true', help='explicitly omit the message; the journal records that omission')
                sub.add_argument('--expected-acceptance', action=_Once, metavar='SHA256',
                                 help='require the scoped gate revision and prerequisite evidence shown by its acceptance preview')
            else:
                sub.add_argument('--request-id', help='project-wide retry key; the same task and text replay the existing note')
            message.add_argument('--editor', action='store_true', help=f'explicitly author a {kind} using VISUAL or EDITOR')
        if name in {'select', 'defer'}:
            sub.add_argument('--reason', default='', help='rationale for the selection or deferral')
        if name == 'defer':
            lifetime = sub.add_mutually_exclusive_group()
            lifetime.add_argument('--indefinite', action='store_true',
                                  help='wait until explicitly undeferred (the default; no Git required)')
            lifetime.add_argument('--for-commits', type=int, metavar='N',
                                  help='reconsider after N first-parent Git commits; requires an existing HEAD')
            lifetime.add_argument('--until', metavar='YYYY-MM-DD',
                                  help='reconsider at 00:00 UTC on this calendar date; not a due date')
        if name == 'check':
            sub.add_argument('--models', action='store_true',
                             help='explicitly interpret all live model requests, including completed/optional tasks; unvalidated requests warn')
            sub.add_argument('--strict-models', action='store_true',
                             help='implies --models; also reject unvalidated requests (absent overrides remain valid delegation)')
            sub.add_argument('--model-scope', choices=('live', 'archived', 'all'), action=_Once,
                             help='request scope for --models/--strict-models (default: live); archived interpretations are current, not historical evidence')
            sub.add_argument('--single-model-units', action='store_true',
                             help='reject mixed/conflict requests in all complete live units; works without provider execution unless --models is also requested')
            sub.add_argument('--strict-evidence', action='store_true',
                             help='also reject completed checkboxes without managed evidence')
            sub.add_argument('--generated', action='store_true', help='also require the queue and all configured roadmap views to match the captured inputs')
        if name == 'compare':
            sub.add_argument('catalogue', type=Path)
        if any('--dry-run' in action.option_strings for action in sub._actions):
            sub.add_argument('--detail', action='store_true',
                             help='with --dry-run, explain unchanged entities too (all references; the full catalogue for bulk)')
        if name in ('revision', 'watch'):
            if name == 'revision':
                sub.add_argument('--since', metavar='CURSOR',
                                 help='also report which scopes changed since this cursor from an earlier revision')
            else:
                sub.add_argument('--interval', type=float, default=1.0, metavar='SECONDS',
                                 help='seconds between revision probes (default: 1)')
                sub.add_argument('--max-reports', type=int, metavar='N',
                                 help='exit after N change reports (default: watch until interrupted)')
                sub.add_argument('--timeout', type=float, metavar='SECONDS',
                                 help='exit after this many seconds even without a change (default: no limit)')
            sub.add_argument('--limit', type=int, default=100, metavar='N',
                             help='at most N task, container and event rows per report (default: 100)')
    return parser


def _summary(tracker):
    plan = tracker.plan()
    from .inventory import count_dispositions
    counts = count_dispositions(tracker.tasks.values())
    report = {'tasks': len(tracker.tasks), 'done': len(tracker.done),
            'removed': len(tracker.state.get('removed', {})), 'pending': len(tracker.tasks) - len(tracker.done), 'enabled_pending': plan['pending_tasks'],
            'optional_excluded_pending': plan['optional_excluded_pending'],
            'queue_status': plan['queue_status'], 'current': tracker.active(), 'head': tracker.head,
            'root': str(tracker.root), 'files': dict(tracker.config.names),
            'sequences': len(tracker.sequences), 'defaults': dict(tracker.config.defaults),
            'disposition_counts': counts, 'planned_pending_tasks': plan['total_pending_tasks'],
            'review_count': counts['unplanned'], 'rejected_count': counts['rejected'],
            'review': [{'task': t.id, 'title': t.title, 'disposition': t.disposition,
                        'state': 'done' if t.done else 'pending', 'complete': t.done}
                       for t in tracker.tasks.values() if t.disposition == 'unplanned'],
            'rejected': [{'task': t.id, 'title': t.title, 'disposition': t.disposition,
                          'state': 'done' if t.done else 'pending', 'complete': t.done}
                         for t in tracker.tasks.values() if t.disposition == 'rejected']}
    if tracker.state.get('claim_events'):
        from .claim_state import projection
        report['claims'] = [projection(tracker, lease['tasks'][0])['claim'] for lease in tracker.state['claims'].values()]
    return report


def _human_disposition_counts(result):
    if 'disposition_counts' in result:
        counts = result['disposition_counts']
        print(f'Planning dispositions (live): {counts["planned"]} planned; '
              f'{counts["unplanned"]} unplanned; {counts["rejected"]} rejected.')


def _human_publication(publication):
    """One line naming the transfer that published a planning child and its placement (01.19)."""
    def place(value):
        return 'unsequenced' if value is None else f"{value['sequence']} position {value['position']}"
    parts = [f"sequence transfer {publication['operation_id']}"]
    if publication['request_id'] is not None:
        parts.append('request ' + publication['request_id'])
    if publication['sequence'] is not None:
        parts.append(f"sequence: {place(publication['sequence']['before'])} -> {place(publication['sequence']['after'])}")
    if publication['milestones'] is not None:
        parts.append('milestones: ' + (', '.join(publication['milestones']['before']) or 'none') + ' -> '
                     + (', '.join(publication['milestones']['after']) or 'none'))
    print('     Published with:', '; '.join(parts))


def _human_planning_decision(result, *, indent=''):
    _human_claim(result, indent=indent)
    decision = result.get('planning_decision')
    if decision is None:
        print(indent + 'Planning reason/provenance: unknown; no recorded planning decision.')
        return
    print(indent + 'Planning reason:', diagnostic_text(decision['reason']) if decision['reason'] is not None else 'not recorded')
    print(indent + 'Decision:', decision['operation_id'], 'at', decision['recorded_at'],
          '(' + (decision['head'] or decision['provenance']) + ')')
    _human_resolution(decision, indent=indent)


def _human_claim(result, *, indent=''):
    claim = result.get('claim')
    if claim is not None:
        print(indent + 'Claim:', claim['claimant'], ';', claim['status'], '; expires', claim['expires_at'],
              '(reclaimable)' if claim['reclaimable'] else '')


def _human_resolution(decision, *, indent=''):
    if decision.get('resolution'):
        from .resolutions import human
        print(indent + 'Resolution:', human(decision['resolution']))
    target = decision.get('resolution_target', {})
    if target.get('warning'):
        print(indent + 'Resolution warning:', target['task'] + ': ' + target['warning'])


def _human_off_plan(result):
    if 'review_count' in result:
        print(f'Unplanned review: {result["review_count"]}; rejected decisions: {result["rejected_count"]}.')
        print('Retained outside implementation scope; inspect status and task history for review.')



def _human_labels(result):
    print(f'{result["displayed"]} displayed / {result["matched"]} matched / {result["total"]} used labels; '
          f'scope {result["scope"]}; match {result["filters"]["label_mode"]}.')
    print(f'{result["matched_task_counts"]["total"]} distinct matched tasks; {result["unlabelled"]} unlabelled.')
    print(result['counting_notice'])
    for row in result['groups']:
        counts = row['counts']
        print(f'{row["label"]}: {counts["implementation"]} implementation, {counts["gates"]} gates, '
              f'{counts["units"]["live"]} live / {counts["units"]["archived"]} archived units; {counts["total"]} tasks.')
        for item in row['items']:
            print(f'  {item["task"]} — {diagnostic_text(item["title"])} [{item["state"]}; {item["disposition"]}]')
        if row['items_truncated']:
            print(f'  … {row["items_total"] - len(row["items"])} more members; use --member-limit N or --all-members.')
    counts = result['blocker_counts']
    print(f'Blockers: {counts["members_blocked"]} blocked members wait on {counts["blocking_tasks"]} nearest blocking tasks; '
          f'{counts["outside_filter"]} outside the filter, {counts["outside_scope"]} outside the scope.')
    for blocker in result['blockers']:
        who = (f'{blocker["blocked_members"]} member(s)' if result['blocker_detail'] == 'summary'
               else blocker['member'])
        print(f'Blocker for {who}: {blocker["task"]} — {diagnostic_text(blocker["title"])} '
              f'[outside filter: {blocker["outside_filter"]}; outside scope: {blocker["outside_scope"]}]')
    if result['blocker_detail'] != 'paths' and counts['blocking_tasks']:
        print('Use --blocker-detail frontier for each member\'s nearest blockers, or --blocker-paths for every path.')
    if not result['groups']:
        print('No labels on this page; matching groups still exist.' if result['matched'] else 'No matching used labels.')


def _human_inventory(result):
    scope = result.get('inventory_scope')
    if scope == 'live-unplanned':
        print(f'Unplanned review: {result["review_count"]} live items; not delivery or execution order.')
        print('Inspect raw definitions with status ID; append notes with note ID; read notes and decisions with status ID --history.')
    if scope == 'live-rejected':
        print(f'Rejected decisions: {result["rejected_count"]} live; not review, pending implementation or delivery.')
        print('Reconsider explicitly with disposition ID --to unplanned|planned; read every decision with status ID --history.')
    print(f'{result["displayed"]} displayed / {result["matched"]} matched / {result["total"]} total tasks.')
    _human_disposition_counts(result)
    for row in result['items']:
        detail = f'{row["state"]}; disposition {row["disposition"]}; {row["status"]}; priority {row["priority"]}; group {row["group"]}'
        if row['parent']:
            detail += '; parent ' + row['parent']
        if row['sequence']:
            detail += '; sequence ' + row['sequence']
        if row['optional']:
            detail += '; optional'
        if row['labels']:
            detail += '; labels ' + ', '.join(row['labels'])
        print(f'{row["task"]} — {diagnostic_text(row["title"])} [{diagnostic_text(detail)}]' + model_indicator(row['model_override']))
        if row.get('planning_decision') is not None or row['disposition'] != 'planned':
            _human_planning_decision(row, indent='  ')
        if 'decision_history' in row:
            earlier = [entry for entry in row['decision_history'][:-1]]
            print(f'  Rejected {row["rejection"]["times_rejected"]} time(s); {len(earlier)} earlier decision(s) retained:')
            for entry in earlier:
                print(f'    {entry["recorded_at"]} {entry["before"] or "new"} -> {entry["after"]}: '
                      + (diagnostic_text(entry['reason']) if entry['reason'] is not None else 'no reason recorded'))
                _human_resolution(entry, indent='      ')
    if not result['items']:
        if scope in ('live-unplanned', 'live-rejected') and result['matched']:
            print('No rows on this page; matching records still exist. Use an earlier --offset.')
        elif scope == 'live-rejected':
            print('No rejected decisions.' if not result['rejected_count'] else 'No matching rejected decisions.')
        else:
            print('No matching tasks.')
    if result['next_offset'] is not None:
        print(f'More matches: repeat with --offset {result["next_offset"]}.')


def _human_dependencies(result):
    print(f'{result["task"]} — {diagnostic_text(result["title"])} [{result["state"]}; {result["status"]}]')
    print('Planning disposition:', result['disposition'])
    print('Model request:', model_text(result['model_override']))
    sequence = result['sequence_detail']
    if sequence:
        print(f'Sequence {sequence["sequence"]}: position {sequence["position"]} of {sequence["total"]}; '
              f'next outstanding: {sequence["next_pending"] or "none"}' +
              (f' [{sequence["next_pending_status"]}]' if sequence['next_pending'] else ''))
        print('Next outstanding after the hypothetical completion:', sequence['next_pending_after'] or 'none')
    print('Outstanding prerequisites:', ', '.join(r['task'] for r in result['blockers']) or 'none')
    print('Effective prerequisites (including inherited work-unit requirements):')
    for edge in result['prerequisites']:
        print(f'  {edge["prerequisite"]}: {"complete" if edge["complete"] else "pending"}; '
              f'via {edge["member"]} ({", ".join(edge["kinds"])})')
    if not result['prerequisites']:
        print('  None.')
    if result['internal_references']:
        print('Internal joint-unit references (not completion barriers):')
        for edge in result['internal_references']:
            print(f'  {edge["task"]} -> {edge["prerequisite"]} ({", ".join(edge["kinds"])})')
    print('Dependants (structural paths; after-values assume only this task completes):')
    for row in result['dependants']:
        label = 'direct' if row['direct'] else 'transitive'
        effect = 'newly selectable' if row['newly_selectable'] else 'not newly selectable'
        print(f'  {row["task"]} — {row["title"]} [{label}; {row["status"]}; {effect}]'
              + model_indicator(row['model_override']))
        for edge in row['path']:
            print(f'    {edge["prerequisite"]} -> {edge["task"]} via {edge["member"]} ({", ".join(edge["kinds"])})')
        if row['blockers_after']:
            print('    Still waiting for:', ', '.join(b['task'] for b in row['blockers_after']))
        for entry in row['deferrals']:
            print(f'    Deferral: {entry["reason"]} [{entry["state"]}; {wait_label(entry)}]')
        if not row['enabled']:
            print('    Optional work is excluded by policy.')
    if not result['dependants']:
        print('  None.')
    effect = result['hypothetical_completion']
    print('Completion now:', effect['reason'])
    print('Conditional newly prerequisite-ready units:',
          '; '.join(' + '.join(row['tasks']) for row in effect['newly_prerequisite_ready_units']) or 'none')
    print('Conditional newly selectable units:',
          '; '.join(' + '.join(row['tasks']) for row in effect['newly_selectable_units']) or 'none')
    print('No other tasks are completed and no deferral is aged by this inspection.')


def _human_status(result):
    if result.get('view') == 'tree':
        from .hierarchy import text_tree_layout, MAX_TEXT_INDENT_DEPTH
        print('Organizational tree (not dependency or execution order):')
        _human_disposition_counts(result)
        if any(row['depth'] > MAX_TEXT_INDENT_DEPTH for row in result['items']):
            print(f'Indentation is compact beyond depth {MAX_TEXT_INDENT_DEPTH}; deeper rows name their exact depth and parent. No items are omitted.')
        for row in result['items']:
            suffix = '; optional' if row['optional'] else ''
            indent, annotation = text_tree_layout(row['depth'], row['parent'])
            print(indent + f"{row['task']} — {diagnostic_text(row['title'])} [{row['state']}; disposition {row['disposition']}{suffix}]" + annotation + model_indicator(row['model_override']))
        if not result['items']:
            print('No tasks.')
        return
    if 'task' not in result:
        print(f'{result["tasks"]} tasks: {result["done"]} done, {result["pending"]} pending '
              f'({result["optional_excluded_pending"]} optional excluded).')
        print('Queue:', result['queue_status'])
        if not result['tasks']:
            noun = 'record remains' if result['removed'] == 1 else 'records remain'
            print(f'No live task records; {result["removed"]} archived {noun} inspectable.'
                  if result['removed'] else 'No live or archived task records.')
        elif result['review_count'] or result['rejected_count']:
            print('An empty delivery queue does not mean all retained features were implemented.')
        elif not result['planned_pending_tasks']:
            print('All live planned tasks are complete; archived records are separate history.')
        if result['optional_excluded_pending']:
            print('Optional planned work remains outside the current recommendation scope.')
        _human_disposition_counts(result)
        if 'review_count' in result:
            print('Planned pending:', result['planned_pending_tasks'])
            if result['queue_status'] == 'no-planned-work':
                print('No authorized planned implementation work; retained items remain outside delivery scope.')
            for key, title in (('review', 'Unplanned review'), ('rejected', 'Rejected decisions')):
                print(f'\n{title} ({len(result[key])}):')
                for row in result[key]:
                    print(f"  {row['task']} — {diagnostic_text(row['title'])}")
                if not result[key]:
                    print('  None.')
            print('Review page: `queuetie status --review --limit 50 --offset 0` (inventory order, not delivery).')
            print('Review inventory: `queuetie status --disposition unplanned --state pending --state done`.')
            print('Rejected register: `queuetie status --rejected --limit 50 --offset 0` (current and prior reasons).')
            print('Rejected inventory: `queuetie status --disposition rejected --state pending --state done`.')
            print('Inspect each retained identity with `queuetie status ID --history`.')
        print('Current:', result['current']['task'] if result['current'] else 'none')
        print('Git HEAD:', result['head'] or 'unavailable (ordinary task operations still work)')
        for claim in result.get('claims', ()):
            _human_claim({'claim':claim})
        return
    print(f'{result["task"]} — {diagnostic_text(result["title"])}')
    print('Planning disposition:', result['disposition'], '(independent of lifecycle and readiness)')
    _human_planning_decision(result)
    print('Model request:', model_text(result['model_override']), '(requested, not execution evidence)')
    print('Test guidance:', json.dumps(result['test_guidance'], ensure_ascii=True))
    print('Parent:', result['parent'] or 'none', '(organization only)')
    print('Children:', ', '.join(result['children']) or 'none')
    if result.get('labels'):
        print('Labels:', ', '.join(result['labels']))
    if result['status'] == 'removed':
        print(f"Status: removed; removed at: {result['removed_at']}; previously complete: {result['complete']}")
        print('\n' + display_diff(display_definition(result['definition'])))
        return
    print(f'Status: {result["status"]}; priority: {result["priority"]}; work unit: {result["unit"]}')
    print('Unit model requests:', unit_model_text(result['unit_model']))
    if len(result['unit_model']['members']) > 1:
        for member in result['unit_model']['members']:
            state = 'complete' if member['complete'] else 'pending'
            print(f"  {member['task']} [{state}]: " + model_text(member['model_override']))
    print('Outstanding prerequisites:', ', '.join(x['task'] for x in result['blockers']) or 'none')
    for dependency in result['dependencies']:
        state = 'done' if dependency['complete'] else 'pending'
        print(f"  {dependency['task']}: {state} ({', '.join(dependency['kinds'])})")
    for entry in result['deferrals']:
        print(f'Deferral {entry["task"]}: {entry["state"]}; {wait_label(entry)}; {diagnostic_text(entry["reason"])}')
        if entry['history_note']:
            print(entry['history_note'])
    if result['description']:
        print('\n' + display_diff(result['description']))
    _human_inherited_context(result)


def _human_inherited_context(result):
    """Container descriptions every member shares, named by their source (49.01)."""
    for row in result.get('inherited_context', ()):
        print(f"\nInherited from {row['kind']} {row['name']} — {diagnostic_text(row['title'])}:")
        print(display_diff(row['description']))
    for row in result.get('release_versions', ()):
        print(f"\nRelease {row['release']} — {diagnostic_text(row['title'])}: version {diagnostic_text(row['version'])}")


def _human_history(result):
    print(f"{result['task']} — {diagnostic_text(result['title'])} (current status: {result['status']})")
    print('Planning disposition:', result['disposition'], '(captured archive)' if not result['live'] else '(live)')
    _human_planning_decision(result)
    for event in result.get('claim_history', ()):
        print('Claim history:', event['operation'], event['recorded_at'], json.dumps(event, ensure_ascii=True, sort_keys=True))
    print('Definition model request:', model_text(result['model_override']))
    print(result['evidence_notice'])
    for index, event in enumerate(result['history'], 1):
        print(f"\n{index}. {event['operation']} — {event['recorded_at'] or 'time unknown'}")
        print('   Operation/cycle:', event['operation_id'] or 'unknown (historical record)')
        print('   Provenance:', event['head'] or event['provenance'])
        if event.get('requested_task') not in (None, result['task']):
            print('   Explicit affected-item decision for:', event['requested_task'])
        if event.get('reason'):
            print('   Reason:', diagnostic_text(event['reason']))
        if 'message' in event:
            print(display_diff(event['message'].rstrip('\r\n')))
        if 'acceptance' in event:
            print('   Accepted scope:', json.dumps(event['acceptance'], ensure_ascii=True, sort_keys=True))
        if event['operation'] == 'remove':
            print('   Completed before removal:', event['complete_before'])
            print('   Captured planning disposition:', event['disposition'])
            _human_planning_decision(event, indent='   Captured ')
            print('   Archived model request:', model_text(event['model_override']))
    if not result['history']:
        print('No managed completion, lifecycle, or progress-note events recorded.')
    print('\nPlanning decision history (recorded append order; not completion evidence):')
    for index, event in enumerate(result['planning_history'], 1):
        change = event['changes'][result['task']]
        print(f"  {index}. {event['kind']}: {change['before'] or 'not yet created'} -> {change['after']}")
        print('     Reason:', diagnostic_text(event['reason']) if event['reason'] is not None else 'not recorded')
        from .resolutions import resolution_of
        value = resolution_of(event, result['task'])
        if value is not None:
            _human_resolution({'resolution': value}, indent='     ')
        print('     Operation:', event['operation_id'], 'at', event['recorded_at'],
              '; provenance:', event['head'] or event.get('provenance', 'no-git'))
        if event.get('publication'):
            _human_publication(event['publication'])
        if not event.get('applied', True):
            print('     Unchanged batch participant; does not replace the applicable decision.')
    if not result['planning_history']:
        print('  None recorded; historical planning reasons and provenance remain unknown.')
    if result.get('deferral_history'):
        print('\nDeferral history (recorded scheduling order; not a merged lifecycle timeline):')
        for event in result['deferral_history']:
            record = event['record']
            lifetime = record_label(record)
            print(f"  {event['operation']} — {event['recorded_at']}; {lifetime}; {diagnostic_text(record['reason'])}")
            print('    Recorded at:', event['head'] or 'without Git history')
            for old in record['history']:
                prior = record_label(old)
                print(f"    Prior rationale ({prior}): {diagnostic_text(old['reason'])}")
    if result.get('retained_deferral'):
        record = result['retained_deferral']
        print('\nRetained deferral record (may be historical):')
        print(json.dumps(record, indent=2, ensure_ascii=True))
    if result['journal_context'].strip():
        print('\nRetained journal section context (not independently verified):')
        print(display_diff(result['journal_context'].rstrip('\r\n')))


def _human_impact(result):
    print('Reopen impact for', result['task'])
    if 'disposition' in result:
        print('Planning disposition:', result['disposition'])
        if 'state' in result:
            print('Lifecycle:', result['state'])
        _human_planning_decision(result)
    print('Model request:', model_text(result['model_override']))
    for row in result['affected']:
        axes = '; disposition ' + row['disposition'] if 'disposition' in row else ''
        if 'state' in row:
            axes += '; lifecycle ' + row['state']
        print(f"  {row['task']} — {diagnostic_text(row['title'])} ({'direct' if row['direct'] else 'transitive'}{axes})" + model_indicator(row['model_override']))
        for edge in row['path']:
            via = ' via joint member ' + edge['member'] if edge['member'] != edge['task'] else ''
            print(f"    {edge['task']} depends on {edge['prerequisite']} ({', '.join(edge['kinds'])}){via}")
    print('Required --also IDs:', ', '.join(result['required_also']) or 'none')
    print('Pending dependants (unchanged):', ', '.join(result['pending_dependants']) or 'none')


def _human_scheduling(report):
    title = 'Scheduling policy preview' if report['preview'] else 'Scheduling policy'
    bands = ', '.join(row['name'] for row in report['bands'])
    print(title + ':' + (f' bands {bands};' if bands else '') +
          (' categories ' + ', '.join(f'{c["name"]} ×{c["weight"]}' for c in report['categories']) +
           f'; fallback {report["fallback"]}' if report['categories'] else ''))
    window = report.get('window')
    if window is not None:
        counts = ', '.join(f'{name} {n}' for name, n in window['counts'].items())
        print(f'Completion window: {window["status"]}; {min(window["retained"], window["limit"])} of {window["limit"]} recent units ({counts})'
              + ('; recorded under a different policy' if window['policy_changed'] else ''))
    for warning in report['warnings']:
        print('Warning: ' + warning)


def _human_plan(result):
    print('Current:', result['current']['task'] if result['current'] else 'none')
    print(f'Remaining: {result["pending_tasks"]}; Git HEAD: {(result["head"] or "unavailable")[:12]}')
    _human_off_plan(result)
    if 'scheduling' in result:
        _human_scheduling(result['scheduling'])
    print('\nRecommended next work (advisory; later rows assume earlier completions):')
    for index, row in enumerate(result['forecast'], 1):
        label = ' + '.join(f'{ident} — {diagnostic_text(title)}' for ident, title in zip(row['tasks'], row['titles']))
        availability = 'ready now' if row['ready_now'] else 'after prior forecast work'
        if row['fallback']:
            availability = f'still deferred; {wait_label(row)}'
        if row['blockers']:
            availability += '; waiting for ' + ', '.join(
                x['task'] + ''.join(f' ({k})' for k in x['kinds'] if k.startswith('start barrier of '))
                for x in row['blockers'])
        if any(x['state'] == 'reconsider now' for x in row['deferrals']):
            availability += '; deferral expired — reconsider now'
        if policy_label(row):
            availability += '; ' + policy_label(row)
        print(f'{index}. {label} [{availability}]' + unit_model_indicator(row['unit_model']))
        if skipped_label(row):
            print('   Skipped: ' + skipped_label(row))
        _human_claim(row, indent='   ')
    exclusions = result.get('model_exclusions')
    if exclusions:
        print(f'Excluded by model request: {exclusions["pending_units"]} pending unit(s), '
              f'{len(exclusions["ready_units"])} ready now.')
    if not result['forecast'] or result['after_forecast'] in {'all ready work deferred', 'all ready work excluded by model',
                                                              'unmet prerequisites'}:
        print('Forecast status:', result['after_forecast'])
    print('\nDeferrals:')
    for row in result['deferred']:
        print(f'{row["task"]}: {diagnostic_text(row["reason"])} ({wait_label(row)}; {row["state"]})')
        if row['history_note']:
            print(row['history_note'])
    if not result['deferred']:
        print('None.')


def _human_context(result):
    print('Canonical catalogue:', result['catalogue'])
    print(f'Work unit: {result["unit"]}; requested task: {result["task"]}')
    print('Planning disposition:', result['disposition'])
    _human_planning_decision(result)
    print('Unit model requests:', unit_model_text(result['unit_model']))
    if result['current']:
        print('Current:', result['current']['task'])
    if result['group_context']:
        print('\n' + display_diff(result['group_context']))
    for member in result['members']:
        print('\n' + display_diff(display_definition(member['definition'])))
        print('Planning disposition:', member['disposition'], '; lifecycle:', 'done' if member['complete'] else 'pending')
        _human_planning_decision(member)
        print('Model request:', model_text(member['model_override']))
        print('Test guidance:', json.dumps(member['test_guidance'], ensure_ascii=True))
        print('\nPrerequisite status for', member['task'] + ':')
        for dependency in member['dependencies']:
            state = 'complete' if dependency['complete'] else 'pending'
            print(f'- {dependency["task"]}: {state} ({", ".join(dependency["kinds"])})')
        if not member['dependencies']:
            print('None.')
        if not member['enabled']:
            print('Optional work: excluded from default selection.')
    _human_inherited_context(result)
    print('\nOutstanding work-unit prerequisites:', ', '.join(x['task'] for x in result['blockers']) or 'none')
    for entry in result['deferrals']:
        print(f'Deferral {entry["task"]}: {diagnostic_text(entry["reason"])} ({wait_label(entry)}; {entry["state"]})')
    print('\nLinked documents (relative to the catalogue):')
    for link in result['documents']:
        print(f'- {diagnostic_text(link["label"])}: {diagnostic_text(link["target"])}')
    if not result['documents']:
        print('None.')


def _human_sequence(result):
    rows = result['sequences'] if 'sequences' in result else [result]
    if not rows:
        print('No sequences defined.')
    for row in rows:
        if row.get('operation') == 'remove':
            print(('Would remove' if row['dry_run'] else 'Removed') + ' sequence ' + row['sequence'] +
                  '; task definitions, explicit dependencies, and completion journal retained.')
            continue
        print(f"{row['sequence']} — {diagnostic_text(row['title'])} ({row['done']}/{row['total']} done; {row['status']})")
        if 'size_policy' in row:
            size = row['size_policy']
            print(f"  Size policy: {size['count']} {size['basis']} members; maximum {size['max_members']}; "
                  f"mode {size['mode']}; " + ('over limit' if size['over_limit'] else 'within limit'))
        _human_disposition_counts(row)
        if row['description']:
            print(display_diff(row['description']))
        if row.get('closure'):
            gate = row['closure']
            print(f"  Closing gate: {gate['gate']}; {'closed' if gate['closed'] else 'pending'}; commentary: status {gate['history_task']} --history")
        for number, member in enumerate(row['members'], 1):
            print(f"  {number}. {member['task']} — {diagnostic_text(member['title'])} [{member['state']}; disposition {member['disposition']}; {member['status']}]" + model_indicator(member['model_override']))


def _human_preview(result):
    print('Preview only; no files written and no identities reserved.')
    if not result['can_apply']:
        print('Needs explicit decisions before application.')
        _human_impact(result)
        return
    print('Operation:', result['operation'], result.get('sequence') or ', '.join(result.get('tasks', [])))
    for row in result['files']:
        print('  ' + ('Would change: ' if row['changed'] else 'Unchanged: ') + row['path'])
    for ident, changes in result.get('fields', {}).items():
        if 'model_override' in changes:
            delta = changes['model_override']
            print(f'  {ident} model_override: ' + model_text(delta['before']) + ' -> ' + model_text(delta['after']))
    for row in result.get('eligibility_changes', []):
        print(f"  {row['task']}: {row['before'] or 'absent'} -> {row['after']}")
    if result.get('completion'):
        print('Completion:', 'new event' if result['completion']['new_event'] else 'exact retry; no new event')
        print(result['completion']['message'].rstrip())
    if result.get('note'):
        print('Progress note:', 'new observation' if result['note']['new_event'] else 'exact retry; no new note')
        print(result['note']['message'].rstrip())
        print('Not completion evidence; task definition, selection, and scheduling are unchanged.')
    if result.get('planning') and result['operation'] == 'add':
        print('Planning disposition:', result['planning']['after'], '(new capture)')
        reason = result['planning']['reason']
        print('Capture rationale:', diagnostic_text(reason) if reason is not None else 'not recorded')
    if result.get('catalogue_diff'):
        print(display_diff(result['catalogue_diff']), end='')
    print('Applying later revalidates the current project; this preview is not a reservation.')


def _run(argv=None, *, parser=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if parser is None:
        parser = build_parser(json_mode=wants_json(argv))
    args = parser.parse_args(argv)
    parser.command = args.command
    command = args.command
    if command in {'providers', 'model'}:
        _merge_provider_options(args, parser)
        if command == 'providers':
            from .provider_admin import run_cli
        else:
            from .model_describe import run_cli
        return run_cli(args, parser)
    if command == 'disposition':
        from .commitments import arguments
        try:
            commitment_arguments = arguments(args)
        except TaskError as error:
            parser.error(str(error))
    if command == 'move':
        from .moves import request_from_arguments
        try:
            move_request = request_from_arguments(args)
        except TaskError as error:
            parser.error(str(error))
    if command == 'check' and args.model_scope is not None and not (args.models or args.strict_models):
        parser.error('--model-scope requires --models or --strict-models')
    sequence = getattr(args, 'sequence', False)
    milestone = getattr(args, 'milestone', False)
    release = getattr(args, 'release', False)
    delivery = getattr(args, 'delivery', False)
    from .milestone_cli import validate_arguments as validate_milestone_arguments
    validate_milestone_arguments(args, parser)
    if sequence and command != 'done' and getattr(args, 'include_optional', False):
        parser.error('--include-optional is a task operation/planning option, not a sequence option')
    if sequence and command == 'status' and args.tree:
        parser.error('status --tree is for task parentage, not sequence containers')
    if sequence and command == 'status' and args.context:
        parser.error('status --sequence already includes its description and members; --context is for tasks')
    if command in {'add', 'edit'}:
        if sequence:
            if not args.task:
                parser.error('add --sequence requires a sequence name')
            if any(getattr(args, field, None) is not None for field in ('priority', 'requires', 'after', 'unit', 'labels', 'add_labels', 'remove_labels', 'aliases', 'in_sequence', 'group', 'parent', 'model_provider', 'model_spec', 'model_spec_file', 'model_validation', 'disposition', 'reason', 'reason_file', 'test_guidance')) or getattr(args, 'reason_editor', False) or args.clear_test_guidance or args.clear_model or getattr(args, 'clear_unit', False) or getattr(args, 'clear_parent', False):
                parser.error('sequence fields are --title, a description source (--description/--description-file/--editor), --items and start barriers')
        elif args.items is not None and not milestone and not release:
            parser.error('--items requires --sequence or --milestone')
        if not (sequence or milestone or release) and (args.start_requires is not None or args.start_after is not None):
            parser.error('--start-requires/--start-after require --sequence, --milestone or --release')
        if command == 'add':
            if (sequence or milestone or release) and (args.resolution is not None or args.resolution_target is not None or
                    args.evidence_note or args.evidence_message is not None or args.request_id is not None):
                parser.error('resolution, evidence and creation retry options require task creation')
            off_plan = args.disposition in ('unplanned', 'rejected')
            if not off_plan and (args.reason is not None or args.reason_file is not None or args.reason_editor):
                parser.error('capture reasons require add --disposition unplanned or rejected')
            if args.reason_editor and (args.disposition != 'rejected' or args.dry_run or args.editor):
                parser.error('--reason-editor requires rejected creation; no --dry-run or simultaneous --editor')
            if args.disposition == 'rejected' and args.reason_file is None and not args.reason_editor:
                from .disposition_transitions import normalize_reason
                try:
                    normalize_reason(args.reason, required=True)
                except TaskError as error:
                    parser.error(str(error))
            if off_plan and args.in_sequence is not None:
                parser.error('off-plan capture cannot use --in-sequence; delivery placement requires planned work')
            if off_plan and args.task is not None and args.task.startswith('G'):
                parser.error('gates must be planned; off-plan capture requires a non-gate task ID')
            if sum(value == '-' for value in (args.description_file, args.model_spec_file, args.reason_file)) > 1:
                parser.error('description, model specification, and capture reason cannot share stdin')
        from .model_authoring import check_model_options
        try:
            check_model_options(provider=args.model_provider, spec=args.model_spec,
                                spec_file=args.model_spec_file, clear=args.clear_model,
                                description_file=args.description_file)
        except TaskError as error:
            parser.error(str(error))
        if args.model_validation is not None and args.model_provider is None:
            parser.error('--model-validation requires an explicitly supplied provider/specification pair')
    if command in {'add', 'edit'} and args.test_guidance is not None:
        from .storage import decode_json
        from .test_guidance import validate
        try:
            args.test_guidance = validate(decode_json(args.test_guidance, 'test guidance'), code='invalid_arguments')
        except TaskError as error:
            parser.error(str(error))
    if command == 'edit' and args.also:
        if sequence:
            parser.error('--also addresses tasks, not sequence containers')
        if args.editor:
            parser.error('--also cannot use --editor; use shared inline text, a file, or stdin')
        from .operations import _edit_targets
        try:
            _edit_targets(args.task, args.also)
        except TaskError as error:
            parser.error(str(error))
    if command == 'add' and args.task and args.group is not None:
        parser.error('explicit ID cannot be combined with --group')
    if sequence and command == 'remove' and (len(args.tasks) != 1 or args.allow_done):
        parser.error('remove --sequence takes one sequence ID and does not accept --allow-done')
    inventory_view = command == 'status' and not (milestone or release or delivery) and (args.all or args.labels or args.roadmap or args.review or args.rejected or any(
        getattr(args, name) is not None for name in
        ('search', 'state', 'disposition', 'parent', 'group', 'label', 'label_mode', 'label_scope', 'model_provider', 'has_model', 'min_priority', 'max_priority', 'sort', 'limit', 'offset')))
    if inventory_view and (args.task or sequence or args.context or args.history or args.impact or args.dependencies or args.tree):
        parser.error('inventory filters/--all cannot be combined with a task ID, --sequence, or an item view')
    if command == 'status':
        if args.resolution is not None and not args.rejected:
            parser.error('--resolution requires --rejected')
        if args.label_scope is not None and not args.labels:
            parser.error('--label-scope requires --labels')
        if (args.member_limit is not None or args.all_members) and not (args.labels or args.roadmap):
            parser.error('--member-limit and --all-members require --labels or --roadmap')
        if (args.only_release or args.only_milestone) and not args.roadmap:
            parser.error('--only-release and --only-milestone require --roadmap')
        if args.roadmap and any(getattr(args, name) not in (None, False, []) for name in
                                ('search', 'disposition', 'parent', 'group', 'label_scope', 'model_provider', 'has_model',
                                 'min_priority', 'max_priority', 'blocker_detail')):
            parser.error('--roadmap accepts --label, --label-mode, --state, --sort, --only-release, --only-milestone, '
                         '--member-limit/--all-members and --limit/--offset over releases')
        if args.roadmap and 'removed' in (args.state or ()):
            parser.error('--roadmap shows live work; inspect archives with status ID --history')
        if args.member_limit is not None and args.member_limit < 1:
            parser.error('--member-limit must be a positive integer')
        if args.blocker_detail is not None and not (args.labels or args.milestone or args.release or args.delivery):
            parser.error('--blocker-detail/--blocker-paths require --labels, --milestone, --release or --delivery')
        if args.id and not (args.review or args.rejected):
            parser.error('status --id requires --review or --rejected; use next --id or plan --id for implementation recommendations')
        if args.rejected and (any(value != 'rejected' for value in args.disposition or ()) or
                              'removed' in (args.state or ())):
            parser.error('--rejected is live rejected decisions only; use --disposition rejected --state removed for archives')
        if args.review and (any(value != 'unplanned' for value in args.disposition or ()) or
                            'removed' in (args.state or ())):
            parser.error('--review is live unplanned work only; use --disposition for other dispositions or archives')
    if command == 'status' and args.history and (not args.task or sequence):
        parser.error('status --history requires a task ID and cannot address a sequence')
    if command == 'status' and args.dependencies and (not args.task or sequence):
        parser.error('status --dependencies requires a task ID and cannot address a sequence')
    if command == 'status' and args.impact and (not args.task or sequence):
        parser.error('status --impact requires a task ID and cannot address a sequence')
    if command == 'status' and args.context and not args.task:
        parser.error('status --context requires a task ID')
    if getattr(args, 'dry_run', False) and getattr(args, 'editor', False):
        parser.error('--dry-run cannot launch --editor; use inline text or an existing input file')
    if command == 'select' and args.clear and args.reason:
        parser.error('select --clear does not accept --reason')
    if command == 'plan':
        if args.next is not None and (args.id or args.ready):
            parser.error('plan --next cannot be combined with --id or --ready')
        if args.policy is not None and args.ready:
            parser.error('plan --policy cannot be combined with --ready')
        args.next = 1 if args.id else args.next
    if getattr(args, 'resolve_model', False):
        if getattr(args, 'id', False):
            parser.error('--resolve-model cannot be combined with --id (including --json)')
        if command == 'select' and args.clear:
            parser.error('--resolve-model cannot be combined with select --clear')
        if command == 'status' and not (args.task or inventory_view or args.tree or sequence):
            parser.error('--resolve-model requires an addressed task, inventory, tree, or sequence view')
    root = None
    draft = None
    model_validator = None
    from contextlib import ExitStack
    reviewed = ExitStack()
    if args.progress:
        from .progress import reporting, stderr_lines
        reviewed.enter_context(reporting(stderr_lines))
    if getattr(args, 'detail', False) and not getattr(args, 'dry_run', False):
        parser.error('--detail requires --dry-run')
    if command == 'read' and args.stdin and (args.args is not None or args.options is not None):
        parser.error('read --stdin takes each request from stdin; omit --args and --options')
    try:
        from .preview import detailed
        reviewed.enter_context(detailed(getattr(args, 'detail', False)))
        if command == 'edit':
            from .labels import LABEL_FIELDS, normalize_label_changes
            normalize_label_changes({key:getattr(args,key) for key in LABEL_FIELDS if getattr(args,key,None) is not None})
        root = (args.root or (Path.cwd() if command == 'init' else discover_root())).resolve()
        if command == 'prerequisites':
            from .prerequisite_ops import run_cli
            return run_cli(root, args)
        if command == 'baseline':
            from .baselines import run_cli
            return run_cli(root, args)
        if command == 'apply':
            from .apply_cli import run_cli
            return run_cli(root, args)
        if command in ('revision', 'watch'):
            from .change_cli import run_cli
            return run_cli(root, args)
        if command == 'read':
            from .read_cli import run_cli
            return run_cli(root, args)
        if milestone or release or delivery:
            from .milestone_cli import run_cli as milestone_cli
            return milestone_cli(root, args)
        generation = None
        if command in GENERATION_COMMANDS and not (command == 'add' and args.disposition == 'rejected' and not sequence) \
                and (args.expected_revision is not None or getattr(args, 'dry_run', False)):
            # Whole-generation review (45.03): the same token and writer-lock guard as
            # the API's expected_revision. Rejected creation keeps its request token.
            from .api_revision import capture_generation, guard
            if args.expected_revision is not None and not re.fullmatch(r'[0-9a-f]{64}', args.expected_revision):
                raise TaskError('--expected-revision must be a 64-character lowercase SHA-256 revision',
                                code='invalid_arguments')
            token, generation = capture_generation(root, include_optional=args.include_optional)
            if args.expected_revision is not None:
                require(args.expected_revision == token,
                        'project changed since the reviewed preview (including Git, UTC date or lease expiry); preview again',
                        code='conflict', details={'reason': 'stale_revision', 'publication': 'not-started', 'recovery': 'none'})
                reviewed.enter_context(guard(generation))
                args.expected_revision = None
        model_input = None
        if command in {'add', 'edit'} and not sequence:
            from .model_authoring import capture_model_input
            model_input = capture_model_input(root, provider=args.model_provider, spec=args.model_spec,
                                              spec_file=args.model_spec_file, clear=args.clear_model,
                                              description_file=args.description_file,
                                              edit_targets=(args.task, *args.also) if command == "edit" else (),
                                              edit_fields=([key for key in ('title', 'priority', 'description', 'requires',
                                                                           'after', 'unit', 'labels', 'aliases', 'parent', 'test_guidance')
                                                            if getattr(args, key, None) is not None]
                                                           + (['description'] if args.description_file is not None else [])
                                                           + (['labels'] if any(getattr(args,key,None) is not None for key in ('add_labels','remove_labels')) else [])
                                                           + (['parent'] if getattr(args, 'clear_parent', False) else [])
                                                           + (['unit'] if getattr(args, 'clear_unit', False) else [])
                                                           + (['test_guidance'] if args.clear_test_guidance else [])),
                                              references=[*(args.requires or ()), *(args.after or ()),
                                                          *([args.parent] if args.parent is not None else [])])
        if model_input is not None and model_input.value is not None:
            from .model_validation import ModelAuthoringValidation
            model_validator = ModelAuthoringValidation(args.model_validation)
        if getattr(args, 'reason_editor', False):
            from .planning_reason import prepare_reason_editor
            targets = tuple([args.task, *args.also]) if command == 'disposition' else args.task
            draft = prepare_reason_editor(root, command, targets,
                group=getattr(args, 'group', None), parent=getattr(args, 'parent', None),
                include_optional=args.include_optional, json_mode=args.json)
            args.reason = draft.text
            if command == 'disposition':
                commitment_arguments.update(reason=draft.text, _editor_revision=draft.revision)
        if getattr(args, 'editor', False):
            from .authoring import prepare_editor
            from .text_input import CAPTURE_DESCRIPTION_MAX_BYTES
            draft = prepare_editor(root, command, args.task, sequence=sequence,
                                   group=getattr(args, 'group', None), parent=getattr(args, 'parent', None),
                                   include_optional=args.include_optional, json_mode=args.json,
                                   max_utf8_bytes=(CAPTURE_DESCRIPTION_MAX_BYTES
                                       if command == 'add' and args.disposition in ('unplanned', 'rejected') else None))
            if command in {'done', 'note'}:
                args.message = draft.text
            else:
                args.description = draft.text
        revision = draft.revision if draft is not None else None
        if sequence and command in {'add', 'edit', 'remove'}:
            tracker, result = change_sequence(
                root, command, args.tasks[0] if command == 'remove' else args.task,
                title=getattr(args, 'title', None), description=getattr(args, 'description', None),
                description_file=getattr(args, 'description_file', None), items=getattr(args, 'items', None),
                dry_run=getattr(args, 'dry_run', False), expected_revision=revision,
                start_requires=getattr(args, 'start_requires', None), start_after=getattr(args, 'start_after', None))
        elif command in {'claim', 'renew', 'release', 'takeover'}:
            from .claim_operations import claim_task
            tracker, result = claim_task(root, args.task, claimant=args.claimant, operation=command,
                lease=getattr(args,'lease',None), force=getattr(args,'force',False), reason=args.reason,
                request_id=args.request_id, expected_revision=args.expected_revision, dry_run=args.dry_run,
                include_optional=args.include_optional)
        elif command == 'disposition':
            from .commitments import disposition_tasks
            tracker, result = disposition_tasks(root, [args.task, *args.also], args.to, **commitment_arguments)
        elif command == 'reorder':
            from .reorders import reorder_containers
            order = None if args.reorder_order is None else [n.strip() for n in args.reorder_order.split(',') if n.strip()]
            tracker, result = reorder_containers(root, args.reorder_kind, args.name, before=args.reorder_before,
                                                 after=args.reorder_after, first=args.reorder_first,
                                                 last=args.reorder_last, order=order, chain=args.reorder_chain,
                                                 dry_run=args.dry_run)
        elif command == 'rename':
            from .renames import cli_pairs, rename_containers
            require(args.dry_run or generation is not None,
                    'rename requires --expected-revision: the generation_revision from --dry-run or `queuetie revision`',
                    code='invalid_arguments')
            tracker, result = rename_containers(root, cli_pairs(args), dry_run=args.dry_run)
        elif command == 'move':
            from .moves import move_tasks
            tracker, result = move_tasks(root, move_request, request_file=args.request_file,
                                         expected_revision=args.expected_revision, dry_run=args.dry_run)
        elif command == 'init':
            paths = {key: getattr(args, key + '_file') for key in ('tasks', 'todo', 'done', 'state', 'policy')
                     if getattr(args, key + '_file') is not None}
            tracker = initialize(root, paths=paths, optional_groups=args.optional_group)
            result = {'operation': 'init', 'result': 'ok', **_summary(tracker)}
        elif command == 'note':
            from .notes import note_task
            tracker, result = note_task(root, args.task, message=args.message, message_file=args.message_file,
                                        request_id=args.request_id, expected_revision=revision, dry_run=args.dry_run)
        elif command == 'done':
            tracker = done_task(root, args.task, message_file=args.message_file, message=args.message,
                                    no_message=args.no_message, include_optional=args.include_optional, expected_revision=revision,
                                    dry_run=args.dry_run, sequence=sequence, expected_acceptance=args.expected_acceptance,
                                    claimant=args.claimant)
            result = {'operation': 'done', 'task': tracker.closing_gate(args.task) if sequence else args.task, 'result': 'ok',
                      'current': tracker.state['current'], 'head': tracker.head}
            if sequence:
                result.update(sequence=args.task, closed=tracker.tasks[result['task']].done)
        elif command in {'reopen', 'restore'}:
            from .lifecycle import reopen_task, restore_task
            if command == 'reopen':
                tracker, result = reopen_task(root, args.task, reason=args.reason, also=args.also,
                                              dry_run=args.dry_run, include_optional=args.include_optional)
            else:
                tracker, result = restore_task(root, args.task, reason=args.reason, dry_run=args.dry_run,
                                               include_optional=args.include_optional)
        elif command == 'remove':
            tracker, result = remove_tasks(root, args.tasks, allow_done=args.allow_done,
                                           dry_run=args.dry_run, include_optional=args.include_optional)
        elif command == 'edit':
            changes = {key: getattr(args, key) for key in ('title', 'priority', 'description', 'requires', 'after', 'unit', 'labels', 'add_labels', 'remove_labels', 'aliases', 'parent')
                       if getattr(args, key) is not None}
            if args.test_guidance is not None or args.clear_test_guidance:
                changes['test_guidance'] = args.test_guidance
            if args.clear_parent:
                changes['parent'] = None
            if args.clear_unit:
                changes['unit'] = None
            tracker = edit_task(root, args.task, also=args.also, changes=changes, description_file=args.description_file,
                                include_optional=args.include_optional, expected_revision=revision, dry_run=args.dry_run, _model_input=model_input, _model_validator=model_validator)
            result = ({'operation': 'edit', 'result': 'ok', 'tasks': tracker.edited_tasks,
                       'items': [tracker.status(i) for i in tracker.edited_tasks],
                       'head': tracker.head, 'current': tracker.state['current']} if args.also else
                      {'operation': 'edit', 'result': 'ok', **tracker.status(tracker.edited_tasks[0])})
        elif command == 'add':
            from .resolutions import arguments as resolution_arguments
            tracker = add_task(root, args.task, title=args.title, description=args.description or '',
                               description_file=args.description_file, priority=args.priority,
                               in_sequence=args.in_sequence, in_milestone=args.in_milestone, group=args.group, parent=args.parent,
                               disposition=args.disposition or 'planned', reason=args.reason, reason_file=args.reason_file, test_guidance=args.test_guidance,
                               requires=args.requires or [], after=args.after or [], unit=args.unit, labels=args.labels or [], aliases=args.aliases or [],
                               include_optional=args.include_optional, expected_revision=args.expected_revision or revision,
                               _editor_revision=revision,
                               request_id=args.request_id, **resolution_arguments(args),
                               dry_run=args.dry_run, _model_input=model_input, _model_validator=model_validator)
            result = {'operation': 'add', 'result': 'ok', **tracker.status(tracker.added_task)}
        elif command in {'sync', 'select', 'defer', 'undefer'}:
            tracker = change_state(root, command, ident=getattr(args, 'task', None),
                             clear=getattr(args, 'clear', False), reason=getattr(args, 'reason', ''),
                             interval=getattr(args, 'for_commits', None),
                             indefinite=getattr(args, 'indefinite', False), until=getattr(args, 'until', None),
                             include_optional=args.include_optional, count=getattr(args, 'next', None),
                             claimant=getattr(args, 'claimant', None), dry_run=getattr(args, 'dry_run', False),
                             expected_revision=getattr(args, 'expected_revision', None))
            result = {'operation': command, 'head': tracker.head, 'current': tracker.state['current'], 'result': 'ok'}
            if command == 'select':
                selected = tracker.state['current']
                task = tracker.tasks[selected['task']] if selected else None
                result.update(model_override=task.model_override if task else None,
                              unit_model=tracker.unit_model(task.key) if task else None)
            if command in {'defer', 'undefer'}:
                result.update(task=tracker.resolve_id(args.task), deferral=tracker.deferral(args.task))
        else:
            tracker = Tracker(root, include_optional=args.include_optional)
            if command == 'status':
                result = (tracker.sequence_status(args.task) if sequence else
                          tracker.roadmap_status(releases=args.only_release, milestones=args.only_milestone,
                                                 labels=args.label or [], label_mode=args.label_mode or 'any',
                                                 states=args.state or [], sort=args.sort or 'catalogue',
                                                 member_limit=None if args.all_members else 50 if args.member_limit is None
                                                 else args.member_limit, limit=args.limit,
                                                 offset=0 if args.offset is None else args.offset) if args.roadmap else
                          tracker.label_status(scope=args.label_scope or 'all', search=args.search, states=args.state or [],
                                            dispositions=args.disposition or [], parents=args.parent or [], groups=args.group or [],
                                            labels=args.label or [], label_mode=args.label_mode or 'any', providers=args.model_provider or [],
                                            has_model=args.has_model, min_priority=args.min_priority, max_priority=args.max_priority,
                                            sort=args.sort or 'catalogue', limit=args.limit, offset=0 if args.offset is None else args.offset,
                                            member_limit=None if args.all_members else 50 if args.member_limit is None else args.member_limit,
                                            blocker_detail=args.blocker_detail or 'summary') if args.labels else
                          tracker.review(search=args.search, states=args.state or [], parents=args.parent or [],
                                         groups=args.group or [], labels=args.label or [], label_mode=args.label_mode or 'any',
                                         providers=args.model_provider or [], has_model=args.has_model,
                                         min_priority=args.min_priority, max_priority=args.max_priority,
                                         sort=args.sort or 'catalogue', limit=50 if args.limit is None else args.limit,
                                         offset=0 if args.offset is None else args.offset) if args.review else
                          tracker.rejected(search=args.search, states=args.state or [], parents=args.parent or [],
                                           resolution=args.resolution,
                                           groups=args.group or [], labels=args.label or [], label_mode=args.label_mode or 'any',
                                           providers=args.model_provider or [], has_model=args.has_model,
                                           min_priority=args.min_priority, max_priority=args.max_priority,
                                           sort=args.sort or 'catalogue', limit=50 if args.limit is None else args.limit,
                                           offset=0 if args.offset is None else args.offset) if args.rejected else
                          tracker.inventory(search=args.search, states=args.state or [], groups=args.group or [], labels=args.label or [], label_mode=args.label_mode or 'any',
                                            dispositions=args.disposition or [], parents=args.parent or [],
                                            providers=args.model_provider or [], has_model=args.has_model,
                                            min_priority=args.min_priority, max_priority=args.max_priority,
                                            sort=args.sort or 'catalogue', limit=args.limit,
                                            offset=0 if args.offset is None else args.offset) if inventory_view else
                          tracker.tree(args.task) if args.tree else
                          tracker.reopen_impact(args.task) if args.impact else
                          tracker.status(args.task, context=args.context, history=args.history, dependencies=args.dependencies) if args.task else _summary(tracker))
            elif command == 'next':
                result = tracker.next_task(claimant=args.claimant)
            elif command == 'plan':
                if args.policy is not None:
                    from .scheduling import read_preview
                    policy = read_preview(Path(args.policy))
                else:
                    policy = None
                result = (tracker.ready_units(exclude_models=args.exclude_models) if args.ready else
                          tracker.plan(args.next, policy=policy, exclude_models=args.exclude_models))
                if args.id and not args.json:
                    if result['forecast']:
                        if result['forecast'][0]['fallback']:
                            print('Deferred candidate: inspect plan/status and undefer before selection.', file=sys.stderr)
                        print(result['forecast'][0]['tasks'][0])
                        return 0
                    if result['pending_tasks'] == 0:
                        print('no_task')
                        return 0
                    print('No recommendation: ' + result['after_forecast'], file=sys.stderr)
                    return 3
            elif command == 'check':
                from .validation import check_project
                result = check_project(tracker, generated=args.generated, count=args.next,
                                       strict_evidence=args.strict_evidence, models=args.models,
                                       strict_models=args.strict_models, model_scope=args.model_scope,
                                       single_model_units=args.single_model_units)
            elif command == 'compare':
                from .comparison import compare_catalogues
                result = compare_catalogues(tracker, args.catalogue)
                code = int(any(result.values()))
                if args.json:
                    write_json(success(command, result, exit_code=code))
                else:
                    print(json.dumps(result, indent=2, ensure_ascii=True))
                return code
        if getattr(args, 'dry_run', False) and command in {'select', 'defer', 'undefer'}:
            result = tracker.preview
        if getattr(args, 'dry_run', False) and command in {'add', 'edit', 'done'} and (not sequence or command == 'done'):
            result = tracker.preview
        if generation is not None and getattr(args, 'dry_run', False) and isinstance(result, dict):
            # Never attach an earlier generation's token to a preview that raced a writer.
            generation.validate(root)
            result = {**result, 'generation_revision': token}
        if model_validator is not None and model_validator.report is not None:
            result['model_validation'] = model_validator.report
        if command in {'init','add','edit','done','sync','select','defer','undefer','note',
                       'move','disposition','reopen','restore','remove'}:
            from .sequence_size import annotate
            annotate(tracker, result)
        if getattr(args, 'resolve_model', False):
            from .model_inspection import resolve_model_report
            result = resolve_model_report(tracker, result)
        if draft is not None:
            try:
                draft.replay_diagnostics()
                draft.discard()
            except OSError as error:
                print(f'queuetie: update published, but draft cleanup failed at {draft.path}: {error}', file=sys.stderr)
            draft = None
        exit_code = (3 if command == 'plan' and args.id and not result['forecast'] and result['pending_tasks'] or
                     command == 'next' and result['selection_status'] == 'all-claimed' else 0)
        if args.json:
            write_json(success(command, result, exit_code=exit_code))
        elif command in {'claim', 'renew', 'release', 'takeover'}:
            print(json.dumps(result, indent=2, ensure_ascii=True))
        elif command == 'disposition':
            from .commitments import human_disposition
            print(human_disposition(result), end='')
        elif command == 'move' and getattr(args, 'summary', False):
            from .milestone_reorganization import summary_lines
            if 'summary' not in result:
                print('No impact summary: this preview is not a milestone reorganization (no delivery section).')
            else:
                print('\n'.join(summary_lines(result['summary'])))
        elif command == 'move':
            from .sequence_transfer_presentation import human_transfer
            print(human_transfer(result), end='')
        elif command == 'rename':
            from .renames import human_lines
            print('\n'.join(human_lines(result)))
        elif command == 'reorder':
            from .reorders import human_lines as reorder_lines
            print('\n'.join(reorder_lines(result)))
        elif getattr(args, 'dry_run', False):
            _human_preview(result)
        elif sequence and command == 'done':
            print(f"Closed sequence {args.task} through {result['task']}; completion commentary recorded in {tracker.config.names['done']}.")
        elif sequence:
            _human_sequence(result)
        elif command == 'status':
            if args.id:
                # This is an explicitly addressed review page, not a candidate
                # stream. Do not print no_task for a filter/page with no rows.
                for row in result['items']:
                    print(row['task'])
            elif args.labels:
                _human_labels(result)
            elif args.roadmap:
                from .roadmap import render_markdown
                print('\n'.join(render_markdown(result, plain=True)).rstrip())
            elif inventory_view:
                _human_inventory(result)
            elif args.dependencies:
                _human_dependencies(result)
            elif args.history:
                _human_history(result)
            elif args.impact:
                _human_impact(result)
            elif args.context and tracker.resolve_id(args.task) in tracker.tasks:
                _human_context(result)
            else:
                _human_status(result)
        elif command == 'next':
            for skipped in result.get('claim_skips', ()):
                print('Skipped ' + skipped['task'] + ': claimed by ' + skipped['claim']['claimant'] + ' until ' + skipped['claim']['expires_at'],
                      file=sys.stderr if args.id else sys.stdout)
            if args.id and result['selection_status'] == 'all-claimed':
                print('No claimable work: all eligible planned work is claimed by others.', file=sys.stderr)
            elif args.id:
                print(result['task'] or 'no_task')
            elif result['task']:
                print(f"{result['task']} — {result['title']} [{result['status']}]" + model_indicator(result['model_override'])
                      + unit_model_indicator(result['unit_model']))
                _human_claim(result)
            elif result['selection_status'] == 'all-claimed':
                print('All eligible planned work is claimed by other claimants.')
            elif result['selection_status'] == 'no-planned-work':
                print('No authorized planned implementation work.')
                _human_off_plan(result)
            else:
                print('No unfinished authorized work.')
        elif command == 'plan':
            if args.ready:
                for row in result:
                    labels = ', '.join(row['tasks'])
                    deferrals = '; '.join(f"{d['task']}: {d['state']} ({wait_label(d)})"
                                          for d in row['deferrals'])
                    print(labels + (' — ' + deferrals if deferrals else ' — ready')
                          + unit_model_indicator(row['unit_model']))
                    _human_claim(row, indent='  ')
                if not result:
                    plan = tracker.plan(1)
                    if plan['queue_status'] == 'no-planned-work':
                        print('No authorized planned implementation work.')
                    elif args.exclude_models:
                        print('No prerequisite-ready work units without an excluded model request.')
                    else:
                        print('No prerequisite-ready work units.')
                    _human_off_plan(plan)
            else:
                _human_plan(result)
        elif command in {'reopen', 'restore'}:
            if result.get('affected') is not None:
                _human_impact(result)
            label = 'Would apply' if args.dry_run and result['can_apply'] else 'Needs explicit decisions' if args.dry_run else 'Already applied' if result['already_applied'] else 'Applied'
            print(label + ': ' + command + ' ' + ', '.join(result.get('tasks', [args.task])))
            print('Completion journal preserved; no work automatically selected.')
        elif command == 'remove':
            print(('Would remove: ' if args.dry_run else 'Removed: ') + (', '.join(result['removed']) or 'none'))
            if result['already_removed']:
                print('Already removed: ' + ', '.join(result['already_removed']))
            print('Completion journal and selection history retained; IDs remain reserved.')
        elif command == 'edit' and args.also:
            print('Edited: ' + ', '.join(result['tasks']) + '; shared fields applied to the complete set.')
        elif command in {'add', 'edit'}:
            print(f'{command.capitalize()}ed {args.task}: {result["title"]} (priority {result["priority"]}).'
                  if command == 'edit' else f'Added {result["task"]}: {result["title"]}.')
        elif command == 'defer':
            print(f'Deferred {args.task}: {wait_label(result["deferral"])}; {result["deferral"]["reason"]}')
        elif command == 'undefer':
            print(f'Cleared deferral for {args.task}; prior reasons retained in status --history.')
        elif command == 'note':
            label = 'Already recorded' if result['already_recorded'] else 'Recorded'
            print(f'{label} progress note {result["note"]["operation_id"]} for {args.task}; no completion or scheduling changes.')
        elif command == 'done':
            print(f'Completed {args.task}; recorded in {tracker.config.names["done"]} and refreshed {tracker.config.names["todo"]}.')
        elif command == 'check' and 'model_check' in result:
            from .model_checks import human_model_check
            print(json.dumps({key: value for key, value in result.items() if key != 'model_check'},
                             indent=2, ensure_ascii=True))
            for line in human_model_check(result['model_check']):
                print(line)
        elif command == 'init':
            print(f'Initialized queuetie at {root}; {len(tracker.tasks)} tasks. Existing definitions and completion notes retained.')
        else:
            # Human fallback data can include raw requests and provider-owned
            # strings. Escape all controls/formats, including C1 and bidi.
            print(json.dumps(result, indent=2, ensure_ascii=True))
        if not args.json and getattr(args, 'resolve_model', False):
            from .model_inspection import human_model_resolutions
            for line in human_model_resolutions(result):
                print(line)
        if not args.json and model_validator is not None and model_validator.report is not None:
            from .model_validation import human_validation
            for line in human_validation(model_validator.report):
                print(line)
        if not args.json and command != 'check' and isinstance(result, dict):
            for warning in result.get('warnings', []):
                if warning.get('code') == 'sequence-size':
                    print('Warning: ' + warning['message'])
        return exit_code
    except KeyboardInterrupt:
        message = 'interrupted; inspect task status and run sync if publication had begun'
        if draft is not None:
            message = str(draft.retained_error(message))
        error = TaskError(message, code='interrupted', details={'draft_path': str(draft.path)} if draft else {})
        report_error(command, error, json_mode=args.json, exit_code=130)
        return 130
    except BrokenPipeError:
        return 0
    except (TaskError, OSError, UnicodeError) as error:
        if draft is not None:
            error = draft.retained_error(error)
        code = error_exit_code(error)
        report_error(command, error, json_mode=args.json, exit_code=code)
        if not args.json and getattr(error, 'details', {}).get('check', {}).get('model_check'):
            from .model_checks import human_model_check
            check = error.details['check']
            print(json.dumps({key: value for key, value in check.items() if key != 'model_check'},
                             indent=2, ensure_ascii=True), file=sys.stderr)
            for line in human_model_check(check['model_check']):
                print(line, file=sys.stderr)
        if not args.json and getattr(error, 'details', {}).get('model_validation'):
            from .model_validation import human_validation
            for line in human_validation(error.details['model_validation']):
                print(line, file=sys.stderr)
        return code
    finally:
        reviewed.close()


def main(argv=None):
    """Canonical entrypoint, including buffered output and argparse exits."""
    from .contract import flush_output
    argv = list(sys.argv[1:] if argv is None else argv)
    json_mode = wants_json(argv)
    code = 0
    parser_exit = None
    parser = None
    try:
        parser = build_parser(json_mode=json_mode)
        code = _run(argv, parser=parser)
    except BrokenPipeError:
        # This also covers parser and error-reporting writes outside _run's
        # ordinary workflow handler. Never retry or undo an accepted mutation.
        pass
    except KeyboardInterrupt:
        # Cover parser setup, validation and lazy adapter imports too. Before a
        # verb has actually been parsed its identity is unknown, never guessed
        # from raw tokens that could be argument values.
        error = TaskError('Interrupted; inspect task and provider trust state before retrying.', code='interrupted')
        code = 130
        try:
            report_error(None if parser is None else parser.command, error,
                         json_mode=json_mode, exit_code=code)
        except BrokenPipeError:
            code = 0
    except SystemExit as error:
        # Keep argparse's in-process help/usage exit behavior, but allow a late
        # EPIPE on its buffered stderr/stdout to use the same quiet pipe exit as
        # dispatched commands, rather than an unhandled exit or teardown 120.
        parser_exit = error
    broken = flush_output()
    if broken:
        return 0
    if parser_exit is not None:
        raise parser_exit
    return code


if __name__ == '__main__':
    raise SystemExit(main())
