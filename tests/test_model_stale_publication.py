"""16.07: real validation, then adversarial handoff/publication changes.

Barriers establish ordering; timeouts only prevent hangs. Local synthetic
providers never contact services or use credentials. All inherited tests remain.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import FrozenInstanceError, replace
import fcntl
import json
import multiprocessing
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import test_model_validation as fixture
from queuetie import operations as ops
from queuetie.errors import TaskError
from queuetie.model_validation import ModelAuthoringValidation
from queuetie.provider_artifacts import capture_artifact, ArtifactError
from queuetie.provider_configuration import ProviderConfiguration
from queuetie.provider_invocation import ProviderInvocation
from queuetie.provider_publication import ProviderPublicationReceipt, assert_publication_current
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import AuthorizedArtifact, UserTrustStore, ProviderTrustError
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker

PAIR = {'provider': 'example', 'spec': 'reviewed'}


def author_at_barrier(root, connection, *, operation='edit', policy='required', environment=None):
    if environment:
        os.environ.update(environment)
    try:
        validator = ModelAuthoringValidation(policy)
        def hook(proposal):
            receipt = validator(proposal)
            connection.send(('validated', validator.report))
            if not connection.poll(30):
                raise RuntimeError('publication barrier was not released')
            if connection.recv() != 'release':
                raise RuntimeError('invalid publication barrier response')
            return receipt
        if operation == 'edit':
            ops.edit_task(root, 'first', changes={'model_override': PAIR}, _model_validator=hook)
        else:
            ops.add_task(root, title='Validated add', model_override=PAIR, _model_validator=hook)
        connection.send(('success', None))
    except BaseException as error:
        connection.send(('error', getattr(error, 'code', None), getattr(error, 'details', {})))
    finally:
        connection.close()


class ModelStalePublicationTests(unittest.TestCase):
    # Reuse only fixture helpers, not inherited test cases or their assertions.
    setUp = fixture.ModelValidationTests.setUp
    configure = fixture.ModelValidationTests.configure
    user_config = fixture.ModelValidationTests.user_config
    approve = fixture.ModelValidationTests.approve
    files = fixture.ModelValidationTests.files
    cli = fixture.ModelValidationTests.cli
    author = fixture.ModelValidationTests.author
    outcome = fixture.ModelValidationTests.outcome

    def managed(self):
        cfg = Tracker(self.project).config
        return {str(p.relative_to(self.project)): (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns)
                for p in cfg.managed_paths() if p.exists()}

    def hook(self, action=lambda: None, policy='required'):
        validator = ModelAuthoringValidation(policy)
        def invoke(proposal):
            receipt = validator(proposal)
            action()
            return receipt
        return invoke

    def edit(self, action=lambda: None, *, policy='required', **kw):
        return ops.edit_task(self.project, 'first', changes={'model_override': PAIR},
                             _model_validator=self.hook(action, policy), **kw)

    def stale(self, action, *, policy='required', operation='edit', **kw):
        snapshots = []
        def after_validation():
            action()
            snapshots.append(self.managed())
        with self.assertRaises(TaskError) as failure:
            if operation == 'edit':
                self.edit(after_validation, policy=policy, **kw)
            else:
                ops.add_task(self.project, title='No reservation', model_override=PAIR,
                             _model_validator=self.hook(after_validation, policy), **kw)
        error = failure.exception
        self.assertEqual(error.code, 'conflict', error.details)
        self.assertEqual(error.details['reason'], 'model_validation_stale')
        self.assertEqual(error.details['publication'], 'not-started')
        self.assertTrue(error.details['model_validation']['accepted'])
        self.assertEqual(len(snapshots), 1, 'test did not reach the post-validation gap')
        self.assertEqual(self.managed(), snapshots[0])
        return error

    def test_code_replacement_after_valid_worker_rejects_auto_and_required(self):
        for policy in ('auto', 'required'):
            with self.subTest(policy=policy):
                self.plugin.write_text(fixture.PLUGIN); self.approve()
                self.stale(lambda: self.plugin.write_text(fixture.PLUGIN + '\n# replaced\n'), policy=policy)

    def test_declared_helper_change_invalidates_reviewed_closure(self):
        helper = self.plugins/'helper.py'; helper.write_text('VALUE = "reviewed"\n')
        (self.plugins/'example.provider.json').write_text(json.dumps({'schema_version': 1, 'files': ['helper.py']}))
        self.approve()
        self.stale(lambda: helper.write_text('VALUE = "replacement"\n'))

    def test_declared_resource_and_declaration_changes_reject(self):
        resource = self.plugins/'data.json'; resource.write_text('{"value":1}')
        declaration = self.plugins/'example.provider.json'
        declaration.write_text(json.dumps({'schema_version': 1, 'files': ['data.json']}))
        for action in (lambda: resource.write_text('{"value":2}'),
                       lambda: declaration.write_text('{"schema_version":1,"files":[]}')):
            with self.subTest(action=action):
                self.approve(); self.stale(action)

    def test_deleted_artifact_and_symlink_replacement_reject(self):
        for symlink in (False, True):
            with self.subTest(symlink=symlink):
                self.plugin.write_text(fixture.PLUGIN); self.approve()
                target = self.base/'external.py'; target.write_text(fixture.PLUGIN)
                def change():
                    self.plugin.unlink()
                    if symlink: self.plugin.symlink_to(target)
                self.stale(change)
                if self.plugin.is_symlink(): self.plugin.unlink()

    def test_new_approval_of_replacement_does_not_authorize_old_validation(self):
        self.approve()
        def change():
            self.plugin.write_text(fixture.PLUGIN + '\n# newer reviewed version\n'); self.approve()
        self.stale(change)

    def test_revocation_and_same_code_reapproval_change_authority_generation(self):
        candidate = self.approve(); artifact = capture_artifact(candidate, project_root=self.project)
        for reapprove in (False, True):
            with self.subTest(reapprove=reapprove):
                self.store.approve(artifact)
                def change():
                    self.store.revoke(artifact)
                    if reapprove: self.store.approve(artifact)
                self.stale(change)

    def test_deleted_malformed_or_unsafe_trust_fails_closed(self):
        for change in ('delete', 'malformed', 'mode'):
            with self.subTest(change=change):
                state = self.store.directory/'provider-trust.json'
                if state.exists(): state.unlink()
                self.approve()
                def mutate():
                    if change == 'delete': state.unlink()
                    elif change == 'malformed': state.write_text('{"secret":"DO-NOT-ECHO"}')
                    else: state.chmod(0o644)
                failure = self.stale(mutate)
                self.assertNotIn('DO-NOT-ECHO', str(failure))
                self.assertNotIn('DO-NOT-ECHO', json.dumps(failure.details))

    def test_missing_provider_appearing_is_not_a_stale_auto_fallback(self):
        self.plugin.unlink()
        self.stale(lambda: self.plugin.write_text(fixture.PLUGIN), policy='auto')

    def test_untrusted_provider_becoming_approved_requires_new_validation(self):
        self.stale(lambda: self.approve(), policy='auto')

    def test_unvalidated_unchanged_provider_never_runs_or_reads_source(self):
        self.plugin.write_text('raise AssertionError("never load")')
        with (patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('worker')),
             patch('queuetie.provider_resolution.capture_artifact', side_effect=AssertionError('source'))):
            self.edit(policy='auto')
        self.assertEqual(Tracker(self.project).tasks['01.01'].model_override, PAIR)

    def test_user_configuration_change_after_validation_is_conflict(self):
        user = self.user_config('schema=1\n[providers]\nauthoring_policy="auto"\n'); self.approve()
        before = self.managed()
        self.stale(lambda: user.write_text('schema=1\n[providers]\nauthoring_policy="required"\n'))
        self.assertEqual(self.managed(), before)

    def test_equivalent_project_configuration_replacement_is_stale_generation(self):
        self.approve(); path = self.project/'queuetie.toml'
        self.stale(lambda: atomic_write(path, path.read_text()))

    def test_project_config_rebinding_is_caught_by_original_revision(self):
        candidate = self.approve()
        def change():
            self.configure(extra='[providers.bindings]\nexample = "' + candidate.candidate_id + '"\n')
        with self.assertRaises(TaskError) as failure: self.edit(change)
        self.assertEqual(failure.exception.code, 'conflict')
        self.assertIsNone(Tracker(self.project).tasks['01.01'].model_override)

    def test_user_default_skip_rechecks_configuration_but_never_trust(self):
        user = self.user_config('schema=1\n[providers]\nauthoring_policy="skip"\n')
        with (patch.object(UserTrustStore, 'snapshot', side_effect=AssertionError('trust')),
             patch.object(ProviderConfiguration, 'discover', side_effect=AssertionError('discovery'))):
            self.edit(policy=None)
            self.stale(lambda: user.write_text('schema=1\n[providers]\nauthoring_policy="required"\n'), policy=None)

    def test_explicit_and_project_skip_retain_provider_free_paths(self):
        for project_policy, explicit in ((None, 'skip'), ('skip', None)):
            self.configure(project_policy)
            with (patch('queuetie.provider_configuration.capture_provider_configuration', side_effect=AssertionError('capture')),
                 patch('queuetie.provider_publication.assert_publication_current', side_effect=AssertionError('receipt'))):
                self.edit(lambda: self.plugin.write_text('broken code'), policy=explicit)

    def test_same_request_noop_requires_fresh_authority_and_preserves_files(self):
        candidate = self.approve(); self.edit()
        self.stale(lambda: self.store.revoke(capture_artifact(candidate, project_root=self.project)))

    def test_auto_add_conflict_does_not_reserve_id_or_claim_publication(self):
        self.approve()
        error = self.stale(lambda: self.plugin.write_text(fixture.PLUGIN+'\n# new\n'), operation='add')
        self.assertEqual(error.details['candidate_id'], '01.03')
        self.assertNotIn('01.03', Tracker(self.project).tasks)
        self.assertEqual(ops.add_task(self.project, title='Next').added_task, '01.03')

    def test_batch_conflict_publishes_no_targets_or_other_requested_fields(self):
        self.approve(); before = self.managed()
        with self.assertRaises(TaskError) as failure:
            ops.edit_task(self.project, 'first', also=('second',), changes={'model_override': PAIR, 'priority': 9},
                _model_validator=self.hook(lambda: self.plugin.write_text(fixture.PLUGIN+'\n# new\n')))
        self.assertEqual(failure.exception.code, 'conflict'); self.assertEqual(before, self.managed())
        self.assertEqual(failure.exception.details['model_validation']['results'][0]['tasks'], ['01.01','01.02'])

    def test_preview_rechecks_without_creating_lock_and_is_not_an_authorization(self):
        self.approve(); (self.project/'.task-state.lock').unlink()
        self.edit(dry_run=True)
        self.assertFalse((self.project/'.task-state.lock').exists())
        self.stale(lambda: self.plugin.write_text(fixture.PLUGIN+'\n# new\n'), dry_run=True)
        self.assertFalse((self.project/'.task-state.lock').exists())

    def test_final_check_is_after_generation_rendering_not_just_after_hook(self):
        from queuetie import views
        self.approve(); original = views.publication_outputs; before = self.managed()
        def render(*args, **kwargs):
            outputs = original(*args, **kwargs)
            self.plugin.write_text(fixture.PLUGIN+'\n# changed during rendering\n')
            return outputs
        with patch.object(views, 'publication_outputs', render):
            with self.assertRaises(TaskError) as failure: self.edit()
        self.assertEqual(failure.exception.details['publication'], 'not-started')
        self.assertEqual(before, self.managed())

    def test_final_guard_performs_no_resolution_or_workers_while_locked(self):
        self.approve(); calls = []; original = AuthorizedArtifact.execute
        def execute(handle, **kwargs):
            fd = os.open(self.project/'.task-state.lock', os.O_RDWR)
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally: os.close(fd)
            calls.append('worker'); return original(handle, **kwargs)
        original_check = assert_publication_current
        def checked(receipt):
            fd = os.open(self.project/'.task-state.lock', os.O_RDWR)
            try:
                with self.assertRaises(BlockingIOError): fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally: os.close(fd)
            with (patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('locked worker')),
                 patch.object(ProviderResolver, '_resolve', side_effect=AssertionError('locked resolution')),
                 patch.object(UserTrustStore, 'approve', side_effect=AssertionError('approval'))):
                original_check(receipt)
            calls.append('check')
        with patch.object(AuthorizedArtifact, 'execute', execute), patch('queuetie.provider_publication.assert_publication_current', checked):
            self.edit()
        self.assertEqual(calls, ['worker', 'check'])

    def test_handoff_receipt_is_immutable_and_has_no_worker_or_callback(self):
        self.approve(); receipts = []
        def inspect(proposal):
            receipt = ModelAuthoringValidation('required')(proposal); receipts.append(receipt)
            self.assertIs(type(receipt), ProviderPublicationReceipt)
            with self.assertRaises(FrozenInstanceError): receipt.proposal = None
            self.assertIs(type(receipt._report), bytes)
            self.assertFalse(hasattr(receipt, 'execute'))
            return receipt
        ops.edit_task(self.project, 'first', changes={'model_override':PAIR}, _model_validator=inspect)
        with self.assertRaises(TaskError):
            ops.edit_task(self.project, 'second', changes={'model_override':PAIR}, _model_validator=lambda _: receipts[0])

    def test_cancellation_at_final_check_keeps_json_exit_130_and_no_writes(self):
        self.approve(); before = self.managed()
        with patch('queuetie.provider_publication.assert_publication_current', side_effect=KeyboardInterrupt):
            error = self.author(policy='required', expected=130)
        self.assertEqual(error['code'], 'interrupted'); self.assertEqual(before, self.managed())

    def test_io_failure_in_final_check_is_safe_conflict_not_exception_text(self):
        self.approve()
        def change():
            self.addCleanup(patcher.stop); patcher.start()
        patcher = patch.object(ProviderConfiguration, 'discover', side_effect=OSError('CREDENTIAL-SENTINEL'))
        error = self.stale(change)
        self.assertNotIn('CREDENTIAL-SENTINEL', str(error)); self.assertNotIn('CREDENTIAL-SENTINEL', json.dumps(error.details))

    def test_configuration_change_during_final_artifact_check_is_detected(self):
        self.approve(); user = self.user_config('schema=1\n[providers]\nauthoring_policy="auto"\n')
        original = ProviderResolver._assess
        def assess(*args, **kwargs):
            value = original(*args, **kwargs)
            user.write_text('schema=1\n[providers]\nauthoring_policy="required"\n')
            return value
        patcher = patch.object(ProviderResolver, '_assess', assess)
        def after(): patcher.start(); self.addCleanup(patcher.stop)
        self.stale(after)

    def test_authority_change_during_final_artifact_check_is_detected(self):
        candidate = self.approve(); artifact = capture_artifact(candidate, project_root=self.project)
        original = ProviderResolver._assess
        def assess(*args, **kwargs):
            value = original(*args, **kwargs); self.store.revoke(artifact); return value
        patcher = patch.object(ProviderResolver, '_assess', assess)
        def after(): patcher.start(); self.addCleanup(patcher.stop)
        self.stale(after)

    def test_independent_fields_are_rebased_after_validation(self):
        self.approve()
        self.edit(lambda: ops.edit_task(self.project, 'first', changes={'title':'Retained', 'priority':4, 'labels':['keep']}))
        task = Tracker(self.project).tasks['01.01']
        self.assertEqual((task.title,task.metadata['priority'],task.labels), ('Retained',4,['keep']))
        self.assertEqual(task.model_override, PAIR)

    def test_reference_retargeting_is_not_hidden_by_fresh_provider_receipt(self):
        self.approve()
        def change():
            ops.edit_task(self.project, '01.01', changes={'aliases':[]})
            ops.edit_task(self.project, '01.02', changes={'aliases':['first']})
        with self.assertRaises(TaskError) as failure: self.edit(change)
        self.assertEqual(failure.exception.code,'conflict')
        for task in Tracker(self.project).tasks.values(): self.assertIsNone(task.model_override)

    @contextmanager
    def barrier(self, *, operation='edit'):
        context = multiprocessing.get_context('spawn'); parent, child = context.Pipe()
        process = context.Process(target=author_at_barrier, args=(self.project, child),
                                  kwargs={'operation':operation,'environment':self.environment})
        process.start(); child.close()
        try:
            self.assertTrue(parent.poll(30), 'worker never reached validated handoff')
            ready = parent.recv(); self.assertEqual(ready[0], 'validated', ready)
            self.assertTrue(ready[1]['accepted'])
            yield parent
        finally:
            parent.close(); process.join(10)
            if process.is_alive(): process.terminate(); process.join(5)
            self.assertEqual(process.exitcode, 0)

    def release(self, connection):
        connection.send('release'); self.assertTrue(connection.poll(30), 'publisher did not finish')
        return connection.recv()

    def test_barrier_other_writer_completes_and_independent_fields_survive(self):
        self.approve()
        with self.barrier() as connection:
            ops.edit_task(self.project, 'first', changes={'title':'Concurrent writer'})
            self.assertEqual(self.release(connection)[0], 'success')
        task = Tracker(self.project).tasks['01.01']
        self.assertEqual(task.title,'Concurrent writer'); self.assertEqual(task.model_override,PAIR)

    def test_barrier_revocation_before_locked_publication_rejects(self):
        candidate = self.approve(); artifact = capture_artifact(candidate, project_root=self.project)
        before = self.managed()
        with self.barrier() as connection:
            self.store.revoke(artifact)
            result = self.release(connection)
            self.assertEqual(result[:2], ('error','conflict'), result)
            self.assertEqual(result[2]['publication'], 'not-started')
        self.assertEqual(before,self.managed())

    def test_barrier_auto_candidate_is_not_silently_renumbered(self):
        self.approve()
        with self.barrier(operation='add') as connection:
            taken = ops.add_task(self.project,title='Independent addition').added_task
            result = self.release(connection)
            self.assertEqual(result[:2], ('error','conflict'), result)
            self.assertEqual(result[2]['candidate_id'], taken)
        self.assertNotIn('01.04',Tracker(self.project).tasks)
        self.assertIsNone(Tracker(self.project).tasks[taken].model_override)

    def test_injected_publication_failures_keep_existing_recovery(self):
        self.approve()
        for output in ('TASKS.md','TODO.md'):
            for after in (False,True):
                with self.subTest(output=output,after=after):
                    ops.edit_task(self.project,'first',changes={'model_override':None})
                    def write(path,text):
                        if path.name == output and not after: raise OSError('injected before replace')
                        atomic_write(path,text)
                        if path.name == output and after: raise OSError('injected after replace')
                    with patch.object(ops,'atomic_write',write):
                        with self.assertRaises(OSError) as failure: self.edit()
                    self.assertEqual(failure.exception.details['publication'],'may-have-started')
                    published = output == 'TODO.md' or after
                    self.assertEqual(Tracker(self.project).tasks['01.01'].model_override,PAIR if published else None)
                    ops.change_state(self.project,'sync')
                    # A new attempt validates afresh and converges, not rollback.
                    self.edit()
                    self.assertEqual(Tracker(self.project).tasks['01.01'].model_override,PAIR)

    def test_directory_policy_does_not_authorize_stale_interpretation(self):
        external = self.home/'providers'; external.mkdir(mode=0o700)
        plugin = external/'example.py'; plugin.write_text(fixture.PLUGIN); plugin.chmod(0o600)
        self.plugin.unlink()
        self.user_config('schema=1\n[providers.discovery]\ndirectories=['+json.dumps(str(external))+']\n')
        self.store.trust_directory(external)
        error = self.stale(lambda: plugin.write_text(fixture.PLUGIN+'\n# new under directory grant\n'))
        self.assertEqual(error.details['input'], 'artifact')

    def test_discovery_ancestor_alias_retarget_cannot_rebind_publication(self):
        import shutil
        old = self.project/'old'; old.mkdir()
        new = self.project/'new'; new.mkdir()
        self.plugins.rename(old/'providers')
        shutil.copytree(old/'providers',new/'providers')
        alias = self.project/'alias'; alias.symlink_to(old, target_is_directory=True)
        config = self.project/'queuetie.toml'
        config.write_text(config.read_text().replace('["plugins"]', '["alias/providers"]'))
        ops.change_state(self.project,'sync')
        self.plugin = old/'providers/example.py'
        self.approve()
        def retarget():
            alias.unlink(); alias.symlink_to(new, target_is_directory=True)
        self.stale(retarget)

    def test_stale_approval_never_approves_unreviewed_replacement(self):
        candidate = self.approve(); reviewed = capture_artifact(candidate,project_root=self.project)
        self.plugin.write_text(fixture.PLUGIN+'\n# replacement\n')
        with self.assertRaises(ArtifactError): self.store.approve(reviewed)
        replacement = capture_artifact(candidate,project_root=self.project)
        self.assertFalse(self.store.inspect(replacement).trusted)
        with self.assertRaises(ProviderTrustError): self.store.authorize(replacement)


if __name__ == '__main__': unittest.main()
