#!/usr/bin/env bash
# run_sim.sh - Gazebo + SITL (gimbal) ayri pencerelerde acar.
# Kullanim: bash scripts/run_sim.sh [dunya=track_world.sdf] [gui1|gui0]
#   ornek: bash scripts/run_sim.sh track_world_fast.sdf      (hizli yuruyen insan)
#          bash scripts/run_sim.sh track_world.sdf gui0        (Gazebo ekrani kapali, sadece sunucu)
# Kapatma: bash scripts/stop_sim.sh
MVP=/data/robotics/mvp
DUNYA=${1:-track_world.sdf}
GUI=${2:-gui1}
if pgrep -f "gz sim|sim_vehicle|mavproxy|arducopter" >/dev/null; then
  echo "UYARI: Gazebo veya SITL zaten acik. Once: bash scripts/stop_sim.sh"
  exit 1
fi
[ -f "$MVP/worlds/$DUNYA" ] || { echo "HATA: worlds/$DUNYA yok"; exit 1; }
SECENEK="-v4 -r"; [ "$GUI" = "gui0" ] && SECENEK="-s -v4 -r"
echo "Dunya: $DUNYA  GUI: $GUI"
gnome-terminal --title="GAZEBO" -- bash -ic "cd $MVP && gz sim $SECENEK worlds/$DUNYA; exec bash"
echo "Gazebo aciliyor, 15 sn bekleniyor..."
sleep 15
gnome-terminal --title="SITL" -- bash -ic "source /home/users7/venv-ardupilot/bin/activate && cd $MVP/logs/sitl && sim_vehicle.py -v ArduCopter -f gazebo-iris --model JSON --map --console --out udp:127.0.0.1:14560 --add-param-file=/data/robotics/ardupilot_gazebo/config/gazebo-iris-gimbal.parm; exec bash"
echo "SITL aciliyor. Konsolda 'pre-arm good' gorunce Python scriptlerini calistir:"
echo "  source /home/users7/venv-ardupilot/bin/activate && cd $MVP"
