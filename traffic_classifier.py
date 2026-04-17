"""
Traffic Classification System - SDN Controller (Ryu)
Student: Vrunda.C | SRN: PES1UG24CS541
Project: Classify network traffic based on protocol type (TCP/UDP/ICMP)
"""

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ipv4, tcp, udp, icmp, arp
from ryu.lib import hub
import time


class TrafficClassifier(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(TrafficClassifier, self).__init__(*args, **kwargs)
        self.mac_to_port = {}

        # Per-protocol traffic statistics
        self.stats = {
            'TCP':   {'packets': 0, 'bytes': 0},
            'UDP':   {'packets': 0, 'bytes': 0},
            'ICMP':  {'packets': 0, 'bytes': 0},
            'ARP':   {'packets': 0, 'bytes': 0},
            'OTHER': {'packets': 0, 'bytes': 0},
        }
        self.total_packets = 0
        self.start_time = time.time()

        # Background thread: print stats every 10 seconds
        self.monitor_thread = hub.spawn(self._monitor)

    # ---------- periodic stats display ----------

    def _monitor(self):
        while True:
            hub.sleep(10)
            self._display_stats()

    def _display_stats(self):
        elapsed = time.time() - self.start_time
        print('\n' + '=' * 65)
        print('  TRAFFIC CLASSIFICATION REPORT  |  Vrunda.C | PES1UG24CS541')
        print(f'  Elapsed: {elapsed:.1f}s   |   Total Packets: {self.total_packets}')
        print('=' * 65)
        print(f'  {"Protocol":<10} {"Packets":>8} {"Bytes":>10}   Distribution')
        print('-' * 65)
        for proto, data in self.stats.items():
            pct = (data['packets'] / self.total_packets * 100) if self.total_packets else 0
            bar = '#' * int(pct / 4)
            print(f'  {proto:<10} {data["packets"]:>8} {data["bytes"]:>10}   {pct:5.1f}%  {bar}')
        print('=' * 65 + '\n')

    # ---------- OpenFlow handshake ----------

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        """Install table-miss flow: send all unmatched packets to controller."""
        datapath = ev.msg.datapath
        ofproto  = datapath.ofproto
        parser   = datapath.ofproto_parser

        match   = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        self._add_flow(datapath, priority=0, match=match, actions=actions)
        self.logger.info('Switch %s connected — table-miss installed.', datapath.id)

    # ---------- flow rule helpers ----------

    def _add_flow(self, datapath, priority, match, actions, buffer_id=None):
        ofproto = datapath.ofproto
        parser  = datapath.ofproto_parser
        inst    = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]

        kwargs = dict(datapath=datapath, priority=priority,
                      match=match, instructions=inst)
        if buffer_id is not None and buffer_id != ofproto.OFP_NO_BUFFER:
            kwargs['buffer_id'] = buffer_id

        datapath.send_msg(parser.OFPFlowMod(**kwargs))

    def _build_ip_match(self, parser, in_port, eth_pkt, ip_pkt, pkt):
        """Build a precise per-protocol OFPMatch for flow installation."""
        tcp_pkt  = pkt.get_protocol(tcp.tcp)
        udp_pkt  = pkt.get_protocol(udp.udp)
        icmp_pkt = pkt.get_protocol(icmp.icmp)

        base = dict(in_port=in_port,
                    eth_type=0x0800,
                    ipv4_src=ip_pkt.src,
                    ipv4_dst=ip_pkt.dst)

        if tcp_pkt:
            return parser.OFPMatch(**base, ip_proto=6,
                                   tcp_src=tcp_pkt.src_port,
                                   tcp_dst=tcp_pkt.dst_port)
        if udp_pkt:
            return parser.OFPMatch(**base, ip_proto=17,
                                   udp_src=udp_pkt.src_port,
                                   udp_dst=udp_pkt.dst_port)
        if icmp_pkt:
            return parser.OFPMatch(**base, ip_proto=1)

        return None

    # ---------- packet classification ----------

    def _classify(self, pkt):
        if pkt.get_protocol(tcp.tcp):
            return 'TCP'
        if pkt.get_protocol(udp.udp):
            return 'UDP'
        if pkt.get_protocol(icmp.icmp):
            return 'ICMP'
        if pkt.get_protocol(arp.arp):
            return 'ARP'
        return 'OTHER'

    # ---------- packet-in handler ----------

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg      = ev.msg
        datapath = msg.datapath
        ofproto  = datapath.ofproto
        parser   = datapath.ofproto_parser
        in_port  = msg.match['in_port']
        dpid     = datapath.id

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)
        if eth is None:
            return

        src, dst = eth.src, eth.dst
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][src] = in_port

        out_port = self.mac_to_port[dpid].get(dst, ofproto.OFPP_FLOOD)
        actions  = [parser.OFPActionOutput(out_port)]

        # Classify and record statistics
        proto    = self._classify(pkt)
        pkt_len  = len(msg.data)
        self.stats[proto]['packets'] += 1
        self.stats[proto]['bytes']   += pkt_len
        self.total_packets           += 1

        self.logger.info('[%s] %s -> %s | %d bytes | port %s -> %s',
                         proto, src, dst, pkt_len, in_port, out_port)

        # Install a proactive flow rule when destination MAC is known
        if out_port != ofproto.OFPP_FLOOD:
            ip_pkt = pkt.get_protocol(ipv4.ipv4)
            if ip_pkt:
                match = self._build_ip_match(parser, in_port, eth, ip_pkt, pkt)
                if match:
                    self._add_flow(datapath, priority=10, match=match,
                                   actions=actions, buffer_id=msg.buffer_id)
                    if msg.buffer_id != ofproto.OFP_NO_BUFFER:
                        return   # packet already forwarded via buffer

        # Send packet out manually if not handled via buffer
        data = msg.data if msg.buffer_id == ofproto.OFP_NO_BUFFER else None
        out  = parser.OFPPacketOut(datapath=datapath,
                                   buffer_id=msg.buffer_id,
                                   in_port=in_port,
                                   actions=actions,
                                   data=data)
        datapath.send_msg(out)
