"""Real public-command waiting acceptance, shared with installation verification."""
import os
import sys
from waiting_scenario import run_scenario
from test_product import ProductCase, ROOT


class WaitingIntegrationTests(ProductCase):
    def test_waiting_and_reconsideration_through_public_commands(self):
        result = run_scenario([sys.executable, '-m', 'queuetie'], self.root/'waiting',
                              env=dict(os.environ, PYTHONPATH=str(ROOT/'src')))
        self.assertTrue(result['passed'])
        self.assertTrue(result['first_parent_and_rewrite_verified'])
        self.assertTrue(result['sequence_filler_did_not_unlock_dependants'])
        self.assertTrue(result['deferral_history_survives_cancel_remove_restore'])
