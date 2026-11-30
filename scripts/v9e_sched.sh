#!/usr/bin/env bash
# v9e scheduler (owner's rule 2026-11-20): our GPU work is DOWN from minute :54 to :05 of every hour
# (an important service runs :55-:05). Pause = stop the runner, then the 27B + System 1 (pidfile + cmdline/cwd check).
# Resume = start servers again, then the runner (finished conversations are skipped; a killed one restarts from zero).
cd "$(dirname "$0")/.."
source scripts/a100_env.sh
LOG=logs/v9e_sched.log
say(){ echo "$(date '+%F %T') $*" >> $LOG; }
ours(){ local pid=$1; [ -n "$pid" ] && [ -d /proc/$pid ] && { grep -qa "$P" /proc/$pid/cmdline 2>/dev/null || [ "$(readlink /proc/$pid/cwd)" = "$P" ]; }; }
stop_group(){ # $1 = pid of a session leader we started with setsid
  local pid=$1; ours $pid || return 0
  local pg=$(ps -o pgid= -p $pid | tr -d ' ')
  if [ "$pg" = "$pid" ]; then kill -TERM -- -$pg; else kill -TERM $pid; fi
  for i in $(seq 1 40); do [ -d /proc/$pid ] || return 0; sleep 1; done
  if [ "$pg" = "$pid" ]; then kill -KILL -- -$pg; else kill -KILL $pid; fi
}
runner_pids(){ for p in $(pgrep -f "scripts/run_v9.py --v9e"); do [ "$(readlink /proc/$p/cwd)" = "$P" ] && echo $p; done; }
runner_up(){ [ -n "$(runner_pids)" ]; }
pause(){
  say "PAUSE begin"
  [ -f run/v9e.pid ] && stop_group $(cat run/v9e.pid)
  for p in $(runner_pids); do sid=$(ps -o sid= -p $p | tr -d ' '); stop_group $sid; stop_group $p; done
  # a file killed mid-write would be skipped as done -> remove unreadable ones
  for f in $(find results/v9/runs -path '*turn*/*.json'); do python3 -c "import json,sys;json.load(open(sys.argv[1]))" $f 2>/dev/null || { rm -f $f; say "removed partial $f"; }; done
  [ -f run/vllm.pid ] && stop_group $(cat run/vllm.pid)
  [ -f run/system1.pid ] && stop_group $(cat run/system1.pid)
  sleep 3; say "PAUSE done; VRAM $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
}
resume(){
  free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  if [ "$free" -lt 66000 ]; then say "wait: only ${free} MiB free"; return; fi
  say "RESUME begin (free ${free} MiB)"
  PRECISION=bf16 GPU_UTIL=0.76 bash scripts/start_servers.sh >> logs/v9e_servers.log 2>&1
  m=$((10#$(date +%M))); if [ $m -ge 54 ] || [ $m -lt 5 ]; then say "window reached while starting"; pause; return; fi
  setsid bash -c 'echo $$ > run/v9e.pid; exec bash scripts/run_v9e.sh' >> logs/v9e.log 2>&1 < /dev/null &
  sleep 5; say "RESUME done; runner $(cat run/v9e.pid)"
}
say "scheduler start pid $$"
while true; do
  if grep -q ALL-DONE logs/v9e.log; then
    say "ALL-DONE seen"; pause
    tar czf out/v9e.tgz results/v9/summary.md results/v9/metrics.jsonl results/v9/runs/*/bturn results/v9/runs/*/cturn2 logs/v9e.log logs/v9e_sched.log
    say "SCHED-DONE (out/v9e.tgz)"; exit 0
  fi
  m=$((10#$(date +%M)))
  if [ $m -ge 54 ] || [ $m -lt 5 ]; then
    if runner_up || { [ -f run/vllm.pid ] && ours $(cat run/vllm.pid); }; then pause; fi
  else
    runner_up || resume
  fi
  sleep 15
done
