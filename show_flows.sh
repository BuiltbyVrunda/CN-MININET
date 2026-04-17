#!/bin/bash
# Display current OpenFlow flow table and port statistics
# Student: Vrunda.C | PES1UG24CS541

echo ""
echo "============================================"
echo " Flow Table - Switch s1"
echo "============================================"
sudo ovs-ofctl -O OpenFlow13 dump-flows s1

echo ""
echo "============================================"
echo " Port Statistics - Switch s1"
echo "============================================"
sudo ovs-ofctl -O OpenFlow13 dump-ports s1

echo ""
echo "============================================"
echo " Switch Description"
echo "============================================"
sudo ovs-ofctl -O OpenFlow13 show s1
