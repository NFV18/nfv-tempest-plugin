# Copyright 2018 Red Hat, Inc.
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

from oslo_config import cfg

nfv_plugin_options = cfg.OptGroup(name="nfv_plugin_options",
                                  title="NFV plugin params")

NfvPluginOptions = [
    cfg.StrOpt('overcloud_node_user',
               default='heat-admin',
               help="SSH user for overcloud node - controller/compute"),
    cfg.StrOpt('overcloud_node_pass',
               default=None,
               help="SSH password for overcloud node - controller/compute"),
    cfg.StrOpt('overcloud_node_pkey_file',
               default='/var/lib/tempest/.ssh/id_ecdsa',
               help="SSH private key path for overcloud node - "
                    "controller/compute"),
    cfg.StrOpt("instance_user",
               default="cloud-user",
               help="SSH user for the guest instance"),
    cfg.StrOpt("instance_pass",
               default="password",
               help="SSH password for the guest instance"),
    cfg.DictOpt('instance_repo',
                default={},
                help='A comma separated dictionaries of the repositories.'
                     'The format of the repo definition -'
                     'repo_name1: repo_url1, repo_name2: repo_url2'),
    cfg.ListOpt('install_packages',
                default=[],
                help='A list of packages to install'),
    cfg.StrOpt('external_config_file',
               default=None,
               help="The path to yml file for additional configurations"),
    cfg.StrOpt('transfer_files_src',
               default='tests_scripts',
               help="Relative directory path that contains the test scripts"),
    cfg.StrOpt('transfer_files_dest',
               default='/usr/local/bin/nfv_scripts/',
               help="The default location of nfv test scripts"),
    cfg.StrOpt('external_resources_output_file',
               default='',
               help="The path to the file output of the created resources"),
    cfg.StrOpt('quota_cores',
               default=40,
               help="The numbers of cpu cores for the tenant use"),
    cfg.StrOpt('quota_ram',
               default=81920,
               help="The numbers of ram for the tenant use"),
    cfg.StrOpt('quota_instances',
               default=100,
               help="The numbers of instances for the tenant use"),
    cfg.IntOpt('instance_def_gw_mtu',
               default=None,
               help="The default gateway mtu value for the instance to be "
                    "tested. The test pings the default gateway from the "
                    "default route interface. If not provided, tries to "
                    "discover the mtu size."),
    cfg.BoolOpt('test_all_provider_networks',
                default=False,
                help="Verify provider networks attached to guests"),
    cfg.StrOpt('login_security_group_rules',
               default='[{"protocol": "tcp", "direction": "ingress", "port_range_max": "22", "port_range_min": "22", "ethertype": "IPv4"}, {"protocol": "icmp", "direction": "ingress", "ethertype": "IPv4"}, {"protocol": "tcp", "direction": "ingress", "port_range_max": "22", "port_range_min": "22", "ethertype": "IPv6"}, {"protocol": "ipv6-icmp", "direction": "ingress", "ethertype": "IPv6"}]',
               help='Configuration for test security groups.'
                    'The format is JSON. '
                    '"protocol":<icmp/udp/tcp> - string '
                    '"direction":<ingress/egress> - string '
                    '"port_range_max":<max_port_range> - string '
                    '"port_range_min":<min_port_range> - string '),
    cfg.StrOpt('max_qos_rules',
               default='[{"max_kbps": 4000000, "max_burst_kbps": 4000000 }'
                       ','
                       ' {"max_kbps": 9000000, "max_burst_kbps": 4000000 }]',
               help='Configuration for max qos rules.'
                    'The format is JSON. '
                    '"max_kbps":<kbps> - string '
                    '"max_burst_kbps":<kbps> - string '),
    cfg.StrOpt('min_qos_rules',
               default='[{"min_kbps": 25000000}]',
               help='Configuration for min qos rules.'
                    'The format is JSON. '
                    '"min_kbps":<kbps> - string '),
    cfg.StrOpt('undercloud_rc_file',
               default='/home/stack/stackrc',
               help="Full path to undercloud rc file"
                    "usually called stackrc"),
    cfg.ListOpt('network_exporter_bridges',
                default=['br-int'],
                help='Optional filter of OVS bridge names to verify on compute '
                     'hypervisors. Bridges are discovered on each hypervisor '
                     'with "ovs-vsctl list-br" and only those in this list are '
                     'checked (empty list checks every bridge found in OVS). '
                     'A bridge present in OVS but missing from exporter '
                     'metrics (instance :9105) fails the test.'),
    cfg.StrOpt('network_exporter_state_test_bridge',
               default='br-link0',
               help='OVS bridge for ephemeral veth interface state tests. Use a '
                    'kernel bridge (e.g. br-link0). If no bridge accepts the '
                    'disposable veth, the test is skipped (never uses existing '
                    'dataplane ports).'),
    cfg.StrOpt('network_exporter_state_test_interface',
               default='tpst-ovs-st',
               help='OVS/kernel netdev for the state-test veth (max 15 characters; '
                    'Linux IFNAMSIZ). Host peer is <name> with a -h suffix when '
                    'that fits, otherwise tpst-ovs-pe.'),
    cfg.IntOpt('network_exporter_traffic_ping_count',
               default=5000,
               help='ICMP echo requests sent between two test VMs for '
                    'ovs_interface_rx/tx_packets/bytes validation.'),
    cfg.IntOpt('network_exporter_traffic_packet_tolerance_pct',
               default=15,
               help='Allowed shortfall (percent) versus '
                    'network_exporter_traffic_ping_count when comparing '
                    'OVS counter deltas.'),
    cfg.IntOpt('network_exporter_traffic_min_bytes_per_packet',
               default=64,
               help='Minimum expected byte delta per counted packet when '
                    'validating tx/rx_bytes increases.'),
    cfg.IntOpt('network_exporter_router_traffic_packet_tolerance_pct',
               default=50,
               help='Allowed shortfall (percent) versus '
                    'network_exporter_traffic_ping_count when comparing '
                    'ovnc_router_port_traffic_* deltas. Router port counters '
                    'fed through metric-storage typically reflect roughly half '
                    'of the ICMP probes sent cross-subnet.'),
    cfg.IntOpt('network_exporter_router_traffic_min_packets',
               default=400,
               help='Floor for ovnc_router_port_traffic_pkts delta regardless '
                    'of ping count/tolerance.'),
    cfg.IntOpt('network_exporter_router_traffic_metric_scale_pct',
               default=28,
               help='When probes were transmitted, scale the counter '
                    'expectation to this percent of xmit count (metric-storage '
                    'typically reflects well under half of routed ICMP).'),
    cfg.StrOpt('network_exporter_datapath_name',
               default='ovs-system',
               help='Preferred OVS datapath name label for ovs_datapath_* '
                    'metrics. Auto-detected from exporter/dpctl/show when absent '
                    '(e.g. ovs-netdev on DPDK computes).'),
    cfg.StrOpt('network_exporter_datapath_type',
               default='system',
               help='Preferred OVS datapath type label (system or netdev). '
                    'Auto-detected when the configured pair is absent.'),
    cfg.IntOpt('network_exporter_datapath_min_flow_increase',
               default=1,
               help='Minimum ovs_datapath_flows_total increase after VM boot '
                    'and dataplane traffic.'),
    cfg.IntOpt('network_exporter_datapath_lookup_min_hits',
               default=1000,
               help='Minimum ovs_datapath_lookup_hits_total increase after '
                    'sustained VM ICMP traffic.'),
    cfg.IntOpt('network_exporter_pmd_min_iterations',
               default=1000,
               help='Minimum summed ovs_pmd_total/busy_iterations increase '
                    'after VM ICMP traffic on DPDK computes.'),
    cfg.IntOpt('network_exporter_pmd_min_packets',
               default=0,
               help='Minimum summed ovs_pmd_rx/tx_packets increase after VM '
                    'traffic. 0 scales from network_exporter_traffic_ping_count '
                    'and packet tolerance.'),
    cfg.FloatOpt('network_exporter_pmd_alignment_tolerance_pct',
                 default=0.01,
                 help='Allowed percent drift between pmd-perf-show and live '
                      ':9105 when counters advance between reads.'),
    cfg.IntOpt('network_exporter_pmd_alignment_min_delta',
               default=5000000,
               help='Minimum allowed absolute drift between sequential PMD '
                    'perf-show and exporter reads.'),
    cfg.FloatOpt('network_exporter_pmd_gauge_tolerance',
                 default=1.0,
                 help='Allowed absolute percent-point drift between '
                      'pmd-rxq-show and live :9105 for ovs_pmd_cpu_overhead '
                      'and ovs_pmd_rxq_usage gauges.'),
    cfg.FloatOpt('network_exporter_pmd_min_rxq_usage_pct',
                 default=0.0,
                 help='When >0, require this ovs_pmd_rxq_usage peak after VM '
                      'traffic. When 0, traffic activity is validated via '
                      'ovs_pmd_busy_iterations or ovs_pmd_rx_packets instead.'),
    cfg.IntOpt('network_exporter_error_udp_flood_packets',
               default=50000,
               help='UDP datagrams sent at high rate to a peer dataplane IP '
                    'without a listener, to induce ovs_interface_rx_dropped '
                    'increases on the receiver OVS port.'),
    cfg.StrOpt('network_exporter_sriov_physnet',
               default='',
               help='SR-IOV physnet name from tempest_config.yml test-networks '
                    '(port_type: direct). When set, only that physnet is created '
                    'for VM boot and ports_filter uses external,direct:<physnet>. '
                    'Requires test-networks with mgmt, tag: external, and direct '
                    'port_type. Must match a physical_network known to Neutron ML2.'),
    cfg.IntOpt('network_exporter_sriov_traffic_ping_count',
               default=150,
               help='ICMP echo requests sent between SR-IOV guests for '
                    'net_vf_receive/transmit_{packets,bytes}_total checks. '
                    'Without passwordless sudo on the guest, unprivileged ping '
                    'is limited to 200ms interval (~120s wall clock for 600 '
                    'packets).'),
    cfg.IntOpt('network_exporter_sriov_counter_tolerance_pct',
               default=20,
               help='Allowed shortfall (percent) versus '
                    'network_exporter_sriov_traffic_ping_count when checking '
                    'SR-IOV VF packet/byte counter growth.'),
    cfg.IntOpt('network_exporter_sriov_rx_drop_flood_packets',
               default=50000,
               help='UDP datagrams sent at high rate to the SR-IOV peer while '
                    'the receiver guest dataplane interface is down, to induce '
                    'net_vf_receive_dropped_total increases on the receiver VF.'),
    cfg.IntOpt('network_exporter_sriov_tx_drop_flood_packets',
               default=10000,
               help='UDP datagrams sent from the SR-IOV guest while the host '
                    'VF link is disabled, to induce net_vf_transmit_dropped_total '
                    'increases on the sender VF.'),
    cfg.IntOpt('network_exporter_sriov_broadcast_flood_packets',
               default=150,
               help='UDP datagrams sent to the SR-IOV subnet broadcast address '
                    'to drive net_vf_broadcast_packets_total on the receiver '
                    'VF. Uses SO_BROADCAST (not ping -b) because many direct '
                    'SR-IOV segments do not answer broadcast ICMP.'),
    cfg.IntOpt('network_exporter_sriov_multicast_flood_packets',
               default=150,
               help='UDP datagrams sent to 224.0.0.1 on the SR-IOV dataplane '
                    '(bound to the sender guest IP) to drive '
                    'net_vf_multicast_packets_total on the receiver VF. '
                    'Does not rely on a guest socket listener; L2 multicast '
                    'flooding on the direct segment is enough for the NIC '
                    'counter.'),
    cfg.BoolOpt('network_exporter_frr_expected',
                default=False,
                help='Whether the deployment under test is expected to run '
                     'FRR with BGP-EVPN (the openstack-network-exporter frr '
                     'collector, PR #74). False (default) makes the FRR '
                     'metric tests SkipTest when no FRR/vtysh is reachable, '
                     'so they are harmless on CI jobs without BGP-EVPN. Set '
                     'True on jobs that do deploy it to turn those skips into '
                     'failures.'),
    cfg.StrOpt('network_exporter_frr_vtysh_container',
               default='frr',
               help='Podman container name to exec vtysh in when the host '
                    'vtysh is not directly available (RHOSO EDPM runs FRR in '
                    'a container). Used as the ground-truth source the frr_* '
                    'exporter metrics are compared against.'),
    cfg.IntOpt('network_exporter_frr_counter_wait_sec',
               default=90,
               help='Seconds to wait between scrapes in the BGP message '
                    'counter monotonicity test. Should exceed one BGP '
                    'keepalive interval (default 60s) so '
                    'frr_bgp_peer_messages_*_total advance on an established '
                    'peer without any topology change.'),
    cfg.IntOpt('network_exporter_frr_uptime_tolerance_sec',
               default=30,
               help='Allowed difference (seconds) between '
                    'frr_bgp_peer_uptime_seconds and the vtysh peerUptimeMsec '
                    'ground truth, for scrape vs. CLI timing skew.'),
    cfg.BoolOpt('use_neutron_api_v2',
                default=False,
                help="Use neutron-tempest-plugin clients"),
    cfg.IntOpt('hypervisor_wait_timeout',
               default=500,
               help='Timeout in seconds to wait for the '
                    'hypervisor reachability'),
    cfg.StrOpt('hypervisor_tuning_details',
               default='{"packages": ["tuned-2*", "tuned-profiles-*", '
                       '"openvswitch2*"], "services": ["tuned", '
                       '"openvswitch"], "tuned_profiles": ["cpu-partitioning",'
                       '"realtime-virtual-host"], "kernel_args": ["hugepages",'
                       '"hugepagesz", "default_hugepagesz", "iommu=pt",'
                       '"isolcpus", "nohz=on", "nohz_full",'
                       '"rcu_nocbs", "intel_pstate"]}',
               help='Hypervisor tuning details include: packages, '
                    'services, tuned profiles nad kernel arguments'),
    cfg.StrOpt('igmp_config',
               default='{"pkts_tolerance": 50, "mcast_groups":'
                       '[{"ip": "239.0.0.1", "port": "10000", "tx_pkts": 200,'
                       '"pkt_size": 20}, {"ip": "238.0.0.5", "port": "5000",'
                       '"tx_pkts": 300, "pkt_size": 20}]}',
               help='IGMP configuration for the igmp snooping test'),
    cfg.DictOpt('igmp_queries',
                default={'tcpdump_timeout': 200},
                help='IGMP configuration for the igmp queries test. '
                     'Configure tcpdump_timeout to set how long the test will '
                     'wait to receive igmp queries'),
    cfg.DictOpt('igmp_reports',
                default={'reports_interface': 'br-dpdk0'},
                help='IGMP configuration for the igmp reports test. '
                     'Configure reports_interface to set the interface in '
                     'which it will be checked that igmp reports are present'),
    cfg.ListOpt('offload_nics',
                default=[],
                help='Network interfaces to be tested for the offload test. '
                     'By default, the nics discovered automatically'),
    cfg.ListOpt('aggregate_flavors',
                default=[],
                help='Each flavor represents a host aggregation'),
    cfg.IntOpt('offload_num_vms',
               default=4,
               help="Num of vms in testcase test_offload_ovs_flows"),
    cfg.IntOpt('flows_timeout',
               default=12,
               help="Flows will expire if no packet is received during "
                    "this time"),
    cfg.IntOpt('offload_injection_time',
               default=60,
               help="Injection time for checking flows and traffic in "
                    "representor port in hwoffload testing"),
    cfg.IntOpt('tcpdump_time',
               default=10,
               help="Time in seconds to split tcpdump file according to"
                    "the timestamp"),
    cfg.StrOpt('kernel_args',
               default='default_hugepagesz=1GB hugepagesz=1G hugepages=64 '
                       'iommu=pt intel_iommu=on isolcpus=2-19,22-39',
               help='kernel args expected in the stack after update'),
    cfg.StrOpt('lacp_config',
               default='{"bond_mode": "balance-tcp", "lacp_time": "fast",'
                       '"lacp_status": "negotiated",'
                       '"lacp_fallback_ab": "true"}',
               help='LACP configuration for LACP deployment test.'),
    cfg.StrOpt('autobalance_config',
               default='{"pmd-auto-lb": "true",'
                       '"pmd-auto-lb-improvement-threshold": "25",'
                       '"pmd-auto-lb-load-threshold": "70",'
                       '"pmd-auto-lb-rebal-interval": "2",'
                       '"pmd-cpu-mask": "fc000fc"}',
               help='Autobalance configuration for testcase'),
    cfg.StrOpt('multiqueue_config',
               default='[{"port":"dpdk2", "queues":3},'
                       '{"port":"dpdk3", "queues":3}]',
               help='Multiqueue configuration for testcase'),
    cfg.StrOpt('trex_mq_traffic_gen',
               default='/opt/bench-trafficgen/trafficgen/multiqueue.py',
               help='Multiqueue traffic generator path'),
    cfg.StrOpt('trex_queues_json_path',
               default='/tmp/queues.json',
               help='Learned data from queues configuration'),
    cfg.StrOpt('powersave_profile',
               default='cpu-partitioning-powersave',
               help='power-saving tuned profile for optimized energy'),
    cfg.StrOpt('idrac_data',
               default='{"nodes": ['
                       '{"pm_addr": "server1-bmc.mgmt.example.com",'
                       ' "pm_user": "root", "pm_password": "set_password"},'
                       '{"pm_addr": "server2-bmc.mgmt.example.com",'
                       ' "pm_user": "root", "pm_password": "set_password"}]}',
               help='Compute nodes idrac data.'),
    cfg.DictOpt('multiqueue_learning',
                default={'injector': '/opt/trex/current/multiqueue.py',
                         'pps': [{'1': 0.3, '0': 1.2, '2': 0.1},
                                 {'1': 0.3, '0': 0.8, '2': 0.1}],
                         'queues_json': '/tmp/queues.json',
                         'duration': 40,
                         'multiplier': 1,
                         'learn': False,
                         'pmd_rxq_affinity': [
                             {'interface': 'dpdk2',
                              'pmd_rxq_affinity': '0:3,1:5,2:7'},
                             {'interface': 'dpdk3',
                              'pmd_rxq_affinity': '0:3,1:5,2:7'}
                         ]
                         },
                help='Multiqueue injector configuration'),
    cfg.StrOpt('target_hypervisor',
               default='',
               help='Preferred hypervisor.'
                    'Establish a preferred hypervisor for test cases.'),
    cfg.BoolOpt('terraform_swift_integration',
                default=True,
                help="Enable Terraform integration to read from "
                     "Swift backend"),
    cfg.IntOpt('balance_tcp_retries',
               default=20,
               help="Number of retries in balance_tcp testcase"),
    cfg.IntOpt('balance_tcp_retries_sleep',
               default=15,
               help="Sleep between retries in balance_tcp testcase"),
    cfg.IntOpt('balance_tcp_measure_sleep',
               default=15,
               help="Sleep between initial and final measure in "
                    "balance_tcp testcase"),
    cfg.DictOpt('conf_files',
                default={'cpu_pinning_nova': '/var/lib/openstack/'
                         'nova/25-cpu-pinning-nova.conf',
                         'nova': '/var/lib/openstack/nova/01-nova.conf',
                         'sriov-nova': '/var/lib/openstack/nova/'
                         '03-sriov-nova.conf'},
                help='Configuration files'),
    cfg.StrOpt('live_migration_mode',
               default='block',
               choices=['block', 'shared', 'none'],
               help="Migration mode supported. Options: 'block', 'shared', "
                    "'none' (in case no live migration supported)"),
    cfg.StrOpt('dcb_yaml_template',
               default="""
               dcb_config:
                 - type: dcb
                   device: {first_interface}
                   dscp2prio:
                     - priority: 2
                       protocol: 24
                     - priority: 3
                       protocol: 8
                     - priority: 4
                       protocol: 12
               """,
               help='Default YAML configuration for DCB.')
]
