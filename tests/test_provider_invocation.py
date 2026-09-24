"""14.06: deterministic reuse never substitutes for freshness or authorization."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from queuetie.config import Config
from queuetie.tracker import Tracker
from queuetie.configuration_schema import ProviderConfigurationError
from queuetie.provider_api import Diagnostic
from queuetie.provider_artifacts import capture_artifact, CapturedArtifact
from queuetie.provider_configuration import capture_provider_configuration, resolve_provider_configuration
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_discovery import ProviderDiscovery
from queuetie.provider_invocation import ProviderInvocation, InvocationLimits
from queuetie.provider_limits import CancellationToken
from queuetie.provider_resolution import ProviderResolver, ProviderResolution
from queuetie.provider_results import ModelResolution
from queuetie.provider_trust import AuthorizedArtifact, UserTrustStore, ProviderTrustError
from queuetie.provider_worker import WorkerExecution
from queuetie import provider_resolution as resolution_module

SOURCE = '''from queuetie.provider_api import ModelSpecResult, InvalidModelSpecError
class Plugin:
 api_version=1
 provider_id="example"
 plugin_version="1.0"
 description_schema="example.invocation.v1"
 def parse_model_spec(self, raw_spec, *, config):
  if raw_spec == "bad": raise InvalidModelSpecError("bad specification")
  return ModelSpecResult({"raw":raw_spec, "settings":dict(config), "items":[1,2]})
plugin=Plugin()
'''
PAIR = {'provider': 'example', 'spec': '\ufeff  Ω\r\n${UNCHANGED}\t'}


class ProviderInvocationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='qt invocation Ω ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.project = self.root/'project'; self.project.mkdir(mode=0o700)
        self.plugins = self.project/'plugins'; self.plugins.mkdir(mode=0o700)
        self.user = self.root/'user'; self.user.mkdir(mode=0o700)
        self.store = UserTrustStore(self.user/'state', self.project)
        self.provider = self.write(self.plugins/'example.py', SOURCE)
        self.env = {'HOME':str(self.user), 'XDG_CONFIG_HOME':str(self.user/'config')}
        self.cfg = self.config()
        self.artifact = self.approve()
        self.calls = []
        original = AuthorizedArtifact.execute
        def execute(handle, **kw):
            self.calls.append((handle.artifact.fingerprint, kw['model_override'].copy()))
            return original(handle, **kw)
        self.execution = patch.object(AuthorizedArtifact, 'execute', execute)
        self.execution.start(); self.addCleanup(self.execution.stop)

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_bytes(value if type(value) is bytes else value.encode('utf-8'))
        path.chmod(0o600)
        return path

    def config(self, *, invocation=None):
        return resolve_provider_configuration(project_root=self.project, environment=self.env,
            project={'discovery':{'include_user':False, 'include_entry_points':False,
                                  'directories':['plugins']}}, invocation=invocation)

    def approve(self, provider='example', cfg=None):
        cfg = self.cfg if cfg is None else cfg
        candidate = next(c for c in cfg.registry(cfg.discover()).candidates if c.provider_id==provider)
        artifact = capture_artifact(candidate, project_root=self.project)
        self.store.approve(artifact)
        return artifact

    def invocation(self, **limits):
        scope = ProviderResolver(self.cfg,self.store).invocation(limits=InvocationLimits(**limits))
        self.addCleanup(scope.close)
        return scope

    def valid(self, report):
        self.assertEqual(report.resolution.status, 'valid', report.to_dict())
        return report

    def test_repeated_pair_runs_one_worker_and_preserves_original_observations(self):
        inv = self.invocation()
        first = self.valid(inv.resolve(PAIR)); second = self.valid(inv.resolve(PAIR))
        self.assertEqual(len(self.calls),1)
        self.assertEqual(first.resolution.to_dict(),second.resolution.to_dict())
        self.assertFalse(first.provenance['invocation']['cache_hit'])
        self.assertTrue(second.provenance['invocation']['cache_hit'])
        self.assertEqual(first.provenance['worker'],second.provenance['worker'])
        self.assertTrue(first.provenance['execution_requested'])
        self.assertFalse(second.provenance['execution_requested'])
        self.assertEqual(second.provenance['invocation']['worker_observation'],'original_execution')
        self.assertEqual(first.provenance['invocation']['cache_key'],second.provenance['invocation']['cache_key'])
        self.assertEqual(inv.cache_info()['hits'],1)

    def test_direct_resolver_remains_uncached_and_two_scopes_are_independent(self):
        resolver = ProviderResolver(self.cfg,self.store)
        for _ in range(2): self.valid(resolver.resolve(PAIR))
        for _ in range(2):
            with resolver.invocation() as inv:
                self.valid(inv.resolve(PAIR));self.valid(inv.resolve(PAIR))
        self.assertEqual(len(self.calls),4)

    def test_significant_raw_unicode_whitespace_and_line_endings_are_distinct(self):
        inv=self.invocation()
        specs=['é','e\u0301',' raw','raw','raw\n','raw\r\n','${RAW}','\ufeffraw']
        for _ in range(2):
            for spec in specs:
                r=self.valid(inv.resolve({'provider':'example','spec':spec}))
                self.assertEqual(r.resolution.description['raw'],spec)
        self.assertEqual(len(self.calls),len(specs))

    def test_request_object_and_nested_result_mutations_do_not_poison_cache(self):
        inv=self.invocation();pair=PAIR.copy();first=self.valid(inv.resolve(pair));pair['spec']='changed caller'
        data=first.to_dict();data['model_override']['spec']='tampered'
        data['model_resolution']['description']['items'].append(99)
        data['model_resolution']['provenance']['artifact']['files'].clear()
        first.resolution.description['settings']['bad']=True
        first.provenance['selection']['selected'].clear()
        second=self.valid(inv.resolve(PAIR))
        self.assertEqual(second.resolution.description['items'],[1,2])
        self.assertEqual(second.resolution.model_override,PAIR)
        self.assertTrue(second.provenance['artifact']['files'])
        self.assertIsNot(first,second);self.assertIsNot(first.resolution,second.resolution)
        self.assertEqual(len(self.calls),1)
        with self.assertRaises(FrozenInstanceError):second.resolution.status='invalid'

    def test_different_providers_with_similar_source_are_not_merged(self):
        self.write(self.plugins/'other.py',SOURCE.replace('example','other'));self.approve('other')
        inv=self.invocation()
        for provider in ('example','other','example','other'):
            self.valid(inv.resolve(dict(PAIR,provider=provider)))
        self.assertEqual(len(self.calls),2)
        self.assertEqual(inv.cache_info()['providers'],2)

    def test_different_configuration_and_limits_create_distinct_keys_and_descriptions(self):
        keys=[]
        for i in range(2):
            cfg=self.config(invocation={'settings':{'example':{'profile':str(i)}},'limits':{'timeout_seconds':3+i}})
            with ProviderResolver(cfg,self.store).invocation() as inv:
                r=self.valid(inv.resolve(PAIR));self.valid(inv.resolve(PAIR))
                self.assertEqual(r.resolution.description['settings']['profile'],str(i))
                keys.append(r.provenance['invocation']['cache_key'])
        self.assertNotEqual(*keys);self.assertEqual(len(self.calls),2)

    def test_changed_plugin_version_requires_new_invocation_and_approval(self):
        inv=self.invocation();old=self.valid(inv.resolve(PAIR))
        self.write(self.provider,SOURCE.replace('plugin_version="1.0"','plugin_version="2.0"'))
        self.approve()
        stale=inv.resolve(PAIR)
        self.assertEqual(stale.resolution.reason,'invocation_changed')
        new=self.valid(self.invocation().resolve(PAIR))
        self.assertEqual(new.resolution.plugin.plugin_version,'2.0')
        self.assertNotEqual(new.provenance['invocation']['cache_key'],old.provenance['invocation']['cache_key'])
        self.assertEqual(len(self.calls),2)

    def test_changed_pinned_source_without_approval_is_not_reused(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR))
        self.write(self.provider,SOURCE+'\n# changed\n')
        result=inv.resolve(PAIR)
        self.assertEqual(result.resolution.reason,'provider_artifact_error')
        self.assertIsNone(result.resolution.description)
        self.assertTrue(inv.cache_info()['invalidated']);self.assertEqual(inv.cache_info()['entries'],0)
        self.assertEqual(inv.resolve(PAIR).resolution.reason,'invocation_changed')
        self.assertEqual(len(self.calls),1)

    def test_changed_declared_helper_and_interpretation_data_invalidate(self):
        self.write(self.plugins/'helper.py','VALUE="one"\n')
        self.write(self.plugins/'catalogue.json','{"revision":"one"}')
        self.write(self.plugins/'example.provider.json',json.dumps({'schema_version':1,'files':['helper.py','catalogue.json']}))
        # Declaration grammar is owned by the artifact service (see its fixture).
        self.approve()
        for filename in ('helper.py','catalogue.json'):
            inv=self.invocation();self.valid(inv.resolve(PAIR))
            path=self.plugins/filename
            self.write(path,path.read_text()+'\n')
            self.assertEqual(inv.resolve(PAIR).resolution.reason,'provider_artifact_error')
            self.approve()

    def test_revoke_then_reapprove_cannot_resurrect_a_cached_grant(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR))
        self.store.revoke(self.artifact);self.store.approve(self.artifact)
        r=inv.resolve(PAIR)
        self.assertEqual(r.resolution.reason,'invocation_changed')
        self.assertEqual(len(self.calls),1);self.assertEqual(inv.cache_info()['entries'],0)

    def test_unrelated_trust_changes_conservatively_invalidate_scope(self):
        self.write(self.plugins/'other.py',SOURCE.replace('example','other'))
        inv=self.invocation();self.valid(inv.resolve(PAIR));self.approve('other')
        self.assertEqual(inv.resolve(PAIR).resolution.reason,'invocation_changed')
        self.assertEqual(len(self.calls),1)

    def test_new_candidate_invalidates_even_when_not_approved(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR))
        self.write(self.plugins/'newcomer.py','raise RuntimeError("unapproved")')
        r=inv.resolve(PAIR)
        self.assertEqual(r.resolution.reason,'invocation_changed');self.assertEqual(len(self.calls),1)

    def test_removed_candidate_invalidates_instead_of_executing_fallback(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR));self.provider.unlink()
        self.assertEqual(inv.resolve(PAIR).resolution.reason,'invocation_changed')
        self.assertEqual(len(self.calls),1)

    def test_configuration_file_rewrite_invalidates_even_for_equivalent_values(self):
        path=self.write(self.project/'queuetie.toml','schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
        cfg=capture_provider_configuration(project=Config.load(self.project),load_user=False,environment=self.env)
        with ProviderResolver(cfg,self.store).invocation() as inv:
            self.valid(inv.resolve(PAIR));self.write(path,path.read_text()+'# changed generation\n')
            self.assertEqual(inv.resolve(PAIR).resolution.reason,'configuration_changed')
            self.assertTrue(inv.cache_info()['invalidated'])
            self.assertEqual(inv.resolve(PAIR).resolution.reason,'invocation_changed')
        self.assertEqual(len(self.calls),1)

    def test_success_is_discarded_when_inputs_change_during_execution(self):
        original=AuthorizedArtifact.execute
        def change(handle,**kw):
            result=original(handle,**kw)
            self.write(self.plugins/'newcomer.py','raise RuntimeError()')
            return result
        inv=self.invocation()
        with patch.object(AuthorizedArtifact,'execute',change):r=inv.resolve(PAIR)
        self.assertEqual(r.resolution.reason,'invocation_changed')
        self.assertIsNone(r.resolution.description);self.assertEqual(inv.cache_info()['entries'],0)

    def test_cache_hit_is_discarded_when_authority_changes_at_final_observation(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR));old=self.cfg.discover
        observations=[]
        def discover(cfg):
            observations.append(1)
            if len(observations)==2:self.store.revoke(self.artifact)
            return old()
        with patch.object(type(self.cfg),'discover',discover):r=inv.resolve(PAIR)
        self.assertEqual(r.resolution.reason,'invocation_changed');self.assertEqual(len(self.calls),1)
        self.assertIsNone(r.resolution.description)

    def test_deterministic_specification_rejection_is_cached_but_errors_are_not(self):
        inv=self.invocation();bad=dict(PAIR,spec='bad')
        first=inv.resolve(bad);second=inv.resolve(bad)
        self.assertEqual(first.resolution.status,'invalid');self.assertEqual(second.resolution.status,'invalid')
        self.assertTrue(second.provenance['invocation']['cache_hit']);self.assertEqual(len(self.calls),1)
        self.write(self.provider,SOURCE.replace('if raw_spec == "bad":','if raw_spec == "bad":').replace('return ModelSpecResult(', 'raise RuntimeError("oops")\n  return ModelSpecResult('))
        self.approve();fresh=self.invocation()
        for _ in range(2):self.assertEqual(fresh.resolve(PAIR).resolution.reason,'plugin_exception')
        self.assertEqual(len(self.calls),3);self.assertEqual(fresh.cache_info()['entries'],0)

    def test_unknown_and_untrusted_outcomes_are_not_retained(self):
        inv=self.invocation()
        for _ in range(4):self.assertEqual(inv.resolve({'provider':'missing','spec':'x'}).resolution.reason,'provider_missing')
        self.assertEqual(inv.cache_info()['entries'],0);self.assertEqual(inv.cache_info()['providers'],0)
        self.assertFalse(self.calls)

    def test_empty_inspect_skip_and_pre_cancel_do_not_read_any_provider_inputs(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR));token=CancellationToken();token.cancel()
        fail=AssertionError('unexpected provider work')
        with patch.object(type(self.cfg),'discover',side_effect=fail),patch.object(UserTrustStore,'snapshot',side_effect=fail),patch.object(resolution_module,'capture_artifact',side_effect=fail):
            for _ in range(30):
                self.assertEqual(inv.resolve(None).resolution.status,'not_applicable')
                for mode in ('inspect','skip'):self.assertEqual(inv.resolve(PAIR,mode=mode).resolution.status,'unchecked')
            self.assertEqual(inv.resolve(PAIR,cancellation=token).resolution.reason,'worker_cancelled')
        self.assertEqual(len(self.calls),1);self.assertEqual(inv.cache_info()['entries'],1)

    def test_cancel_at_end_of_cache_hit_never_returns_or_stores_success(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR));token=CancellationToken();old=self.cfg.discover;calls=[]
        def discover(cfg):
            calls.append(1)
            if len(calls)==2:token.cancel()
            return old()
        with patch.object(type(self.cfg),'discover',discover):result=inv.resolve(PAIR,cancellation=token)
        self.assertEqual(result.resolution.reason,'worker_cancelled');self.assertIsNone(result.resolution.description)
        self.assertEqual(len(self.calls),1)

    def test_lru_entry_eviction_is_deterministic(self):
        inv=self.invocation(max_entries=2)
        for spec in ('one','two','one','three','two'):
            self.valid(inv.resolve(dict(PAIR,spec=spec)))
        self.assertEqual([p[1]['spec'] for p in self.calls],['one','two','three','two'])
        info=inv.cache_info();self.assertEqual(info['entries'],2);self.assertEqual(info['evictions'],2)

    def test_byte_budget_counts_canonical_reports_and_both_output_channels(self):
        self.write(self.provider,SOURCE.replace('  return ModelSpecResult(', '  print("x" * 1000)\n  import sys\n  print("y" * 1000,file=sys.stderr)\n  return ModelSpecResult('));self.approve()
        inv=self.invocation();r=self.valid(inv.resolve(PAIR))
        size=inv.cache_info()['retained_bytes']
        from queuetie.provider_resolution import _encode
        base=r.to_dict();del base['model_resolution']['provenance']['invocation']
        self.assertEqual(size,128+len(_encode(base))+len(r.stdout)+len(r.stderr))
        small=self.invocation(max_bytes=size-1)
        for _ in range(2):self.valid(small.resolve(PAIR))
        self.assertEqual(small.cache_info()['entries'],0);self.assertEqual(small.cache_info()['bypasses'],2)
        self.assertEqual(len(self.calls),3)

    def test_zero_retention_uses_fresh_workers_without_persisting_results(self):
        for limits in ({'max_entries':0},{'max_bytes':0}):
            inv=self.invocation(**limits)
            for _ in range(2):self.valid(inv.resolve(PAIR))
            self.assertEqual(inv.cache_info()['entries'],0);self.assertEqual(inv.cache_info()['retained_bytes'],0)
        self.assertEqual(len(self.calls),4)

    def test_clear_cache_retains_generation_pins_and_forces_fresh_interpretation(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR));inv.clear_cache()
        self.assertEqual(inv.cache_info()['entries'],0);self.assertEqual(inv.cache_info()['providers'],1)
        self.valid(inv.resolve(PAIR));self.assertEqual(len(self.calls),2)
        self.write(self.provider,SOURCE+'\n');inv.clear_cache()
        self.assertEqual(inv.resolve(PAIR).resolution.reason,'provider_artifact_error')

    def test_provider_limit_fails_closed_and_does_not_lose_existing_pins(self):
        self.write(self.plugins/'other.py',SOURCE.replace('example','other'));self.approve('other')
        inv=self.invocation(max_providers=1);self.valid(inv.resolve(PAIR))
        r=inv.resolve(dict(PAIR,provider='other'))
        self.assertEqual(r.resolution.reason,'invocation_limit')
        self.assertEqual(len(self.calls),1);self.assertEqual(inv.cache_info()['entries'],0)
        self.assertTrue(inv.cache_info()['invalidated'])

    def test_directory_policy_code_changes_cannot_hide_behind_cache_eviction(self):
        # A user directory accepts new contents independently, but one invocation
        # must still reject a second generation of the same selected provider.
        outside=self.user/'providers';outside.mkdir(mode=0o700)
        path=self.write(outside/'example.py',SOURCE)
        cfg=resolve_provider_configuration(
            project_root=self.project,environment=self.env,
            project={'discovery':{'include_user':False,'include_entry_points':False}},
            user={'discovery':{'directories':[str(outside)]}})
        directory_store=UserTrustStore(self.user/'directory-state',self.project)
        directory_store.trust_directory(outside)
        with ProviderResolver(cfg,directory_store).invocation(limits=InvocationLimits(max_entries=0)) as inv:
            self.valid(inv.resolve(PAIR));self.write(path,SOURCE+'\n')
            self.assertEqual(inv.resolve(PAIR).resolution.reason,'invocation_changed')
        self.assertEqual(len(self.calls),1)

    def test_close_is_idempotent_releases_entries_and_forbids_reuse(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR));inv.close();inv.close()
        self.assertEqual(inv.cache_info()['retained_bytes'],0);self.assertEqual(inv.cache_info()['providers'],0)
        for call in (lambda:inv.resolve(PAIR),inv.clear_cache,inv.__enter__):
            with self.assertRaises(ValueError):call()

    def test_context_manager_closes_on_exception(self):
        inv=self.invocation()
        with self.assertRaisesRegex(RuntimeError,'caller'):
            with inv:self.valid(inv.resolve(PAIR));raise RuntimeError('caller')
        self.assertTrue(inv.cache_info()['closed']);self.assertEqual(inv.cache_info()['entries'],0)

    def test_simultaneous_identical_requests_coalesce_and_all_results_are_detached(self):
        inv=self.invocation();start=threading.Barrier(5)
        def resolve():start.wait(timeout=10);return inv.resolve(PAIR)
        with ThreadPoolExecutor(max_workers=5) as pool:
            results=list(pool.map(lambda _:resolve(),range(5)))
        for result in results:self.valid(result)
        self.assertEqual(len(self.calls),1);self.assertEqual(inv.cache_info()['hits'],4)
        self.assertEqual(len({id(r) for r in results}),5)

    def test_waiting_cancelled_caller_does_not_reuse_success(self):
        inv=self.invocation();entered=threading.Event();release=threading.Event();token=CancellationToken()
        original=AuthorizedArtifact.execute
        def held(handle,**kw):entered.set();self.assertTrue(release.wait(10));return original(handle,**kw)
        with patch.object(AuthorizedArtifact,'execute',held),ThreadPoolExecutor(max_workers=2) as pool:
            first=pool.submit(inv.resolve,PAIR);self.assertTrue(entered.wait(10))
            second=pool.submit(inv.resolve,PAIR,cancellation=token);token.cancel();release.set()
            self.valid(first.result(timeout=15));self.assertEqual(second.result(timeout=15).resolution.reason,'worker_cancelled')
        self.assertEqual(len(self.calls),1)

    def test_host_interrupt_invalidates_previously_cached_results(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR))
        with patch.object(type(self.cfg),'discover',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):inv.resolve(PAIR)
        self.assertTrue(inv.cache_info()['invalidated']);self.assertEqual(inv.cache_info()['entries'],0)

    def test_bad_host_arguments_never_execute_or_grow_cache(self):
        for options in ({'max_entries':True},{'max_entries':-1},{'max_bytes':65*1024*1024},{'max_providers':0},{'max_providers':4097}):
            with self.assertRaises(ValueError):InvocationLimits(**options)
        with self.assertRaises(TypeError):ProviderInvocation(object())
        with self.assertRaises(TypeError):ProviderResolver(self.cfg,self.store).invocation(limits={})
        for args in ({'mode':'oops'},{'cancellation':object()}):
            with self.assertRaises((TypeError,ValueError)):self.invocation().resolve(PAIR,**args)
        with self.assertRaises(TypeError):self.invocation().resolve_task(object())
        self.assertFalse(self.calls)

    def test_cache_info_is_detached_and_contains_no_spec_or_artifact_source(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR));info=inv.cache_info();info['limits']['max_entries']=0
        self.assertEqual(inv.cache_info()['limits']['max_entries'],128)
        self.assertNotIn(PAIR['spec'],repr(inv.cache_info()));self.assertNotIn(SOURCE,repr(inv.cache_info()))

    def test_no_persistent_cache_or_tracker_file_writes(self):
        before={p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        inv=self.invocation()
        for _ in range(2):self.valid(inv.resolve(PAIR))
        inv.close()
        after={p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before,after)

    def test_large_inventory_shares_work_without_retaining_per_item_records(self):
        inv=self.invocation(max_entries=3)
        for i in range(150):
            self.valid(inv.resolve(dict(PAIR,spec=str(i%3))))
            info=inv.cache_info();self.assertLessEqual(info['entries'],3)
            self.assertLessEqual(info['retained_bytes'],info['limits']['max_bytes'])
        self.assertEqual(len(self.calls),3);self.assertEqual(inv.cache_info()['hits'],147)
        self.assertEqual(inv.cache_info()['providers'],1)

    def test_task_identity_is_not_a_cache_key_but_raw_override_is(self):
        from queuetie.catalogue import read_tasks, serialize_metadata
        text=''
        for i in range(1,3):
            text+=f'<a id="todo-01-0{i}"></a>\n\n- [ ] **01.0{i} — Example**\n\n'+'<!-- task: '+serialize_metadata(dict(requires=[],after=[],priority=100,unit=None,model_override=PAIR))+' -->\n\n'
        # Real task acquisition is exercised in the shared public CLI scenario;
        # here use the same catalogue parser rather than a task-shaped mock.
        path=self.write(self.project/'TASKS.md',text)
        tasks=read_tasks(path)
        inv=self.invocation()
        for task in tasks.values():self.valid(inv.resolve_task(task))
        self.assertEqual(len(self.calls),1)

    def test_byte_limit_evicts_old_entries_without_truncating_interpretations(self):
        measured=self.invocation();self.valid(measured.resolve(dict(PAIR,spec='one')))
        maximum=measured.cache_info()['retained_bytes']+256
        inv=self.invocation(max_bytes=maximum)
        for spec in ('one','two','one'):
            r=self.valid(inv.resolve(dict(PAIR,spec=spec)))
            self.assertEqual(r.resolution.description['raw'],spec)
            self.assertLessEqual(inv.cache_info()['retained_bytes'],maximum)
        self.assertEqual(inv.cache_info()['entries'],1)
        self.assertEqual(inv.cache_info()['evictions'],2)
        self.assertEqual(len(self.calls),4)

    def test_bounded_snapshot_failure_is_typed_and_does_not_execute(self):
        observation=self.cfg.discover()
        huge=replace(observation,candidates=observation.candidates*5000)
        inv=self.invocation()
        with patch.object(type(self.cfg),'discover',return_value=huge):r=inv.resolve(PAIR)
        self.assertEqual(r.resolution.reason,'invocation_limit')
        self.assertEqual(r.provenance['failure']['code'],'invocation_snapshot_limit')
        self.assertTrue(inv.cache_info()['invalidated']);self.assertFalse(self.calls)

    def test_candidate_enumeration_order_is_not_a_generation_change(self):
        self.write(self.plugins/'other.py',SOURCE.replace('example','other'))
        observation=self.cfg.discover();reverse=replace(observation,candidates=tuple(reversed(observation.candidates)))
        inv=self.invocation()
        with patch.object(type(self.cfg),'discover',side_effect=[observation,reverse,reverse,observation]):
            self.valid(inv.resolve(PAIR));self.valid(inv.resolve(PAIR))
        self.assertEqual(len(self.calls),1);self.assertEqual(inv.cache_info()['hits'],1)

    def test_config_changed_during_final_snapshot_check_discards_result(self):
        path=self.write(self.project/'queuetie.toml','schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
        cfg=capture_provider_configuration(project=Config.load(self.project),load_user=False,environment=self.env)
        with ProviderResolver(cfg,self.store).invocation() as inv:
            self.valid(inv.resolve(PAIR));original=cfg.discover;calls=[]
            def changed(cfg):
                calls.append(1);data=original()
                if len(calls)==2:self.write(path,path.read_text()+'# changed during check\n')
                return data
            with patch.object(type(cfg),'discover',changed):r=inv.resolve(PAIR)
            self.assertEqual(r.resolution.reason,'configuration_changed')
            self.assertEqual(inv.cache_info()['entries'],0)
        self.assertEqual(len(self.calls),1)

    def test_artifact_changed_during_final_snapshot_check_discards_hit(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR));original=self.cfg.discover;calls=[]
        def changed(cfg):
            calls.append(1);data=original()
            if len(calls)==2:self.write(self.provider,SOURCE+'\n# changed during check\n')
            return data
        with patch.object(type(self.cfg),'discover',changed):r=inv.resolve(PAIR)
        self.assertEqual(r.resolution.reason,'provider_trust_error')
        self.assertIsNone(r.resolution.description);self.assertEqual(inv.cache_info()['entries'],0)
        self.assertEqual(len(self.calls),1)

    def test_failed_authority_check_on_hit_never_returns_a_cached_description(self):
        inv=self.invocation();self.valid(inv.resolve(PAIR))
        with patch.object(AuthorizedArtifact,'recheck',side_effect=ProviderTrustError('approval_revoked')):r=inv.resolve(PAIR)
        self.assertEqual(r.resolution.reason,'provider_trust_error')
        self.assertIsNone(r.resolution.description);self.assertEqual(inv.cache_info()['entries'],0)
        self.assertEqual(len(self.calls),1)

    def test_selected_api_version_and_schema_are_part_of_final_key(self):
        inv=self.invocation();report=self.valid(inv.resolve(PAIR))
        from queuetie.provider_invocation import _digest
        key,entry=next(iter(inv._entries.items()))
        identity=report.resolution.plugin
        from dataclasses import asdict
        self.assertEqual(key,_digest(dict(seed=entry.seed,plugin=asdict(identity))))
        changed=replace(identity,description_schema='other.v2')
        self.assertNotEqual(key,_digest(dict(seed=entry.seed,plugin=asdict(changed))))
