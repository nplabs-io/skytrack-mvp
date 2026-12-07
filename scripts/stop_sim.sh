#!/usr/bin/env bash
# stop_sim.sh - Once SITL, sonra Gazebo'yu kapatir (ISSUE-001 sirasi). Drone yerde olmali.
pkill -f arducopter; pkill -f mavproxy
sleep 2
pkill -f "gz sim"
echo "SITL ve Gazebo kapatildi."
