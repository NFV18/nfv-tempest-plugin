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

import unittest

from nfv_tempest_plugin.tests.scenario.network_exporter import (
    frr_metrics_mixin)
from nfv_tempest_plugin.tests.scenario.network_exporter import metrics_base
from oslo_log import log as logging

LOG = logging.getLogger('{} [-] nfv_plugin_test'.format(__name__))


class TestFrrEvpnMetrics(frr_metrics_mixin.FrrMetricsMixin,
                         metrics_base.NetworkExporterMetricsBase):
    """Verify frr_evpn_* counts against zebra/bgpd EVPN JSON (exporter PR #74).

    Skips when EVPN (routes / VNIs) is not configured, or when FRR is absent,
    unless network_exporter_frr_expected is set. Read-only.
    """

    # --- presence ---

    def test_frr_evpn_route_count_reported(self):
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        data = self._vtysh_json(
            hypervisor_ip, metrics_base.FRR_VTYSH_EVPN_ROUTES)
        if not self._evpn_route_counts_truth(data):
            raise unittest.SkipTest(
                'No EVPN routes on %s (L2VPN-EVPN not configured)' %
                hypervisor_ip)
        self._assert_frr_metric_present(
            hypervisor_ip, metrics_base.FRR_EVPN_ROUTE_COUNT_METRIC)

    def test_frr_evpn_rmac_count_reported(self):
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        data = self._vtysh_json(
            hypervisor_ip, metrics_base.FRR_VTYSH_EVPN_RMAC)
        if not self._evpn_vni_count_truth(data, 'numRmacs'):
            raise unittest.SkipTest(
                'No EVPN RMAC VNIs on %s' % hypervisor_ip)
        self._assert_frr_metric_present(
            hypervisor_ip, metrics_base.FRR_EVPN_RMAC_COUNT_METRIC)

    def test_frr_evpn_arp_cache_count_reported(self):
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        data = self._vtysh_json(hypervisor_ip, metrics_base.FRR_VTYSH_EVPN_ARP)
        if not self._evpn_vni_count_truth(data, 'numArpNd'):
            raise unittest.SkipTest(
                'No EVPN ARP-cache VNIs on %s' % hypervisor_ip)
        self._assert_frr_metric_present(
            hypervisor_ip, metrics_base.FRR_EVPN_ARP_CACHE_COUNT_METRIC)

    # --- value match vs vtysh ---

    def test_frr_evpn_route_count_matches_vtysh(self):
        self._assert_evpn_route_count()

    def test_frr_evpn_rmac_count_matches_vtysh(self):
        self._assert_evpn_vni_count(
            metrics_base.FRR_EVPN_RMAC_COUNT_METRIC,
            metrics_base.FRR_VTYSH_EVPN_RMAC, 'numRmacs')

    def test_frr_evpn_arp_cache_count_matches_vtysh(self):
        self._assert_evpn_vni_count(
            metrics_base.FRR_EVPN_ARP_CACHE_COUNT_METRIC,
            metrics_base.FRR_VTYSH_EVPN_ARP, 'numArpNd')
