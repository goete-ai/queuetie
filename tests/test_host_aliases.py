"""35.02: host-managed temporary-path aliases versus refused ancestor links.

Fixtures deliberately keep the platform's default temporary spelling. On macOS
that is /var/... (a root-owned alias of /private/var/...); on typical Linux it
is already canonical, so alias-specific expectations reduce to identity there.
Root ownership is simulated only for the helper's policy table.
"""
from __future__ import annotations

import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from queuetie import _provider_fs
from queuetie._provider_fs import resolve_host_aliases
from queuetie.config import Config
from queuetie.configuration_schema import ProviderConfigurationError
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_trust import ProviderTrustError, UserTrustStore


def owned(info, uid):
    values = list(info)
    values[stat.ST_UID] = uid
    return os.stat_result(values)


class HostAliasPolicyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt host alias ')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.system = self.base / 'system'; self.system.mkdir(mode=0o755)
        self.target = self.base / 'private target'; (self.target / 'deeper').mkdir(parents=True)
        (self.system / 'alias').symlink_to(self.target, target_is_directory=True)

    def resolve_as(self, path, *, root_owned=(), modes=None):
        real = os.lstat
        def lstat(value):
            info = real(value)
            if Path(value) in root_owned:
                info = owned(info, 0)
            if modes and Path(value) in modes:
                values = list(info); values[stat.ST_MODE] = stat.S_IFMT(info.st_mode) | modes[Path(value)]
                info = os.stat_result(values)
            return info
        with patch.object(_provider_fs.os, 'lstat', side_effect=lstat):
            return resolve_host_aliases(path)

    def test_only_root_owned_links_in_root_owned_unwritable_directories_are_followed(self):
        request = self.system / 'alias/deeper/file name.toml'
        both = (self.system, self.system / 'alias')
        self.assertEqual(self.resolve_as(request, root_owned=both), self.target / 'deeper/file name.toml')
        for root_owned, modes in (((), None), ((self.system / 'alias',), None), ((self.system,), None),
                                  (both, {self.system: 0o777}), (both, {self.system: 0o775})):
            with self.subTest(root_owned=root_owned, modes=modes):
                self.assertEqual(self.resolve_as(request, root_owned=root_owned, modes=modes), request)

    def test_missing_components_and_loops_are_returned_unchanged(self):
        both = (self.system, self.system / 'loop')
        (self.system / 'loop').symlink_to(self.system / 'loop')
        for request in (self.system / 'absent/child', self.system / 'loop/child'):
            with self.subTest(request=request):
                self.assertEqual(self.resolve_as(request, root_owned=both), request)
        self.assertEqual(resolve_host_aliases(Path('/')), Path('/'))

    def test_real_default_temporary_root_matches_canonical_spelling(self):
        default = Path(tempfile.gettempdir())
        self.assertEqual(resolve_host_aliases(default / 'a b/c'), Path(os.path.realpath(default)) / 'a b/c')


class HostAliasProductTests(unittest.TestCase):
    """Configuration and trust paths under default, canonical and spaced roots."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt host alias product ')
        self.addCleanup(temporary.cleanup)
        self.spelled = Path(temporary.name)          # platform default spelling
        self.canonical = self.spelled.resolve()
        self.spelled.chmod(0o700)

    def roots(self):
        return (('default', self.spelled), ('canonical', self.canonical))

    def tree(self):
        return sorted((str(p.relative_to(self.canonical)), p.is_symlink()) for p in self.canonical.rglob('*'))

    def user_config(self, base, name):
        home = base / name; (home / 'config/queuetie').mkdir(parents=True, mode=0o700)
        for directory in (home, home / 'config', home / 'config/queuetie'):
            directory.chmod(0o700)
        path = home / 'config/queuetie/queuetie.toml'
        path.write_text('schema = 1\n[providers]\nauthoring_policy = "required"\n', encoding='utf-8'); path.chmod(0o600)
        return home, path

    def test_user_configuration_reads_through_host_aliases_and_keeps_requested_spelling(self):
        for label, base in self.roots():
            with self.subTest(root=label):
                home, path = self.user_config(base, label + ' home')
                captured = capture_provider_configuration(
                    environment={'HOME': str(home), 'XDG_CONFIG_HOME': str(home / 'config')})
                source, = captured.sources
                self.assertEqual(source.as_dict()['path'], str(path))
                self.assertTrue(source.as_dict()['present'])
                self.assertEqual(captured.as_dict()['authoring_policy'], 'required')
                captured.assert_current()

    def test_user_owned_ancestor_link_is_still_refused_without_writes(self):
        _, path = self.user_config(self.canonical, 'real home')
        link = self.spelled / 'linked home'; link.symlink_to(self.canonical / 'real home', target_is_directory=True)
        before = self.tree()
        with self.assertRaises(ProviderConfigurationError) as raised:
            capture_provider_configuration(user_config_path=link / 'config/queuetie/queuetie.toml', environment={})
        self.assertEqual(raised.exception.reason, 'configuration_unreadable_or_unsafe')
        self.assertEqual(self.tree(), before)

    def test_project_cannot_supply_user_configuration_through_an_alias(self):
        project = self.canonical / 'project'; project.mkdir(mode=0o700)
        (project / 'queuetie.toml').write_text('schema = 1\n', encoding='utf-8')
        inside = self.spelled / 'project/user.toml'
        inside.write_text('schema = 1\n', encoding='utf-8'); inside.chmod(0o600)
        before = self.tree()
        with self.assertRaises(ProviderConfigurationError) as raised:
            capture_provider_configuration(project=Config.load(project), user_config_path=inside, environment={})
        self.assertEqual(raised.exception.reason, 'project_cannot_supply_user_configuration')
        self.assertEqual(self.tree(), before)

    def test_trust_store_is_canonical_and_project_containment_sees_aliases(self):
        project = self.canonical / 'project'; project.mkdir(mode=0o700)
        for label, base in self.roots():
            with self.subTest(root=label):
                store = UserTrustStore(base / (label + ' state'), project)
                self.assertEqual(store.directory, self.canonical / (label + ' state'))
                self.assertEqual(store.snapshot()['approvals'], {})
                with self.assertRaises(ProviderTrustError) as raised:
                    UserTrustStore(base / 'project/state', project)
                self.assertEqual(raised.exception.code, 'project_controlled_trust_store')
        self.assertFalse((project / 'state').exists())

    def test_directory_policy_uses_the_canonical_discovery_identity(self):
        plugins = self.spelled / 'user plugins'; plugins.mkdir(mode=0o700)
        store = UserTrustStore(self.spelled / 'state')
        result = store.trust_directory(plugins)
        self.assertEqual(result['path'], str(self.canonical / 'user plugins'))
        self.assertEqual(list(store.snapshot()['directories']), [str(self.canonical / 'user plugins')])
        self.assertTrue(store.revoke_directory(self.canonical / 'user plugins')['changed'])
        link = self.spelled / 'plugin link'; link.symlink_to(plugins, target_is_directory=True)
        with self.assertRaises(ProviderTrustError):
            store.trust_directory(link / 'nested')


if __name__ == '__main__':
    unittest.main()
