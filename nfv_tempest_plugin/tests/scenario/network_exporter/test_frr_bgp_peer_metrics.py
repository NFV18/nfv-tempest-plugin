# Copyright 2026 Red Hat, Inc.
# All Rights Reserved.
#
#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

from nfv_tempest_plugin.tests.scenario.network_exporter import (
    frr_metrics_mixin)
from nfv_tempest_plugin.tests.scenario.network_exporter import metrics_base
from oslo_log import log as logging

LOG = logging.getLogger('{} [-] nfv_plugin_test'.format(__name__))


class TestFrrBgpPeerMetrics(frr_metrics_mixin.FrrMetricsMixin,
                            metrics_base.NetworkExporterMetricsBase):
    """Verify frr_bgp_peer_* against show bgp summary json (exporter PR #74).

    Skips when no FRR/BGP is reachable unless network_exporter_frr_expected is
    set. All checks are read-only; the monotonicity tests only wait for the
    peer's own keepalives.
    """

    def _assert_bgp_reported(self, metric_name):
        hypervisor_ip, summary = self._require_frr_vtysh_hypervisor()
        peers = self._bgp_peers_truth(summary)
        if not peers:
            self._skip_or_fail_no_frr(
                'FRR reachable on %s but no BGP peers configured' %
                hypervisor_ip)
        self._assert_frr_metric_present(hypervisor_ip, metric_name)

    # --- presence ---

    def test_frr_bgp_peer_state_reported(self):
        self._assert_bgp_reported(metrics_base.FRR_BGP_PEER_STATE_METRIC)

    def test_frr_bgp_peer_uptime_seconds_reported(self):
        self._assert_bgp_reported(
            metrics_base.FRR_BGP_PEER_UPTIME_SECONDS_METRIC)

    def test_frr_bgp_peer_prefixes_received_reported(self):
        self._assert_bgp_reported(
            metrics_base.FRR_BGP_PEER_PREFIXES_RECEIVED_METRIC)

    def test_frr_bgp_peer_prefixes_advertised_reported(self):
        self._assert_bgp_reported(
            metrics_base.FRR_BGP_PEER_PREFIXES_ADVERTISED_METRIC)

    def test_frr_bgp_peer_messages_sent_total_reported(self):
        self._assert_bgp_reported(
            metrics_base.FRR_BGP_PEER_MESSAGES_SENT_METRIC)

    def test_frr_bgp_peer_messages_received_total_reported(self):
        self._assert_bgp_reported(
            metrics_base.FRR_BGP_PEER_MESSAGES_RECEIVED_METRIC)

    # --- value match vs vtysh ---

    def test_frr_bgp_peer_state_matches_vtysh(self):
        self._assert_bgp_peer_metric(metrics_base.FRR_BGP_PEER_STATE_METRIC)

    def test_frr_bgp_peer_uptime_seconds_matches_vtysh(self):
        self._assert_bgp_peer_metric(
            metrics_base.FRR_BGP_PEER_UPTIME_SECONDS_METRIC)

    def test_frr_bgp_peer_prefixes_received_matches_vtysh(self):
        self._assert_bgp_peer_metric(
            metrics_base.FRR_BGP_PEER_PREFIXES_RECEIVED_METRIC)

    def test_frr_bgp_peer_prefixes_advertised_matches_vtysh(self):
        self._assert_bgp_peer_metric(
            metrics_base.FRR_BGP_PEER_PREFIXES_ADVERTISED_METRIC)

    def test_frr_bgp_peer_messages_sent_total_matches_vtysh(self):
        self._assert_bgp_peer_metric(
            metrics_base.FRR_BGP_PEER_MESSAGES_SENT_METRIC)

    def test_frr_bgp_peer_messages_received_total_matches_vtysh(self):
        self._assert_bgp_peer_metric(
            metrics_base.FRR_BGP_PEER_MESSAGES_RECEIVED_METRIC)

    # --- counter monotonicity (self-contained, keepalive-driven) ---

    def test_frr_bgp_peer_messages_sent_total_advances(self):
        self._assert_bgp_counter_monotonic(
            metrics_base.FRR_BGP_PEER_MESSAGES_SENT_METRIC)

    def test_frr_bgp_peer_messages_received_total_advances(self):
        self._assert_bgp_counter_monotonic(
            metrics_base.FRR_BGP_PEER_MESSAGES_RECEIVED_METRIC)

    # --- project_id enrichment (OVN NB Logical_Router) ---

    def test_frr_bgp_peer_exposes_project_id_label_key(self):
        self._assert_frr_exposes_project_id_key(
            metrics_base.FRR_BGP_PEER_STATE_METRIC)

    def test_frr_bgp_peer_project_id_matches_neutron(self):
        self._assert_frr_project_id_matches_neutron(
            metrics_base.FRR_BGP_PEER_STATE_METRIC)
