#!/usr/bin/env bash
# run_batch.sh - Ayni senaryoda N kosu (varsayilan 3 x 60 sn), sonra hepsini analiz eder (Ch6).
# Simulasyon acik ve drone yerde olmali. Kullanim: bash scripts/run_batch.sh <senaryo> [n=3] [sure=60]
#   ornek: bash scripts/run_batch.sh normal      | bash scripts/run_batch.sh gui0 | bash scripts/run_batch.sh hizli
set -e
cd /data/robotics/mvp
source /home/users7/venv-ardupilot/bin/activate
SEN=${1:?senaryo adi ver (normal / gui0 / hizli ...)}
N=${2:-3}
SURE=${3:-60}
for i in $(seq "$N"); do
  echo "=============== $SEN kosu $i / $N ==============="
  python src/main.py "$SURE" 1 0.8 1.5 0 0 "$SEN"
  sleep 5
done
python tools/analyze_metrics.py $(ls -t logs/track_*_"$SEN".csv | head -n "$N" | sort)
echo "BITTI: $SEN x $N. Ozet tablo: reports/ozet.csv"
