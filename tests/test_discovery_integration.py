"""Discovery through the real CLI, with known-ID and archive/lifecycle integration."""
import os
import sys
from discovery_scenario import run_scenario
from test_product import ProductCase, ROOT


class DiscoveryIntegrationTests(ProductCase):
    def test_public_discovery_scenario_matches_real_completion_and_preserves_reads(self):
        report = run_scenario([sys.executable, '-m', 'queuetie'], self.root / 'scenario',
                              env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')))
        self.assertTrue(report['passed'])
        self.assertTrue(report['hypothetical_matches_actual_ready_delta'])
        self.assertGreaterEqual(report['command_count'], 40)
