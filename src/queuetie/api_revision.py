"""Host-only API revision guard at the existing native writer-lock boundary."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

from .errors import require

_ACTIVE = ContextVar('queuetie_api_command_revision', default=None)


@dataclass(frozen=True)
class CommandRevision:
    root: Path
    files: tuple
    head: str | None
    today: object
    now: object = None

    def validate(self, root):
        from .clock import today_utc
        from .config import Config
        from .history import git_head
        from .storage import snapshot
        require(Path(root).resolve() == self.root, 'API command root changed', code='conflict',
                details={'reason': 'root_mismatch'})
        config = Config.load(self.root)
        expected = dict(self.files)
        if self.now is not None:
            from .clock import now_utc
            from .state_storage import decode_state
            from .claim_state import expired
            raw = expected.get(config.state)
            leases = decode_state(raw, 'API claim revision').get('claims', {}) if raw else {}
            require(all(expired(lease,self.now) == expired(lease,now_utc()) for lease in leases.values()),
                    'lease expiry changed since API review', code='conflict', details={'reason':'stale_revision','publication':'not-started'})
        require(set(config.managed_paths()) == set(expected) and
                snapshot(expected) == expected and git_head(self.root) == self.head and today_utc() == self.today,
                'API snapshot changed before the native writer acquired its lock; capture again',
                code='conflict', details={'reason': 'stale_revision', 'publication': 'not-started'})


@contextmanager
def guard(revision):
    require(revision is None or type(revision) is CommandRevision, 'invalid internal API guard')
    token = _ACTIVE.set(revision)
    try:
        yield
    finally:
        _ACTIVE.reset(token)


def check_locked(root):
    revision = _ACTIVE.get()
    if revision is not None:
        revision.validate(root)


def capture_generation(root, *, include_optional=False):
    """(whole-generation token, guard) for a CLI review, exactly as the API facade captures one (45.03).

    The token is the Snapshot revision. Pending receipts are admitted so a
    native command still reaches its own exact-retry and recovery rules.
    """
    from .changes import revision_of
    from .tracker import Tracker
    tracker = Tracker(root, include_optional=include_optional, _allow_pending_completion=True,
                      _allow_pending_lifecycle=True, _allow_pending_removal=True, _allow_pending_planning=True,
                      _allow_pending_transfer=True, _allow_pending_claim=True)
    token = revision_of(tracker.root, include_optional, tracker.head, tracker.today, tracker._files,
                        tracker.state.get('claims'), tracker.now)
    return token, CommandRevision(tracker.root, tuple(tracker._files.items()), tracker.head, tracker.today, tracker.now)
