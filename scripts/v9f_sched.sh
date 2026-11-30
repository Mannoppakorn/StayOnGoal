#!/usr/bin/env bash
# v9f scheduler (owner's rule 2026-11-20): our GPU work is DOWN from minute :54 to :05 of every hour
# (an important service runs :55-:05). Pause = stop the runner, then the 27B + System 1 (pidfile + cmdline/cwd check).
# Resume = start servers again, then the runner (finished conversations are skipped; a killed one restarts from zero).
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
LOG=logs/v9f_sched.log
say(){ echo "$(date '+%F %T') $*" >> $LOG; }
ours(){ local pid=$1; [ -n "$pid" ] && [ -d /proc/$pid ] && { grep -qa "$P" /proc/$pid/cmdline 2>/dev/null || [ "$(readlink /proc/$pid/cwd)" = "$P" ]; }; }
stop_group(){ # $1 = pid of a session leader we started with setsid
  local pid=$1; ours $pid || return 0
  local pg=$(ps -o pgid= -p $pid | tr -d ' ')
  if [ "$pg" = "$pid" ]; then kill -TERM -- -$pg; else kill -TERM $pid; fi
  for i in $(seq 1 40); do [ -d /proc/$pid ] || return 0; sleep 1; done
  if [ "$pg" = "$pid" ]; then kill -KILL -- -$pg; else kill -KILL $pid; fi
}
runner_pids(){ for p in $(pgrep -f "scripts/run_v9.py --v9"); do [ "$(readlink /proc/$p/cwd)" = "$P" ] && echo $p; done; }
runner_up(){ [ -n "$(runner_pids)" ]; }
pause(){
  say "PAUSE begin"
  [ -f run/v9f.pid ] && stop_group $(cat run/v9f.pid)
  for p in $(runner_pids); do sid=$(ps -o sid= -p $p | tr -d ' '); stop_group $sid; stop_group $p; done
  # a file killed mid-write would be skipped as done -> remove unreadable ones
  for f in $(find results/v9/runs -path '*turn*/*.json'); do python3 -c "import json,sys;json.load(open(sys.argv[1]))" $f 2>/dev/null || { rm -f $f; say "removed partial $f"; }; done
  [ -f run/vllm.pid ] && stop_group $(cat run/vllm.pid)
  [ -f run/system1.pid ] && stop_group $(cat run/system1.pid)
  sleep 3; say "PAUSE done; VRAM $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
}
resume(){
  if [ -f run/vllm.pid ] && ours $(cat run/vllm.pid) && [ -f run/system1.pid ] && ours $(cat run/system1.pid); then
    say "RESUME: servers already up, start runner only"
  else
  free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  if [ "$free" -lt 63000 ]; then say "wait: only ${free} MiB free"; return; fi
  say "RESUME begin (free ${free} MiB)"
  PRECISION=bf16 GPU_UTIL=0.72 bash scripts/start_servers.sh >> logs/v9f_servers.log 2>&1
  fi
  m=$((10#$(date +%M))); if [ $m -ge 54 ] || [ $m -lt 5 ]; then say "window reached while starting"; pause; return; fi
  setsid bash -c 'echo $$ > run/v9f.pid; exec bash scripts/run_v9f.sh' >> logs/v9f.log 2>&1 < /dev/null &
  sleep 5; say "RESUME done; runner $(cat run/v9f.pid)"
}
echo $$ > run/v9f_sched.pid; say "scheduler start pid $$"
while true; do
  if grep -q ALL-DONE logs/v9f.log; then
    say "ALL-DONE seen"; pause
    tar czf out/v9f.tgz results/v9/summary.md results/v9/metrics.jsonl results/v9/runs/*/bturn results/v9/runs/*/cturn2 results/v9/runs/*/cturn3 logs/v9f.log logs/v9f_sched.log
    say "SCHED-DONE (out/v9f.tgz)"; exit 0
  fi
  m=$((10#$(date +%M)))
  if [ $m -ge 54 ] || [ $m -lt 5 ]; then
    if runner_up || { [ -f run/vllm.pid ] && ours $(cat run/vllm.pid); }; then pause; fi
  else
    if runner_up; then  # owner waived the 4 GB rule for this run (2026-11-21); stop only below 1 GB (OOM risk for others)
      fr=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
      if [ "$fr" -lt 1024 ]; then say "LOW VRAM ${fr} MiB free -> pause, stop scheduler"; pause; exit 1; fi
    else
      resume
    fi
  fi
  sleep 15
done
