#!/bin/bash
# Start Ryu controller with the Traffic Classifier app
# Student: Vrunda.C | PES1UG24CS541

echo "============================================"
echo " Starting Ryu Traffic Classifier Controller"
echo " Vrunda.C | PES1UG24CS541"
echo "============================================"

ryu-manager --verbose traffic_classifier.py
