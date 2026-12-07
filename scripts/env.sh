#!/usr/bin/env bash
# Kullanım: source /data/robotics/mvp/scripts/env.sh

# NVIDIA ekran kartını kullan (PRIME offload)
export __NV_PRIME_RENDER_OFFLOAD=1
export __GLX_VENDOR_LIBRARY_NAME=nvidia

# Gazebo sürümü ve ArduPilot eklentisinin yeri
export GZ_VERSION=harmonic
export AP_GZ=/data/robotics/ardupilot_gazebo
export GZ_SIM_SYSTEM_PLUGIN_PATH=$AP_GZ/build:${GZ_SIM_SYSTEM_PLUGIN_PATH}
export GZ_SIM_RESOURCE_PATH=$AP_GZ/models:$AP_GZ/worlds:${GZ_SIM_RESOURCE_PATH}

# ArduPilot araçları (sim_vehicle.py) ve Python ortamı (MAVProxy)
export PATH=/data/robotics/ardupilot/Tools/autotest:$PATH
source ~/venv-ardupilot/bin/activate

echo "env.sh yüklendi: NVIDIA + Gazebo Harmonic + ArduPilot venv"
