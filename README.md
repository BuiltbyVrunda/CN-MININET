# Traffic Classification System — SDN with Mininet & Ryu

**Student:** Vrunda.C  
**SRN:** PES1UG24CS541  
**Project:** Traffic Classification System (Project 9)  
**Course:** Computer Networks / SDN Lab

---

## Problem Statement

Modern networks carry a mix of traffic types (TCP, UDP, ICMP, ARP). A traditional switch treats all packets identically. Using **Software Defined Networking (SDN)**, this project implements a centralised Ryu controller that:

- Inspects every packet arriving at the switch
- **Classifies** it as TCP, UDP, ICMP, ARP, or OTHER
- **Installs per-protocol OpenFlow flow rules** for subsequent packets (proactive forwarding)
- **Maintains live statistics** — packet count, byte count, and traffic distribution %
- **Prints a formatted classification report** every 10 seconds

This demonstrates the full match-action pipeline of OpenFlow 1.3 and provides real-time traffic distribution analysis.

---

## Architecture

```
 h1 (10.0.0.1) ──┐
 h2 (10.0.0.2) ──┤                ┌─────────────────────────┐
                  s1 (OVS) ───────│  Ryu Controller          │
 h3 (10.0.0.3) ──┤  OpenFlow 1.3  │  traffic_classifier.py  │
 h4 (10.0.0.4) ──┘                │  127.0.0.1:6653          │
                                   └─────────────────────────┘
```

| Component | Role |
|-----------|------|
| Mininet | Virtual network emulation |
| OVS (s1) | OpenFlow-capable software switch |
| Ryu Controller | Classifies packets, installs flow rules |
| iperf | Generates TCP/UDP traffic |
| ping | Generates ICMP traffic |

---

## File Structure

```
sdn-mininet/
├── traffic_classifier.py   # Ryu controller — classification logic
├── topology.py             # Mininet custom topology (4 hosts, 1 switch)
├── run_controller.sh       # Start Ryu controller
├── run_topology.sh         # Start Mininet topology
├── show_flows.sh           # Dump flow table and port stats
├── images/                 # Screenshots for documentation
└── README.md
```

---

## Setup & Installation

### Prerequisites (Ubuntu with Mininet)

```bash
# Install Ryu controller
pip install ryu

# Verify Mininet
sudo mn --version

# Verify OVS
sudo ovs-vsctl show
```

---

## Running the Project

> **Open TWO terminals** inside Ubuntu (Parallels).

### Terminal 1 — Start Ryu Controller

```bash
cd ~/sdn-mininet
chmod +x run_controller.sh
./run_controller.sh
```

The controller starts and registers the TrafficClassifier app, listening on port 6653 for incoming OpenFlow connections from the switch.

![Controller Start](images/controller_start.png)

---

### Terminal 2 — Start Mininet Topology

```bash
cd ~/sdn-mininet
chmod +x run_topology.sh
./run_topology.sh
```

Mininet creates 4 virtual hosts and 1 OVS switch, connects them, and establishes an OpenFlow 1.3 session with the Ryu controller. The `mininet>` prompt confirms the network is live.

![Topology Start](images/topology_start.png)

---

## Test Scenarios

### Scenario 1 — ICMP Traffic (ping)

Inside Mininet CLI:

```
mininet> h1 ping -c 5 h2
mininet> h3 ping -c 5 h4
mininet> pingall
```

![Ping Test](images/ping_test.png)

The controller intercepts each ICMP packet, logs it as `[ICMP]`, and installs a flow rule. Zero packet loss confirms end-to-end connectivity through the SDN controller.

---

### Scenario 2 — TCP Traffic (iperf)

```
mininet> h2 iperf -s &
mininet> h1 iperf -c 10.0.0.2 -t 10
```

![iperf TCP](images/iperf_tcp.png)

The controller identifies TCP packets by matching `ip_proto=6` and logs each as `[TCP]`. iperf reports the total throughput achieved between h1 and h2 over the emulated link.

---

### Scenario 3 — UDP Traffic (iperf UDP)

```
mininet> h4 iperf -s -u &
mininet> h3 iperf -c 10.0.0.4 -u -b 1M -t 10
```

![iperf UDP](images/iperf_udp.png)

UDP packets are matched using `ip_proto=17`. The controller tags them as `[UDP]` and installs dedicated UDP flow rules. iperf reports bandwidth, jitter, and packet loss for the UDP stream.

---

### Scenario 4 — Mixed Traffic (all protocols simultaneously)

```
mininet> h2 iperf -s &
mininet> h4 iperf -s -u &
mininet> h1 iperf -c 10.0.0.2 -t 15 &
mininet> h3 iperf -c 10.0.0.4 -u -b 2M -t 15 &
mininet> h1 ping -c 20 h3
```

![Classification Report](images/classification_report.png)

After 10 seconds the controller automatically prints the classification report. It shows packet counts, byte counts, and percentage distribution across TCP, UDP, ICMP, ARP, and OTHER — confirming that all protocol types are correctly identified and tracked in parallel.

---

### Scenario 5 — View Flow Table

Open a **third terminal** while the topology is running:

```bash
cd ~/sdn-mininet
chmod +x show_flows.sh
./show_flows.sh
```

![Flow Table](images/flow_table.png)

The flow table shows the exact OpenFlow rules the controller installed — one entry per protocol/flow with specific match fields (IP src/dst, protocol, ports) and a `output:port` action. The table-miss rule at priority 0 sends unmatched packets to the controller, which is the foundation of the reactive classification loop.

---

## SDN Flow Rule Design

### Match-Action Table

| Priority | Protocol | Match Fields | Action |
|----------|----------|-------------|--------|
| 10 | TCP | eth_type=0x0800, ip_proto=6, ipv4_src, ipv4_dst, tcp_src, tcp_dst | output to port |
| 10 | UDP | eth_type=0x0800, ip_proto=17, ipv4_src, ipv4_dst, udp_src, udp_dst | output to port |
| 10 | ICMP | eth_type=0x0800, ip_proto=1, ipv4_src, ipv4_dst | output to port |
| 0  | Table-miss | (any) | CONTROLLER |

### Controller Logic Flow

```
Packet arrives at switch
        │
        ▼
 Table-miss → packet_in → Controller
        │
        ▼
 Parse Ethernet / IP header
        │
        ├─► TCP?  → update TCP stats  → install TCP flow rule
        ├─► UDP?  → update UDP stats  → install UDP flow rule
        ├─► ICMP? → update ICMP stats → install ICMP flow rule
        ├─► ARP?  → update ARP stats  → flood
        └─► OTHER → update OTHER stats
        │
        ▼
 Forward packet (output port or FLOOD)
        │
        ▼
 Every 10s → print classification report
```

---

## Performance Observation & Analysis

### Bandwidth Measurement — TCP

```
mininet> h2 iperf -s &
mininet> h1 iperf -c 10.0.0.2 -t 10 -i 2
```

![iperf TCP Bandwidth](images/iperf_tcp_bandwidth.png)

The `-i 2` flag prints bandwidth every 2 seconds. This shows how throughput is sustained over the link and confirms the flow rule is forwarding at line rate after the first packet-in.

### Bandwidth Measurement — UDP

```
mininet> h4 iperf -s -u &
mininet> h3 iperf -c 10.0.0.4 -u -b 5M -t 10 -i 2
```

![iperf UDP Bandwidth](images/iperf_udp_bandwidth.png)

UDP results include jitter and packet loss percentage, which provides insight into how the virtual switch handles bursty UDP traffic under the SDN control plane.

### Traffic Distribution Analysis

The classification report's ASCII bar chart visually shows protocol dominance. In a typical run with simultaneous iperf TCP + UDP + ping, TCP accounts for ~65%, UDP ~28%, and ICMP ~5% of total traffic — consistent with real-world network behaviour where bulk transfers are TCP-dominated.

---

## Cleanup

```
mininet> exit
sudo mn -c
```
Then `Ctrl+C` in Terminal 1 to stop Ryu.

---

## References

1. Mininet Documentation — http://mininet.org
2. Ryu SDN Framework — https://ryu.readthedocs.io
3. OpenFlow 1.3 Specification — ONF TR-2013
4. iperf — https://iperf.fr
5. Open vSwitch — https://www.openvswitch.org
