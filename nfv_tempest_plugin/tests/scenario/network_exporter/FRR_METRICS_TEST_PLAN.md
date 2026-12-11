# FRR collector metrics — standalone test plan

Covers the 12 metrics added by openstack-network-exporter PR #74 (the `frr`
collector + OVN Northbound `project_id` enrichment). Target: **CI machines**;
BGP-EVPN/FRR presence **varies per CI job**, so every test skips cleanly when
the feature (or a given object class) is absent, and a config toggle
(`network_exporter_frr_expected=True`) promotes those skips to failures on jobs
that do deploy it.

## Metrics under test

| Metric | Type | Identity labels | Enrichment | vtysh ground truth |
|---|---|---|---|---|
| `frr_bgp_peer_state` | gauge 0..5/-1 | vrf, peer, afi | project_id | `show bgp summary json` (bgpd) |
| `frr_bgp_peer_uptime_seconds` | gauge | vrf, peer, afi | project_id | ″ (`peerUptimeMsec/1000`) |
| `frr_bgp_peer_prefixes_received` | gauge | vrf, peer, afi | project_id | ″ (`pfxRcd`) |
| `frr_bgp_peer_prefixes_advertised` | gauge | vrf, peer, afi | project_id | ″ (`pfxSnt`) |
| `frr_bgp_peer_messages_sent_total` | counter | vrf, peer, afi | project_id | ″ (`msgSent`) |
| `frr_bgp_peer_messages_received_total` | counter | vrf, peer, afi | project_id | ″ (`msgRcvd`) |
| `frr_evpn_route_count` | gauge | rd, route_type | — | `show bgp l2vpn evpn json` (bgpd) |
| `frr_vrf_vni_info` | gauge =1 | vrf, vni | project_id | `show vrf vni json` (zebra) |
| `frr_evpn_rmac_count` | gauge | vni | — | `show evpn rmac vni all json` (zebra) |
| `frr_evpn_arp_cache_count` | gauge | vni | — | `show evpn arp-cache vni all json` (zebra) |
| `frr_route_count_total` | gauge (RIB) | vrf, protocol | project_id | `show ip route vrf all summary json` (zebra) |
| `frr_route_fib_count_total` | gauge (FIB) | vrf, protocol | project_id | ″ (`fib`) |

Collector filters the tests must replicate: EVPN route keys without `:` are
skipped; route-summary rows where `rib==0 && fib==0` are skipped; `vrfName`
defaults to `default`; state→float map idle=0..established=5, else -1.
`project_id` comes from OVN NB `Logical_Router` (`vr`+router_uuid[:12] →
`neutron:tenant_id`) and **degrades to `""`** when NB is unreachable.

## Design decisions (confirmed)

- **CI topology varies** → `_skip_or_fail_no_frr()` skips by default, fails when
  `network_exporter_frr_expected=True`.
- **Dynamic coverage**: static presence + value-match + enrichment for all, plus
  a self-contained **BGP counter monotonicity** test (re-scrape after a keepalive
  window; `messages_*_total` non-decreasing). No peer-flap / topology control.
- **Structure**: helpers in a new `frr_metrics_mixin.py` (mirrors
  `net_vf_metrics_mixin.py`); metric-name constants in `metrics_base.py`.

## Reused infrastructure (metrics_base.py)

`_metric_storage_samples`, `_scrape_compute_metrics_text`,
`_ovn_metric_scrape_outputs`, `_parse_prom_samples`, `_get_ssh_hypervisors`,
`_get_hypervisor_ip_from_undercloud`, `_ssh_run_unchecked_on_hypervisor`
(unchecked — FRR probes must never `self.fail` on a node without vtysh),
`_assert_metric_reported`, `METRIC_RETRY_*`, the `OVN_COVERAGE_SHOW_COMMANDS`
podman-fallback idiom, and the net_vf / router-port enrichment degrade-and-skip
pattern.

## New config options (config.py)

- `network_exporter_frr_expected` (Bool, default False)
- `network_exporter_frr_vtysh_container` (Str, default `frr`)
- `network_exporter_frr_counter_wait_sec` (Int, default 90)
- `network_exporter_frr_uptime_tolerance_sec` (Int, default 30)

## frr_metrics_mixin.py helpers

- `_frr_expected()`, `_skip_or_fail_no_frr(msg)`
- `_frr_vtysh_cmds(vtysh_cmd)` — host `sudo vtysh -c`, `vtysh -c`, then
  `sudo podman exec <container> vtysh -c` fallback chain.
- `_vtysh_json(hypervisor_ip, vtysh_cmd)` — run chain (unchecked), parse JSON,
  None on failure.
- `_frr_vtysh_hypervisors()` — nodes where `show bgp summary json` parses; empty
  ⇒ caller skips/fails.
- Ground-truth parsers replicating the collector exactly: `_bgp_peers_truth`,
  `_evpn_route_counts_truth`, `_vrf_vni_truth`, `_evpn_rmac_truth`,
  `_evpn_arp_truth`, `_route_summary_truth`.
- `_frr_samples(hypervisor_ip, metric)` — metric-storage first, live `:9105`
  fallback; `_frr_sample_map(metric, key_fn)` keyed on identity labels.
- `_assert_frr_value_match(metric, truth_map, key_fn, tol=0)` — every truth key
  present with matching value (tolerance for uptime).
- `_assert_frr_exposes_project_id_key(metric)` — live scrape keeps the key even
  when empty (absence ⇒ pre-enrichment build).
- `_assert_frr_project_id_matches_neutron(metric)` — map `vr<uuid12>` → Neutron
  router → tenant; **skip** on empty `project_id`.

## Test files

1. `test_frr_bgp_peer_metrics.py` — per-metric `_reported` presence; value-match
   vs `show bgp summary json` (state float, prefixes, uptime±tol, msg counts);
   `messages_sent/received_total` monotonicity; project_id schema + Neutron match.
2. `test_frr_evpn_metrics.py` — `frr_evpn_route_count` / `_rmac_count` /
   `_arp_cache_count` presence + value-match; skip when no EVPN AFI / no VNIs.
3. `test_frr_vrf_vni_metrics.py` — `frr_vrf_vni_info` presence, value==1, label
   fidelity, project_id schema + Neutron match; skip when no VRF↔VNI.
4. `test_frr_route_metrics.py` — RIB/FIB presence + value-match (applying the
   rib==0&&fib==0 filter), project_id schema + Neutron match.

Each test: pick an FRR vtysh node → build ground truth → skip if that object
class is empty → assert exporter matches. Heavy `LOG.warning` breadcrumbs for
node choice, ground-truth snapshot, retries, and every skip reason. No new
persistent resources (FRR state is observed read-only; monotonicity only waits).
