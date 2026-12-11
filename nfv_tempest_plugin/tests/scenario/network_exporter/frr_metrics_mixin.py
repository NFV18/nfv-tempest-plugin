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

"""Shared helpers for the FRR collector metric tests.

Mirrors ``net_vf_metrics_mixin`` so the per-family test classes stay thin and
``metrics_base`` does not grow further. Every helper is read-only against the
deployment: FRR state is observed (vtysh JSON ground truth vs. the exporter's
frr_* samples), never mutated. When FRR / BGP-EVPN is not deployed (CI topology
varies per job) the helpers skip cleanly, unless
``network_exporter_frr_expected`` is set, which turns those skips into
failures.
"""

import json
import time
import unittest

from tempest import config

from nfv_tempest_plugin.tests.scenario.network_exporter import metrics_base
from oslo_log import log as logging

CONF = config.CONF
LOG = logging.getLogger('{} [-] nfv_plugin_test'.format(__name__))


class FrrMetricsMixin(object):
    """Mix into NetworkExporterMetricsBase for frr_* metric assertions."""

    # --- deployment presence / skip policy ---

    def _frr_expected(self):
        return CONF.nfv_plugin_options.network_exporter_frr_expected

    def _skip_or_fail_no_frr(self, msg):
        """Skip when FRR is absent, unless the job declares it expected."""
        if self._frr_expected():
            self.fail('%s (network_exporter_frr_expected=True)' % msg)
        raise unittest.SkipTest(msg)

    # --- vtysh ground truth ---

    def _frr_vtysh_cmds(self, vtysh_cmd):
        """Shell fallbacks to run a vtysh command and emit its JSON on stdout.

        Host vtysh first (EDPM nodes may expose it directly), then a podman
        exec into the FRR container (RHOSO runs FRR containerised). The command
        is quoted with single quotes; vtysh commands here contain no single
        quotes.
        """
        container = (
            CONF.nfv_plugin_options.network_exporter_frr_vtysh_container)
        return (
            "sudo vtysh -c '%s' 2>/dev/null" % vtysh_cmd,
            "vtysh -c '%s' 2>/dev/null" % vtysh_cmd,
            "sudo podman exec %s vtysh -c '%s' 2>/dev/null" % (
                container, vtysh_cmd),
        )

    def _vtysh_json(self, hypervisor_ip, vtysh_cmd):
        """Run a vtysh command on a node and parse its JSON, or None.

        Uses the unchecked SSH helper so a node without vtysh/FRR does not
        ``self.fail`` the whole test; callers treat None as "no FRR here".
        """
        for cmd in self._frr_vtysh_cmds(vtysh_cmd):
            out = self._ssh_run_unchecked_on_hypervisor(hypervisor_ip, cmd)
            if not out or not out.strip():
                continue
            try:
                return json.loads(out)
            except ValueError as exc:
                LOG.warning(
                    'vtysh %r on %s returned non-JSON (%s); trying next form',
                    vtysh_cmd, hypervisor_ip, exc)
        return None

    def _frr_candidate_hypervisors(self):
        """Nodes to probe for FRR: exporter :9105 targets, else Nova list."""
        return self._get_ssh_hypervisors('')

    def _frr_vtysh_hypervisor(self):
        """Return (hypervisor_ip, bgp_summary) for the first node with FRR.

        ``show bgp summary json`` is the cheapest proof that bgpd's VTY socket
        is reachable; the parsed summary is handed back so BGP callers reuse it
        without a second round trip. Returns (None, None) when no node runs
        FRR.
        """
        candidates = self._frr_candidate_hypervisors()
        if not candidates:
            LOG.warning('No hypervisors available to probe for FRR')
            return None, None
        for hypervisor_ip in candidates:
            summary = self._vtysh_json(
                hypervisor_ip, metrics_base.FRR_VTYSH_BGP_SUMMARY)
            if summary is not None:
                LOG.warning('FRR (bgpd vty) reachable on %s', hypervisor_ip)
                return hypervisor_ip, summary
        LOG.warning(
            'No FRR bgpd vty reachable on candidates %s', candidates)
        return None, None

    def _require_frr_vtysh_hypervisor(self):
        """Return (hypervisor_ip, summary), or skip/fail when no FRR found."""
        hypervisor_ip, summary = self._frr_vtysh_hypervisor()
        if hypervisor_ip is None:
            self._skip_or_fail_no_frr(
                'No FRR/vtysh reachable on any hypervisor; BGP-EVPN not '
                'deployed on this job')
        return hypervisor_ip, summary

    # --- ground-truth parsers (replicate the collector exactly) ---

    def _bgp_peers_truth(self, summary):
        """Map (vrf, peer, afi) -> peer dict from ``show bgp summary json``.

        Mirrors collectBGPSummary: each top-level key is an address family
        whose object carries a ``peers`` map; vrfName defaults to "default".
        """
        truth = {}
        if not isinstance(summary, dict):
            return truth
        for afi_key, afi_data in summary.items():
            if not isinstance(afi_data, dict):
                continue
            peers = afi_data.get('peers')
            if not isinstance(peers, dict):
                continue
            vrf = afi_data.get('vrfName') or metrics_base.FRR_DEFAULT_VRF
            for peer_addr, peer in peers.items():
                if not isinstance(peer, dict):
                    continue
                truth[(vrf, peer_addr, afi_key)] = peer
        return truth

    def _evpn_route_counts_truth(self, data):
        """Map (rd, route_type) -> count from ``show bgp l2vpn evpn json``."""
        counts = {}
        if not isinstance(data, dict):
            return counts
        for key, block in data.items():
            if ':' not in key or not isinstance(block, dict):
                continue
            rd = key
            for prefix_key, prefix in block.items():
                if prefix_key == 'rd' or not isinstance(prefix, dict):
                    continue
                for path in prefix.get('paths', []) or []:
                    if not isinstance(path, dict) or 'routeType' not in path:
                        continue
                    k = (rd, str(path['routeType']))
                    counts[k] = counts.get(k, 0) + 1
        return counts

    def _vrf_vni_truth(self, data):
        """Map (vrf, vni) -> entry from ``show vrf vni json``."""
        truth = {}
        if not isinstance(data, dict):
            return truth
        for entry in data.get('vrfs', []) or []:
            if not isinstance(entry, dict):
                continue
            truth[(entry.get('vrf', ''), str(entry.get('vni', '')))] = entry
        return truth

    def _evpn_vni_count_truth(self, data, field):
        """Map vni -> numeric field from the per-VNI EVPN rmac/arp JSON."""
        truth = {}
        if not isinstance(data, dict):
            return truth
        for vni, block in data.items():
            if not isinstance(block, dict) or field not in block:
                continue
            truth[vni] = float(block[field])
        return truth

    def _route_summary_truth(self, data, field):
        """Map (vrf, protocol) -> rib|fib from the route summary JSON.

        Replicates collectRouteSummary: rows where rib==0 and fib==0 are
        dropped (the collector never emits them).
        """
        truth = {}
        if not isinstance(data, dict):
            return truth
        for vrf, vrf_data in data.items():
            if not isinstance(vrf_data, dict):
                continue
            for route in vrf_data.get('routes', []) or []:
                if not isinstance(route, dict):
                    continue
                rib = float(route.get('rib', 0))
                fib = float(route.get('fib', 0))
                if rib == 0 and fib == 0:
                    continue
                truth[(vrf, route.get('type', ''))] = float(
                    route.get(field, 0))
        return truth

    # --- exporter samples ---

    def _frr_live_samples(self, hypervisor_ip, metric_name):
        """Parse frr_* samples from the node's own :9105 exposition.

        The frr collector reads the local FRR sockets, so the exporter on a
        node exposes that node's FRR state; comparing against vtysh on the same
        node avoids cross-node aggregation ambiguity and metric-storage lag.
        """
        text = self._scrape_compute_metrics_text(hypervisor_ip)
        return self._parse_prom_samples(text, metric_name)

    @staticmethod
    def _frr_sample_key(labels, key_labels):
        return tuple(labels.get(label, '') for label in key_labels)

    def _frr_live_sample_map(self, hypervisor_ip, metric_name, key_labels):
        """Map identity-tuple -> value from the node's :9105 scrape."""
        return {
            self._frr_sample_key(sample['labels'], key_labels): sample['value']
            for sample in self._frr_live_samples(hypervisor_ip, metric_name)
        }

    # --- presence ---

    def _assert_frr_metric_present(self, hypervisor_ip, metric_name):
        """Assert metric on the node's live :9105 scrape; log storage status.

        Live exposition is authoritative (metric-storage federation may lag);
        metric-storage is logged best-effort, mirroring
        ``_assert_ovn_controller_metric_best_effort``.
        """
        samples = self._frr_live_samples(hypervisor_ip, metric_name)
        self.assertNotEmpty(
            samples,
            "Metric '%s' not on compute :9105 scrape from %s (FRR reachable "
            "but metric absent)" % (metric_name, hypervisor_ip))
        storage_samples, query_error = self._metric_storage_samples(
            metric_name)
        if storage_samples:
            LOG.warning(
                "Metric '%s' present in metric-storage (%s samples) and on "
                ":9105 (%s samples)",
                metric_name, len(storage_samples), len(samples))
        else:
            LOG.warning(
                "Metric '%s' on :9105 (%s samples) but not yet in "
                "metric-storage (%s); federation may lag",
                metric_name, len(samples), query_error)
        return samples

    # --- value match (intersection semantics, robust to either-side drops) ---

    def _assert_frr_values_match(self, metric_name, exporter_map, truth_map,
                                 compare, desc):
        """Assert exporter values agree with vtysh truth on shared keys.

        Only keys present in both maps are checked (FRR versions and the
        collector can each drop entries), but at least one shared key is
        required so the test still proves a real comparison happened.
        """
        shared = sorted(set(exporter_map) & set(truth_map))
        self.assertNotEmpty(
            shared,
            '%s: no shared series between exporter %s and vtysh %s' % (
                metric_name, sorted(exporter_map), sorted(truth_map)))
        mismatches = []
        for key in shared:
            got = exporter_map[key]
            want = truth_map[key]
            if not compare(got, want):
                mismatches.append((key, got, want))
        self.assertEqual(
            [], mismatches,
            '%s %s mismatch (key, exporter, vtysh): %s' % (
                metric_name, desc, mismatches))
        LOG.warning(
            '%s %s matched vtysh on %s series: %s',
            metric_name, desc, len(shared),
            [(k, exporter_map[k]) for k in shared][:8])

    # --- project_id enrichment (OVN NB Logical_Router) ---

    def _neutron_vrf_project_map(self):
        """Map vr<router-uuid[:12]> -> tenant_id from Neutron routers (admin).

        Same convention the exporter's buildVRFProjectMap uses against the OVN
        NB Logical_Router table, derived here from Neutron so the test does not
        need direct NB access.
        """
        routers = self.os_admin.routers_client.list_routers()['routers']
        mapping = {}
        for router in routers:
            tenant = router.get('tenant_id') or router.get('project_id')
            if not tenant:
                continue
            clean = router['id'].replace('-', '')
            if len(clean) >= 12:
                mapping['vr' + clean[:12]] = tenant
        return mapping

    def _assert_frr_exposes_project_id_key(self, metric_name):
        """Assert the metric carries the project_id label key on live :9105.

        The exposition keeps the key even when NB enrichment degrades to "", so
        its absence means the exporter build predates PR #74 enrichment. Skips
        when the metric has no series at all (nothing to prove the schema on).
        """
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        samples = self._frr_live_samples(hypervisor_ip, metric_name)
        if not samples:
            self._skip_or_fail_no_frr(
                '%s has no series on %s; cannot check project_id schema' % (
                    metric_name, hypervisor_ip))
        has_key = any(
            metrics_base.FRR_PROJECT_ID_LABEL in sample['labels']
            for sample in samples)
        self.assertTrue(
            has_key,
            '%s on %s is missing the %r label key. Observed label keys: %s' % (
                metric_name, hypervisor_ip, metrics_base.FRR_PROJECT_ID_LABEL,
                sorted({key for sample in samples
                        for key in sample['labels']})))
        LOG.warning(
            '%s exposes the %r enrichment label key on :9105 (%s)',
            metric_name, metrics_base.FRR_PROJECT_ID_LABEL, hypervisor_ip)
        return hypervisor_ip, samples

    def _assert_frr_project_id_matches_neutron(self, metric_name):
        """Assert populated project_id values map to the right Neutron tenant.

        Only tenant VRFs (``vr*`` names) carry enrichment; the default VRF is
        always empty. Skips when no ``vr*`` series expose a non-empty
        project_id (NB enrichment degraded, or no per-tenant BGP/VRF/routes
        exist), mirroring the net_vf_info / router-port degrade-and-skip rule.
        """
        hypervisor_ip, samples = self._assert_frr_exposes_project_id_key(
            metric_name)
        vrf_project = self._neutron_vrf_project_map()
        checked = []
        for sample in samples:
            vrf = sample['labels'].get('vrf', '')
            project_id = sample['labels'].get(
                metrics_base.FRR_PROJECT_ID_LABEL, '')
            if not vrf.startswith('vr') or not project_id:
                continue
            self.assertIn(
                vrf, vrf_project,
                '%s exposes VRF %s with project_id=%s but no Neutron router '
                'maps to that VRF name (known: %s)' % (
                    metric_name, vrf, project_id, sorted(vrf_project)))
            self.assertEqual(
                vrf_project[vrf], project_id,
                '%s VRF %s project_id=%s != Neutron tenant %s' % (
                    metric_name, vrf, project_id, vrf_project[vrf]))
            checked.append((vrf, project_id))
        if not checked:
            raise unittest.SkipTest(
                '%s exposes no tenant VRF (vr*) series with a populated '
                'project_id on %s; NB enrichment degraded or no per-tenant '
                'VRFs exist. Schema key is present (asserted above).' % (
                    metric_name, hypervisor_ip))
        LOG.warning(
            '%s project_id verified against Neutron for VRF(s): %s',
            metric_name, checked)

    # --- BGP peer assertions ---

    def _assert_bgp_peer_metric(self, metric_name):
        """Value-match one frr_bgp_peer_* metric against show bgp summary."""
        hypervisor_ip, summary = self._require_frr_vtysh_hypervisor()
        peers = self._bgp_peers_truth(summary)
        if not peers:
            self._skip_or_fail_no_frr(
                'FRR reachable on %s but show bgp summary has no peers; no '
                'BGP sessions configured' % hypervisor_ip)
        exporter = self._frr_live_sample_map(
            hypervisor_ip, metric_name, metrics_base.FRR_BGP_PEER_KEY_LABELS)
        self.assertNotEmpty(
            exporter,
            '%s has no series on %s though BGP peers exist: %s' % (
                metric_name, hypervisor_ip, sorted(peers)))

        if metric_name == metrics_base.FRR_BGP_PEER_STATE_METRIC:
            truth = {
                key: float(metrics_base.FRR_BGP_STATE_TO_FLOAT.get(
                    str(peer.get('state', '')).lower(),
                    metrics_base.FRR_BGP_STATE_UNKNOWN))
                for key, peer in peers.items()}
            self._assert_frr_values_match(
                metric_name, exporter, truth,
                lambda got, want: float(got) == want, 'peer state')
            return
        if metric_name == metrics_base.FRR_BGP_PEER_UPTIME_SECONDS_METRIC:
            tol = (CONF.nfv_plugin_options.
                   network_exporter_frr_uptime_tolerance_sec)
            truth = {
                key: float(peer.get('peerUptimeMsec', 0)) / 1000.0
                for key, peer in peers.items()}
            self._assert_frr_values_match(
                metric_name, exporter, truth,
                lambda got, want: abs(float(got) - want) <= tol,
                'peer uptime (+/-%ss)' % tol)
            return

        field = metrics_base.FRR_BGP_PEER_METRIC_TO_SUMMARY_FIELD[metric_name]
        truth = {}
        for key, peer in peers.items():
            value = peer.get(field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                # Non-numeric (e.g. a state string for a down peer) — the
                # collector drops such peers too; leave out of the comparison.
                continue
            truth[key] = float(value)
        if metric_name in metrics_base.FRR_BGP_PEER_COUNTER_METRICS:
            # Counters advance between the vtysh snapshot and the scrape;
            # assert the exporter is at least the ground truth, not exact.
            self._assert_frr_values_match(
                metric_name, exporter, truth,
                lambda got, want: float(got) >= want, '%s (>=)' % field)
        else:
            self._assert_frr_values_match(
                metric_name, exporter, truth,
                lambda got, want: float(got) == want, field)

    def _assert_bgp_counter_monotonic(self, metric_name):
        """Re-scrape after a keepalive window; counter must not decrease.

        Self-contained dynamic check: an established BGP peer exchanges
        keepalives on its own, so frr_bgp_peer_messages_*_total advance with no
        topology change. Requires at least one established peer.
        """
        hypervisor_ip, summary = self._require_frr_vtysh_hypervisor()
        peers = self._bgp_peers_truth(summary)
        established = {
            key for key, peer in peers.items()
            if str(peer.get('state', '')).lower() == 'established'}
        if not established:
            states = {k: p.get('state') for k, p in peers.items()}
            raise unittest.SkipTest(
                'No established BGP peer on %s; counter cannot be expected to '
                'advance (peers: %s)' % (hypervisor_ip, states))
        before = self._frr_live_sample_map(
            hypervisor_ip, metric_name, metrics_base.FRR_BGP_PEER_KEY_LABELS)
        wait = CONF.nfv_plugin_options.network_exporter_frr_counter_wait_sec
        LOG.warning(
            '%s monotonicity: baseline on %s = %s; waiting %ss for keepalives',
            metric_name, hypervisor_ip,
            {k: before.get(k) for k in established if k in before}, wait)
        time.sleep(wait)
        after = self._frr_live_sample_map(
            hypervisor_ip, metric_name, metrics_base.FRR_BGP_PEER_KEY_LABELS)

        regressions = [
            (key, before[key], after[key])
            for key in set(before) & set(after)
            if after[key] < before[key]]
        self.assertEqual(
            [], regressions,
            '%s decreased (key, before, after): %s' % (
                metric_name, regressions))
        advanced = [
            (key, before.get(key), after.get(key))
            for key in established
            if key in before and key in after and after[key] > before[key]]
        self.assertNotEmpty(
            advanced,
            '%s did not advance for any established peer over %ss: before=%s '
            'after=%s' % (
                metric_name, wait,
                {k: before.get(k) for k in established},
                {k: after.get(k) for k in established}))
        LOG.warning(
            '%s advanced for established peer(s): %s', metric_name, advanced)

    # --- EVPN assertions ---

    def _assert_evpn_route_count(self):
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        data = self._vtysh_json(
            hypervisor_ip, metrics_base.FRR_VTYSH_EVPN_ROUTES)
        truth = self._evpn_route_counts_truth(data)
        if not truth:
            raise unittest.SkipTest(
                'No EVPN routes on %s (L2VPN-EVPN not configured)' %
                hypervisor_ip)
        exporter = self._frr_live_sample_map(
            hypervisor_ip, metrics_base.FRR_EVPN_ROUTE_COUNT_METRIC,
            ('rd', 'route_type'))
        self._assert_frr_values_match(
            metrics_base.FRR_EVPN_ROUTE_COUNT_METRIC, exporter,
            {k: float(v) for k, v in truth.items()},
            lambda got, want: float(got) == want, 'route count per rd/type')

    def _assert_evpn_vni_count(self, metric_name, vtysh_cmd, field):
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        data = self._vtysh_json(hypervisor_ip, vtysh_cmd)
        truth = self._evpn_vni_count_truth(data, field)
        if not truth:
            raise unittest.SkipTest(
                'No EVPN VNIs with %s on %s (EVPN not configured)' % (
                    field, hypervisor_ip))
        exporter = self._frr_live_sample_map(
            hypervisor_ip, metric_name, ('vni',))
        # exporter keys are 1-tuples (vni,); align the truth map.
        self._assert_frr_values_match(
            metric_name, exporter, {(vni,): val for vni, val in truth.items()},
            lambda got, want: float(got) == want, '%s per vni' % field)

    # --- VRF/VNI info ---

    def _assert_vrf_vni_info(self):
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        data = self._vtysh_json(hypervisor_ip, metrics_base.FRR_VTYSH_VRF_VNI)
        truth = self._vrf_vni_truth(data)
        if not truth:
            raise unittest.SkipTest(
                'No VRF<->VNI mappings on %s (EVPN L3 not configured)' %
                hypervisor_ip)
        samples = self._frr_live_samples(
            hypervisor_ip, metrics_base.FRR_VRF_VNI_INFO_METRIC)
        by_key = {
            self._frr_sample_key(
                sample['labels'], metrics_base.FRR_VRF_VNI_KEY_LABELS): sample
            for sample in samples}
        shared = sorted(set(by_key) & set(truth))
        self.assertNotEmpty(
            shared,
            '%s: no shared (vrf, vni) series exporter %s vs vtysh %s' % (
                metrics_base.FRR_VRF_VNI_INFO_METRIC, sorted(by_key),
                sorted(truth)))
        label_mismatches = []
        for key in shared:
            sample = by_key[key]
            self.assertEqual(
                1.0, float(sample['value']),
                '%s value must be 1 for %s, got %s' % (
                    metrics_base.FRR_VRF_VNI_INFO_METRIC, key,
                    sample['value']))
            entry = truth[key]
            labels = sample['labels']
            for label, want in (
                    ('state', entry.get('state', '')),
                    ('router_mac', entry.get('routerMac', '')),
                    ('vxlan_intf', entry.get('vxlanIntf', '')),
                    ('svi_intf', entry.get('sviIntf', ''))):
                if want and labels.get(label, '') != want:
                    label_mismatches.append(
                        (key, label, labels.get(label), want))
        self.assertEqual(
            [], label_mismatches,
            '%s label mismatch (key, label, exporter, vtysh): %s' % (
                metrics_base.FRR_VRF_VNI_INFO_METRIC, label_mismatches))
        LOG.warning(
            '%s matched vtysh for %s VRF/VNI series: %s',
            metrics_base.FRR_VRF_VNI_INFO_METRIC, len(shared), shared)

    # --- route summary ---

    def _assert_route_metric(self, metric_name):
        hypervisor_ip, _summary = self._require_frr_vtysh_hypervisor()
        data = self._vtysh_json(
            hypervisor_ip, metrics_base.FRR_VTYSH_ROUTE_SUMMARY)
        field = metrics_base.FRR_ROUTE_METRIC_TO_SUMMARY_FIELD[metric_name]
        truth = self._route_summary_truth(data, field)
        if not truth:
            raise unittest.SkipTest(
                'No non-zero %s routes on %s' % (field, hypervisor_ip))
        exporter = self._frr_live_sample_map(
            hypervisor_ip, metric_name, metrics_base.FRR_ROUTE_KEY_LABELS)
        self._assert_frr_values_match(
            metric_name, exporter, truth,
            lambda got, want: float(got) == want,
            '%s per vrf/protocol' % field)
