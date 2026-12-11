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


class TestFrrRouteMetrics(frr_metrics_mixin.FrrMetricsMixin,
                          metrics_base.NetworkExporterMetricsBase):
    """Verify frr_route_count_total / frr_route_fib_count_total against
    show ip route vrf all summary json (exporter PR #74).

    Skips when no non-zero routes are reported, or when FRR is absent, unless
    network_exporter_frr_expected is set. Read-only.
    """

    def _assert_route_reported(self, metric_name):
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        data = self._vtysh_json(
            hypervisor_ip, metrics_base.FRR_VTYSH_ROUTE_SUMMARY)
        field = metrics_base.FRR_ROUTE_METRIC_TO_SUMMARY_FIELD[metric_name]
        if not self._route_summary_truth(data, field):
            raise unittest.SkipTest(
                'No non-zero %s routes on %s' % (field, hypervisor_ip))
        self._assert_frr_metric_present(hypervisor_ip, metric_name)

    # --- presence ---

    def test_frr_route_count_total_reported(self):
        self._assert_route_reported(metrics_base.FRR_ROUTE_COUNT_TOTAL_METRIC)

    def test_frr_route_fib_count_total_reported(self):
        self._assert_route_reported(
            metrics_base.FRR_ROUTE_FIB_COUNT_TOTAL_METRIC)

    # --- value match vs vtysh ---

    def test_frr_route_count_total_matches_vtysh(self):
        self._assert_route_metric(metrics_base.FRR_ROUTE_COUNT_TOTAL_METRIC)

    def test_frr_route_fib_count_total_matches_vtysh(self):
        self._assert_route_metric(
            metrics_base.FRR_ROUTE_FIB_COUNT_TOTAL_METRIC)

    # --- project_id enrichment (OVN NB Logical_Router) ---

    def test_frr_route_count_total_exposes_project_id_label_key(self):
        self._assert_frr_exposes_project_id_key(
            metrics_base.FRR_ROUTE_COUNT_TOTAL_METRIC)

    def test_frr_route_count_total_project_id_matches_neutron(self):
        self._assert_frr_project_id_matches_neutron(
            metrics_base.FRR_ROUTE_COUNT_TOTAL_METRIC)
