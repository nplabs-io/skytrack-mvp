#!/usr/bin/env bash
# stop_sim.sh - Once SITL (sim_vehicle + mavproxy + arducopter), sonra Gazebo'yu kapatir (ISSUE-001 sirasi).
# Drone yerde olmali. 10 sn icinde kapanmayan surec zorla (-9) kapatilir.
DESEN="sim_vehicle|mavproxy|arducopter"
pkill -f "$DESEN"
for i in $(seq 10); do pgrep -f "$DESEN" >/dev/null || break; sleep 1; done
pkill -9 -f "$DESEN" 2>/dev/null
sleep 1
pkill -f "gz sim"
for i in $(seq 10); do pgrep -f "gz sim" >/dev/null || break; sleep 1; done
pkill -9 -f "gz sim" 2>/dev/null
if pgrep -af "gz sim|$DESEN"; then echo "UYARI: yukaridaki surecler hala acik"; else echo "SITL ve Gazebo kapatildi."; fi
