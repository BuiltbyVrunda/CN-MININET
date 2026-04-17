"""
Custom Mininet Topology - Traffic Classification System
Student: Vrunda.C | SRN: PES1UG24CS541

Topology:
    h1 (10.0.0.1) ─┐
    h2 (10.0.0.2) ─┤
                    s1 ── Ryu Controller (127.0.0.1:6653)
    h3 (10.0.0.3) ─┤
    h4 (10.0.0.4) ─┘
"""

from mininet.net import Mininet
from mininet.node import RemoteController, OVSKernelSwitch
from mininet.topo import Topo
from mininet.log import setLogLevel, info
from mininet.cli import CLI
from mininet.link import TCLink


class ClassifierTopo(Topo):
    def build(self):
        s1 = self.addSwitch('s1', protocols='OpenFlow13')

        h1 = self.addHost('h1', ip='10.0.0.1/24', mac='00:00:00:00:00:01')
        h2 = self.addHost('h2', ip='10.0.0.2/24', mac='00:00:00:00:00:02')
        h3 = self.addHost('h3', ip='10.0.0.3/24', mac='00:00:00:00:00:03')
        h4 = self.addHost('h4', ip='10.0.0.4/24', mac='00:00:00:00:00:04')

        self.addLink(h1, s1, bw=10)
        self.addLink(h2, s1, bw=10)
        self.addLink(h3, s1, bw=10)
        self.addLink(h4, s1, bw=10)


def run():
    setLogLevel('info')
    topo = ClassifierTopo()
    net  = Mininet(topo=topo, controller=None,
                   switch=OVSKernelSwitch, link=TCLink)

    net.addController('c0', controller=RemoteController,
                      ip='127.0.0.1', port=6653)
    net.start()

    # Force OpenFlow 1.3 on the switch
    net['s1'].cmd('ovs-vsctl set bridge s1 protocols=OpenFlow13')

    info('\n' + '=' * 55 + '\n')
    info('  Traffic Classification Topology Ready\n')
    info('  Vrunda.C | PES1UG24CS541\n')
    info('=' * 55 + '\n')
    info('  Hosts:\n')
    info('    h1 -> 10.0.0.1\n')
    info('    h2 -> 10.0.0.2\n')
    info('    h3 -> 10.0.0.3\n')
    info('    h4 -> 10.0.0.4\n')
    info('  Switch: s1 (OpenFlow 1.3)\n')
    info('  Controller: Ryu at 127.0.0.1:6653\n')
    info('=' * 55 + '\n\n')
    info('Run test commands inside CLI — see README for steps.\n\n')

    CLI(net)
    net.stop()


if __name__ == '__main__':
    run()
