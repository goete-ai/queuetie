"""15.04: order-independent registration selection, never trust grants/loading."""
from dataclasses import FrozenInstanceError, replace
import hashlib
import importlib
import importlib.metadata
import importlib.util
import itertools
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie import provider_discovery as discovery, provider_entry_points as ep
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_registry import (CandidateTrust, ProviderBinding,
    ProviderSelectionError, RegistryInputError, build_provider_registry)
from queuetie.provider_worker import execute_provider
from test_provider_worker import source


class ProviderRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='queuetie registry Ω ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.package = self.base/'running'/ 'queuetie'
        self.bundled = self.package/'provider_plugins'; self.bundled.mkdir(parents=True)
        self.user = self.base/'user'; self.project = self.base/'project'; self.site = self.base/'site'
        for p in (self.user, self.project, self.site): p.mkdir()
        anchor = patch.object(discovery, '_PACKAGE_DIRECTORY', self.package)
        anchor.start(); self.addCleanup(anchor.stop)

    def file(self, root=None, provider='example', code='raise RuntimeError("do not load")\n'):
        path = (root or self.bundled)/(provider + '.py')
        path.write_text(code, encoding='utf-8'); return path

    def distribution(self, token='demo', provider='example', target='unloaded:plugin'):
        path = self.site/(token + '-1.dist-info'); path.mkdir()
        (path/'METADATA').write_text(f'Metadata-Version: 2.3\nName: {token}\nVersion: 1\n')
        (path/'entry_points.txt').write_text(f'[queuetie.providers]\n{provider} = {target}\n')
        return path

    def capture(self, *, disabled=(), extras=()):
        with patch.object(sys, 'path', [str(self.site)]): installed = ep.capture_entry_points()
        return discovery.discover_providers(entry_points=installed,
            additional_roots=[self.user, self.project, *extras], disabled_providers=disabled)

    def trust(self, candidate, scope=None):
        return CandidateTrust(candidate.provider_id, candidate.candidate_id,
            scope or ('installed_environment' if candidate.source == 'entry_point' else 'pinned_artifact'))

    def failed(self, registry, code, provider='example'):
        with self.assertRaises(ProviderSelectionError) as caught: registry.select(provider)
        self.assertEqual(caught.exception.code, code)
        report = registry.inspect_provider(provider)
        self.assertEqual(report, caught.exception.as_dict())
        self.assertEqual((report['status'], report['reason'], report['selected']), ('error', code, None))
        json.dumps(report, ensure_ascii=False).encode('utf-8')
        return report

    def test_bundled_is_only_eligible_without_external_authorization(self):
        self.file(); self.file(self.user); self.distribution()
        registry = build_provider_registry(self.capture())
        chosen = registry.select('example')
        self.assertEqual(chosen.candidate.source, 'bundled')
        report = chosen.as_dict()
        self.assertEqual(report['reason'], 'only_eligible')
        self.assertEqual(len(report['candidates']), 3)
        self.assertFalse(report['explicit_external_replacement'])
        self.assertEqual(chosen.candidate.trust_scope, 'bundled_installation')

    def test_sole_external_requires_explicit_host_trust_assertion(self):
        self.file(self.user)
        captured = self.capture(); candidate, = captured.candidates
        self.failed(build_provider_registry(captured), 'provider_untrusted')
        selected = build_provider_registry(captured, trust_assertions=[self.trust(candidate)]).select('example')
        self.assertEqual(selected.candidate.candidate_id, candidate.candidate_id)
        self.assertEqual(candidate.trust, 'untrusted')  # discovery itself never changes

    def test_each_source_combination_is_ambiguous_when_multiple_are_trusted(self):
        self.file(); self.file(self.user); self.distribution()
        captured = self.capture()
        for size in (2, 3):
            for subset in itertools.combinations(captured.candidates, size):
                with self.subTest(sources=[c.source for c in subset]):
                    snapshot = replace(captured, candidates=subset)
                    trust = [self.trust(c) for c in subset if c.source != 'bundled']
                    self.failed(build_provider_registry(snapshot, trust_assertions=trust), 'provider_ambiguous')

    def test_two_file_locations_have_no_user_or_project_precedence(self):
        self.file(self.user); self.file(self.project)
        captured = self.capture(); trust = [self.trust(c) for c in captured.candidates]
        registry = build_provider_registry(captured, trust_assertions=trust)
        self.failed(registry, 'provider_ambiguous')
        self.assertEqual({c.source for c in registry.candidates}, {'file'})

    def test_duplicate_installed_distributions_remain_competitors(self):
        self.distribution('one'); self.distribution('two')
        captured = self.capture()
        self.failed(build_provider_registry(captured, trust_assertions=map(self.trust, captured.candidates)),
                    'provider_ambiguous')

    def test_explicit_external_replacement_keeps_bundled_identity(self):
        self.file(); self.file(self.project)
        captured = self.capture(); external = next(c for c in captured.candidates if c.source == 'file')
        registry = build_provider_registry(captured, trust_assertions=[self.trust(external)],
            bindings=[ProviderBinding('example', external.candidate_id, 'invocation')])
        report = registry.select('example').as_dict()
        self.assertTrue(report['explicit_external_replacement'])
        self.assertEqual(report['selected']['candidate']['source'], 'file')
        self.assertEqual(report['binding']['source'], 'invocation')
        self.assertEqual(report['replaces_bundled'], [c.candidate_id for c in captured.candidates if c.source == 'bundled'])
        self.assertEqual(len(report['candidates']), 2)

    def test_explicit_packaged_replacement_does_not_become_bundled(self):
        self.file(); self.distribution()
        captured = self.capture(); external = next(c for c in captured.candidates if c.source == 'entry_point')
        selection = build_provider_registry(captured, trust_assertions=[self.trust(external)],
            bindings=[ProviderBinding('example', external.candidate_id)]).select('example')
        self.assertEqual(selection.candidate.source, 'entry_point')
        self.assertEqual(selection.candidate.trust_scope, 'installed_environment')
        self.assertTrue(selection.as_dict()['explicit_external_replacement'])

    def test_binding_to_bundle_resolves_trusted_external_competition(self):
        self.file(); self.file(self.user)
        captured = self.capture(); bundled, external = captured.candidates
        selection = build_provider_registry(captured, trust_assertions=[self.trust(external)],
            bindings=[ProviderBinding('example', bundled.candidate_id)]).select('example')
        self.assertEqual(selection.candidate.source, 'bundled')
        self.assertEqual(selection.as_dict()['replaces_bundled'], [])

    def test_binding_never_grants_trust_even_when_project_requested(self):
        self.file(); self.file(self.project)
        captured = self.capture(); external = captured.candidates[1]
        for binding_source in ('project', 'user', 'invocation'):
            with self.subTest(binding_source=binding_source):
                self.failed(build_provider_registry(captured, bindings=[ProviderBinding('example', external.candidate_id, binding_source)]),
                            'binding_untrusted')

    def test_missing_binding_has_no_fallback_to_trusted_bundle(self):
        self.file(); self.file(self.user)
        captured = self.capture(); external = captured.candidates[1]
        Path(external.path).unlink()
        self.failed(build_provider_registry(self.capture(),
            bindings=[ProviderBinding('example', external.candidate_id)]), 'binding_stale')

    def test_binding_to_another_provider_is_rejected(self):
        self.file(); self.file(provider='other')
        captured = self.capture(); other = next(c for c in captured.candidates if c.provider_id == 'other')
        self.failed(build_provider_registry(captured, bindings=[ProviderBinding('example', other.candidate_id)]),
                    'binding_provider_mismatch')

    def test_disabled_bound_candidate_has_no_fallback(self):
        self.file(); captured = self.capture(disabled=['example']); candidate, = captured.candidates
        self.failed(build_provider_registry(captured, bindings=[ProviderBinding('example', candidate.candidate_id)]), 'binding_disabled')

    def test_disabled_bundle_does_not_implicitly_authorize_external_replacement(self):
        self.file(); self.file(self.user)
        captured = self.capture(); bundled, external = captured.candidates
        arguments = dict(disabled_candidates=[bundled.candidate_id], trust_assertions=[self.trust(external)])
        self.failed(build_provider_registry(captured, **arguments), 'external_binding_required')
        chosen = build_provider_registry(captured, **arguments,
            bindings=[ProviderBinding('example', external.candidate_id)]).select('example')
        self.assertTrue(chosen.as_dict()['explicit_external_replacement'])

    def test_disabled_candidates_remain_visible_and_keep_location_identity(self):
        self.file(self.user); self.file(self.project)
        captured = self.capture(); a, b = captured.candidates
        registry = build_provider_registry(captured, trust_assertions=[self.trust(a), self.trust(b)],
                                          disabled_candidates=[a.candidate_id])
        self.assertEqual(registry.select('example').candidate.candidate_id, b.candidate_id)
        self.assertTrue(next(c for c in registry.candidates if c.candidate_id == a.candidate_id).disabled)
        self.assertFalse(a.disabled)

    def test_missing_disabled_and_untrusted_are_distinct(self):
        self.failed(build_provider_registry(self.capture()), 'provider_missing')
        self.file(self.user)
        self.failed(build_provider_registry(self.capture()), 'provider_untrusted')
        self.failed(build_provider_registry(self.capture(disabled=['example'])), 'provider_disabled')

    def test_untrusted_lookalike_does_not_introduce_ambiguity_or_shadow(self):
        self.file(); self.file(self.project, code='class ! invalid code')
        registry = build_provider_registry(self.capture())
        self.assertEqual(registry.select('example').candidate.source, 'bundled')
        self.assertEqual(len(registry.candidates), 2)

    def test_all_candidate_order_permutations_produce_identical_reports(self):
        self.file(); self.file(self.user); self.distribution()
        captured = self.capture(); external = next(c for c in captured.candidates if c.source == 'entry_point')
        trust = [self.trust(c) for c in captured.candidates if c.source != 'bundled']
        expected = None
        for order in itertools.permutations(captured.candidates):
            for assertions in (trust, list(reversed(trust))):
                reg = build_provider_registry(replace(captured, candidates=order), trust_assertions=assertions,
                      bindings=[ProviderBinding('example', external.candidate_id)])
                reports = (reg.as_dict(), reg.inspect_provider('example'))
                if expected is None: expected = reports
                self.assertEqual(reports, expected)

    def test_ambiguity_reports_are_order_independent(self):
        self.file(self.project); self.file(self.user); self.distribution()
        captured = self.capture(); trust = tuple(map(self.trust, captured.candidates)); expected = None
        for order in itertools.permutations(captured.candidates):
            report = self.failed(build_provider_registry(replace(captured, candidates=order), trust_assertions=trust), 'provider_ambiguous')
            if expected is None: expected = report
            self.assertEqual(report, expected)

    def test_identical_candidate_observations_coalesce_not_ambiguous(self):
        self.file(); captured = self.capture(); candidate, = captured.candidates
        reg = build_provider_registry(replace(captured, candidates=(candidate, candidate)))
        self.assertEqual(len(reg.candidates), 1)
        self.assertEqual(reg.select('example').candidate.observations, 2)

    def test_conflicting_duplicate_identity_fails_even_with_binding(self):
        self.file(); captured = self.capture(); candidate, = captured.candidates
        snapshot = replace(captured, candidates=(candidate, replace(candidate, disabled=True)))
        for bindings in ((), (ProviderBinding('example', candidate.candidate_id),)):
            reg = build_provider_registry(snapshot, bindings=bindings)
            self.failed(reg, 'duplicate_candidate_identity')
            self.assertEqual(len(reg.candidates), 2)
            self.assertTrue(all(not c.eligible for c in reg.candidates))

    def test_conflicting_installation_receipts_are_not_last_writer_wins(self):
        self.distribution(); captured = self.capture(); candidate, = captured.candidates
        altered = replace(candidate, distribution=replace(candidate.distribution, version='2'))
        installed = replace(captured.installed, candidates=(candidate, altered))
        snapshot = replace(captured, candidates=(altered, candidate), installed=installed)
        self.failed(build_provider_registry(snapshot, trust_assertions=[self.trust(candidate)]), 'duplicate_candidate_identity')

    def test_duplicate_binding_for_one_provider_rejected_without_precedence(self):
        self.file(); self.file(self.user)
        captured = self.capture(); a, b = captured.candidates
        for bindings in ([ProviderBinding('example', a.candidate_id)]*2,
                         [ProviderBinding('example', a.candidate_id), ProviderBinding('example', b.candidate_id)]):
            with self.assertRaises(RegistryInputError) as caught: build_provider_registry(captured, bindings=bindings)
            self.assertEqual(caught.exception.code, 'duplicate_binding')

    def test_disappeared_trust_assertion_does_not_enable_automatic_fallback(self):
        self.file(); self.file(self.user)
        captured = self.capture(); external = captured.candidates[1]; assertion = self.trust(external)
        Path(external.path).unlink(); now = self.capture()
        self.failed(build_provider_registry(now, trust_assertions=[assertion]), 'trusted_candidate_missing')
        # Deliberately binding the remaining implementation is a distinct choice.
        selected = build_provider_registry(now, trust_assertions=[assertion],
            bindings=[ProviderBinding('example', now.candidates[0].candidate_id)]).select('example')
        self.assertEqual(selected.candidate.source, 'bundled')

    def test_revoking_host_authorization_does_not_revoke_binding_or_fall_back(self):
        self.file(); self.file(self.user)
        captured = self.capture(); external = captured.candidates[1]
        binding = ProviderBinding('example', external.candidate_id)
        self.assertEqual(build_provider_registry(captured, bindings=[binding],
            trust_assertions=[self.trust(external)]).select('example').candidate.source, 'file')
        self.failed(build_provider_registry(captured, bindings=[binding]), 'binding_untrusted')

    def test_same_path_code_change_is_not_itself_a_new_location_identity_or_approval(self):
        path = self.file(self.user); before = self.capture(); old = before.candidates[0]
        path.write_text('different code')
        after = self.capture(); self.assertEqual(old.candidate_id, after.candidates[0].candidate_id)
        # No authorization is inferred from unchanged location identities.
        self.failed(build_provider_registry(after), 'provider_untrusted')
        self.assertFalse(hasattr(build_provider_registry(after), 'approve'))

    def test_metadata_target_change_makes_old_binding_stale(self):
        path = self.distribution(); before = self.capture(); old = before.candidates[0]
        (path/'entry_points.txt').write_text('[queuetie.providers]\nexample = different:plugin\n')
        self.failed(build_provider_registry(self.capture(), bindings=[ProviderBinding('example', old.candidate_id)]), 'binding_stale')

    def test_bad_binding_for_unrelated_provider_does_not_break_selection(self):
        self.file(); registry = build_provider_registry(self.capture(),
            bindings=[ProviderBinding('other', 'file:' + '0'*64)])
        self.assertEqual(registry.select('example').candidate.source, 'bundled')
        self.failed(registry, 'binding_stale', 'other')

    def test_partial_discovery_is_not_automatic_uniqueness_evidence(self):
        self.file(); broken = self.base/'not-directory'; broken.write_text('unsafe root')
        snapshot = self.capture(extras=[broken])
        self.failed(build_provider_registry(snapshot), 'discovery_incomplete')
        binding = ProviderBinding('example', snapshot.candidates[0].candidate_id)
        selected = build_provider_registry(snapshot, bindings=[binding]).select('example').as_dict()
        self.assertFalse(selected['discovery_complete'])
        self.assertFalse(selected['automatic_selection_complete'])
        self.assertEqual(selected['reason'], 'explicit_binding')

    def test_absent_optional_user_root_is_not_an_unknown_partial_scan(self):
        self.file(); snapshot = self.capture(extras=[self.base/'missing optional'])
        report = build_provider_registry(snapshot).select('example').as_dict()
        self.assertFalse(report['discovery_complete'])
        self.assertTrue(report['automatic_selection_complete'])
        self.assertEqual(report['reason'], 'only_eligible')

    def test_known_unrelated_bad_registration_does_not_block_automatic_choice(self):
        self.file(); self.distribution(provider='other', target='invalid()')
        registry = build_provider_registry(self.capture()); report = registry.select('example').as_dict()
        self.assertFalse(report['discovery_complete'])
        self.assertTrue(report['automatic_selection_complete'])
        self.failed(registry, 'discovery_incomplete', 'other')

    def test_missing_bundled_directory_is_not_silently_replaced(self):
        self.bundled.rmdir(); self.file(self.user)
        snapshot = self.capture(); candidate, = snapshot.candidates
        self.failed(build_provider_registry(snapshot, trust_assertions=[self.trust(candidate)]), 'discovery_incomplete')
        report = build_provider_registry(snapshot, trust_assertions=[self.trust(candidate)],
            bindings=[ProviderBinding('example', candidate.candidate_id)]).select('example').as_dict()
        self.assertFalse(report['discovery_complete'])

    def test_project_lookalike_cannot_forge_bundled_origin_or_root(self):
        self.file(self.project); snapshot = self.capture(); candidate, = snapshot.candidates
        fake = replace(candidate, source='bundled', trust='bundled')
        with self.assertRaises(RegistryInputError): build_provider_registry(replace(snapshot, candidates=(fake,)))
        with self.assertRaises(RegistryInputError): build_provider_registry(replace(snapshot, package_directory=str(self.project)))
        with self.assertRaises(RegistryInputError): build_provider_registry(replace(snapshot, roots=snapshot.roots[1:]))

    def test_candidate_identity_and_registration_are_verified(self):
        self.file(); snapshot = self.capture(); candidate, = snapshot.candidates
        for altered in (replace(candidate, candidate_id='bundled:'+'0'*64),
                        replace(candidate, provider_id='other'), replace(candidate, disabled=1)):
            with self.subTest(altered=altered), self.assertRaises(RegistryInputError):
                build_provider_registry(replace(snapshot, candidates=(altered,)))
        self.distribution(); snapshot = self.capture()
        entry = next(c for c in snapshot.candidates if c.source=='entry_point')
        altered = replace(entry, registration=replace(entry.registration, name='other'))
        with self.assertRaises(RegistryInputError): build_provider_registry(replace(snapshot, candidates=(altered,)))

    def test_typed_inputs_reject_provider_name_trust_and_implicit_coercions(self):
        for args in [('Upper', 'file:'+'0'*64), ('example', 'example'), ('example', '../evil.py')]:
            with self.subTest(args=args), self.assertRaises(RegistryInputError): ProviderBinding(*args)
        with self.assertRaises(RegistryInputError): CandidateTrust('example','bundled:'+'0'*64,'pinned_artifact')
        with self.assertRaises(RegistryInputError): CandidateTrust('example','file:'+'0'*64,'project')
        captured = self.capture()
        for args in [dict(bindings={'example':'x'}), dict(trust_assertions=['example']),
                     dict(disabled_candidates='example'), dict(disabled_candidates=[None])]:
            with self.subTest(args=args), self.assertRaises(RegistryInputError): build_provider_registry(captured, **args)
        for value in ('Upper', None, True, '../x'):
            with self.assertRaises(RegistryInputError): build_provider_registry(captured).select(value)

    def test_trust_assertion_provider_mismatch_and_conflicting_scopes_fail(self):
        self.file(self.user); snapshot = self.capture(); candidate, = snapshot.candidates
        with self.assertRaises(RegistryInputError): build_provider_registry(snapshot,
            trust_assertions=[CandidateTrust('other',candidate.candidate_id,'pinned_artifact')])
        with self.assertRaises(RegistryInputError): build_provider_registry(snapshot,
            trust_assertions=[self.trust(candidate), self.trust(candidate,'user_directory')])
        self.assertEqual(len(build_provider_registry(snapshot,
            trust_assertions=[self.trust(candidate)]*2).trust_assertions),1)

    def test_reports_are_detached_and_registry_records_immutable(self):
        self.file(); self.distribution(); snapshot = self.capture(); registry = build_provider_registry(snapshot)
        before = registry.as_dict(); data = registry.as_dict()
        data['candidates'][0]['candidate']['path']='changed'
        data['discovery']['roots'].clear(); data['bindings'].append({'fake':True})
        self.assertEqual(registry.as_dict(), before)
        selected = registry.select('example'); view = selected.as_dict()
        view['selected']['candidate']['provider_id']='changed'
        self.assertEqual(selected.as_dict()['selected']['candidate']['provider_id'],'example')
        with self.assertRaises(FrozenInstanceError): registry.candidates=()
        with self.assertRaises(FrozenInstanceError): selected.candidate.disabled=True

    def test_capture_does_not_follow_later_environment_or_filesystem_changes(self):
        path = self.file(); registry = build_provider_registry(self.capture()); old = registry.select('example').as_dict()
        path.unlink()
        with patch.dict(os.environ,{'HOME':'/nope','QUEUETIE_PROVIDER_DIR':'/nope'}):
            self.assertEqual(registry.select('example').as_dict(),old)
        self.failed(build_provider_registry(self.capture()),'provider_missing')

    def test_selection_performs_no_scan_source_read_import_network_or_worker_call(self):
        self.file(); self.file(self.project); self.distribution(); snapshot = self.capture()
        before = set(sys.modules)
        with patch('builtins.open',side_effect=AssertionError('open')), \
             patch.object(Path,'read_bytes',side_effect=AssertionError('read')), \
             patch.object(os,'scandir',side_effect=AssertionError('scan')), \
             patch.object(importlib,'import_module',side_effect=AssertionError('import')), \
             patch.object(importlib.util,'find_spec',side_effect=AssertionError('find')), \
             patch.object(importlib.metadata.EntryPoint,'load',side_effect=AssertionError('load')), \
             patch.object(socket,'socket',side_effect=AssertionError('network')), \
             patch.object(subprocess,'Popen',side_effect=AssertionError('worker')):
            reg = build_provider_registry(snapshot)
            self.assertEqual(reg.select('example').candidate.source,'bundled')
            self.failed(reg,'provider_missing','missing')
            reg.as_dict()
        self.assertEqual(set(sys.modules),before)

    def test_worker_locator_binds_file_and_entry_point_without_approval(self):
        path = self.file(); snapshot = self.capture(); selected=build_provider_registry(snapshot).select('example')
        with self.assertRaises(ValueError): selected.worker_target()
        target=selected.worker_target(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual((target.provider_id,target.kind,target.target),('example','file',str(path)))
        with patch.object(subprocess,'Popen',side_effect=AssertionError('unapproved worker')):
            result=execute_provider(target,model_override={'provider':'example','spec':'x'},config={},approved=False)
        self.assertEqual(result.resolution.reason,'provider_untrusted')
        self.distribution(); snapshot=self.capture(); entry=next(c for c in snapshot.candidates if c.source=='entry_point')
        selected=build_provider_registry(snapshot,bindings=[ProviderBinding('example',entry.candidate_id)],
            trust_assertions=[self.trust(entry)]).select('example')
        target=selected.worker_target()
        self.assertEqual((target.provider_id,target.kind,target.target,target.import_root),
                         ('example','entry_point','unloaded:plugin',str(self.site)))
        with self.assertRaises(RegistryInputError): selected.worker_target(source_sha256='0'*64)

    def test_host_loaded_identity_check_rejects_wrong_provider_without_fallback(self):
        self.file(); selected=build_provider_registry(self.capture()).select('example')
        identity=PluginIdentity(1,'example','1','example.v1')
        self.assertEqual(selected.check_loaded_identity(identity),identity)
        for altered in (replace(identity,provider_id='other'),replace(identity,api_version=True),
                        replace(identity,api_version=2),replace(identity,plugin_version='bad\n'),object()):
            with self.assertRaises(ProviderSelectionError) as caught: selected.check_loaded_identity(altered)
            self.assertEqual(caught.exception.code,'provider_identity_mismatch')
        self.assertEqual(selected.as_dict()['status'],'selected')

    def test_real_file_worker_checks_registered_identity_before_parser(self):
        sentinel=self.base/'parsed'
        path=self.file(code=source(provider='other',body=f'open({str(sentinel)!r},"w").write("bad")\nreturn ModelSpecResult({{}})'))
        selection=build_provider_registry(self.capture()).select('example')
        result=execute_provider(selection.worker_target(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest()),
            model_override={'provider':'example','spec':'raw'},config={},approved=True)
        self.assertEqual(result.resolution.reason,'provider_identity_mismatch')
        self.assertFalse(sentinel.exists())

    def test_real_packaged_worker_checks_registration_identity_before_parser(self):
        self.distribution(target='qregistry_bad:plugin')
        sentinel=self.base/'entry-parsed'
        (self.site/'qregistry_bad.py').write_text(source(provider='other',body=f'open({str(sentinel)!r},"w").write("bad")\nreturn ModelSpecResult({{}})'))
        snapshot=self.capture(); entry,=snapshot.candidates
        selected=build_provider_registry(snapshot,trust_assertions=[self.trust(entry)]).select('example')
        result=execute_provider(selected.worker_target(),model_override={'provider':'example','spec':'raw'},config={},approved=True)
        self.assertEqual(result.resolution.reason,'provider_identity_mismatch')
        self.assertFalse(sentinel.exists())
