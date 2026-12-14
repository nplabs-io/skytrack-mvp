# SkyTrack MVP: a simulated drone that follows a walking person

> **Simulation only.** Everything here runs in ArduPilot SITL + Gazebo Harmonic on one laptop (RTX 4070). There are no real flights yet.

![Drone camera with YOLO11n detection (left) and Gazebo view (right)](docs/img/tracking_frame.jpg)

A camera frame goes in and a velocity command comes out, 30 times a second:

```
camera frame → YOLO11n (person) → P controller → yaw rate + forward speed → ArduPilot (GUIDED, MAVLink)
```

Plain Python with pymavlink, no ROS. Video and a short write-up are in the [X thread](https://x.com/aksekili_ai/status/2132444745972806098).

## Results (simulation)

| What | Result | Source |
|---|---|---|
| Continuous tracking, 90 s run | 89.8 s, 0 losses | ch5-004 |
| Target box center within ±0.2 of the half-frame from image center (both axes), share of all frames | 89.0 % | ch5-004 |
| Altitude hold (target 6 m) | 5.99–6.08 m | ch5-004 |
| Pipeline latency, frame in → command out | 13 ms p50, 15 ms p95 | 12 runs, e.g. ch6-010 |
| End-to-end, frame arrival → drone starts turning (step test) | 90 ms median (9 valid repeats, 88–115 ms) | ch6-004 |
| Target hidden (camera tilted to the sky) | stops after ~1 s, hovers, resumes when the person is back; 0.97 m drift before stopping | ch5-006 |
| GPS glitch 5 m / 20 m | tracking unaffected (the loop steers by image, not GPS position) | ch6-014, ch6-015 |
| Constant side force 3 N / 8 N on the airframe (Gazebo ApplyLinkWrench) | drone drifts, person stays centered, 0 losses | ch6-016, ch6-017 |
| Person at 2 m/s instead of 1 m/s | 60 s, 0 losses, 3 runs | ch6-011…013 |
| Car as target (off-the-shelf COCO YOLO) | **fails**: detection 10–14 %, often labelled "airplane" | ch6-018 |

![Pipeline latency histogram](docs/img/latency_hist.png)

Run IDs refer to [`experiments/EXPERIMENTS.csv`](experiments/EXPERIMENTS.csv). Decisions and known issues are in [`docs/DECISIONS.md`](docs/DECISIONS.md) and [`docs/ISSUES.md`](docs/ISSUES.md). The docs are in Turkish; this README is the English summary.

## Three things that went wrong (and what fixed them)

**Small targets.** From 8 m a person is about 25–30 px tall. Person found in 28 % of frames at the default input size. Input 640 → 1280 gave 67 %, a lower confidence threshold (0.15) gave 77 %, and an altitude × camera-tilt sweep picked 6 m / −30°: 91 % in two separate sweeps (ch4-003…006, ch4-012). Bigger input before bigger model.

**Tracking always died at second 26.** The walker's lap takes 26 s. At the corners YOLO misses 5–18 consecutive frames (≤ 0.6 s), and a 15-frame "lost" threshold ended the run every lap. A 30-frame (1 s) threshold took it from 25.8 s to 89.8 s (D-015). During a gap the controller keeps the last command and now decays it by 0.9 per frame; the 0.97 m drift above was measured before that decay was added and has not been re-measured yet.

**The first latency number was wrong.** The step test first gave 195–230 ms, stuck to a 250 ms grid. MAVProxy was pulling ATTITUDE back to 4 Hz. Re-requesting 50 Hz in every phase and discarding repeats below 40 Hz gave 90 ms (ISSUE-006, D-018).

![Car labelled "airplane 0.86" by off-the-shelf YOLO](docs/img/car_airplane.jpg)

## Layout

```
src/        camera.py, detector.py, controller.py, mav.py, metrics.py, main.py (closed loop)
tools/      step_test.py, fault.py (GPS / force injection), analyze_metrics.py, car_mover.py, snap.py
scripts/    run_sim.sh, stop_sim.sh, run_batch.sh, sweeps and small bring-up tests
worlds/     track_world.sdf (walker on a runway), fast and car variants
tests/      test_controller.py (sign, saturation, deadband, short gap, loss → hover)
config/     params.yaml (chosen values, for the record)
```

## Running it

Tested on Ubuntu with Gazebo Harmonic, ArduPilot SITL (ArduCopter, `gazebo-iris` + gimbal) and the `ardupilot_gazebo` plugin. The scripts still contain absolute paths from my machine (`/data/robotics/...`, a venv path), so adjust `scripts/env.sh`, `scripts/run_sim.sh` and the `sys.path` lines first.

```bash
source scripts/env.sh
bash scripts/run_sim.sh              # Gazebo + SITL
python src/main.py 90 1              # 90 s, yaw + forward speed
python src/main.py 60 1 0.8 1.5 0 20 # target-loss test at t = 20 s
python tests/test_controller.py
```

Model weights (`yolo11n.pt`) are not in the repo; Ultralytics downloads them on first use.

## Next

Re-run the loss test with command decay, then a companion computer in the loop, a Kalman filter for target prediction, and training on aerial data. Long-term goal: a search-and-rescue drone that finds small people from the air.

## Credits

- Gimbal model in `models/gimbal_small_3d` by Rhys Mainwaring (from the [ardupilot_gazebo](https://github.com/ArduPilot/ardupilot_gazebo) project, LGPL-3.0), based on the MotorPixie 3D gimbal mesh on Thingiverse (thing 391130). See its `model.config`.
- Built on ArduPilot, Gazebo, pymavlink and Ultralytics YOLO11.

## License

MIT, see [LICENSE](LICENSE). The gimbal model in `models/gimbal_small_3d` keeps its original LGPL-3.0 license (from ardupilot_gazebo).
