#!/usr/bin/env bash
# run_sim.sh - Gazebo (track_world) + SITL (gimbal) ayri pencerelerde acar.
# Kullanim: bash scripts/run_sim.sh      Kapatma: bash scripts/stop_sim.sh
MVP=/data/robotics/mvp
if pgrep -f "gz sim" >/dev/null || pgrep -f arducopter >/dev/null; then
  echo "UYARI: Gazebo veya SITL zaten acik. Once: bash scripts/stop_sim.sh"
  exit 1
fi
gnome-terminal --title="GAZEBO" -- bash -ic "cd $MVP && gz sim -v4 -r worlds/track_world.sdf; exec bash"
echo "Gazebo aciliyor, 15 sn bekleniyor..."
sleep 15
gnome-terminal --title="SITL" -- bash -ic "source /home/users7/venv-ardupilot/bin/activate && cd $MVP/logs/sitl && sim_vehicle.py -v ArduCopter -f gazebo-iris --model JSON --map --console --out udp:127.0.0.1:14560 --add-param-file=/data/robotics/ardupilot_gazebo/config/gazebo-iris-gimbal.parm; exec bash"
echo "SITL aciliyor. Konsolda 'pre-arm good' gorunce Python scriptlerini calistir:"
echo "  source /home/users7/venv-ardupilot/bin/activate && cd $MVP"
