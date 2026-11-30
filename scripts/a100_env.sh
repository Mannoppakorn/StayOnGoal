# A100 shared-server environment (sourced by setup/start/run scripts).
# Keeps every cache, model and port inside our own project folder.
P="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
case "$P" in "${STAYONGOAL_DIR:-$HOME/StayOnGoal}"*) ;; *) echo "refusing: P=$P is not our project folder" >&2; return 1 2>/dev/null || exit 1;; esac
export P
export HF_HOME=$P/hf-cache PIP_CACHE_DIR=$P/pip-cache TMPDIR=$P/tmp XDG_CACHE_HOME=$P/cache
export OMP_NUM_THREADS=16 MKL_NUM_THREADS=16
# FlashInfer JIT-compiles its sampling kernels with the system nvcc, which fails here -> use the PyTorch sampler.
export VLLM_USE_FLASHINFER_SAMPLER=0 FLASHINFER_WORKSPACE_BASE=$P/cache TRITON_CACHE_DIR=$P/cache/triton
export VLLM_CACHE_ROOT=$P/cache/vllm TORCHINDUCTOR_CACHE_DIR=$P/cache/inductor
export VLLM_PORT_OURS=18030 OLLAMA_PORT_OURS=18031
export OLLAMA_HOST=127.0.0.1:$OLLAMA_PORT_OURS OLLAMA_MODELS=$P/ollama-models
export S2_MODEL="${S2_MODEL:-iapp/openthai2.0-qwen3.8-27b}"
export S1_MODEL="${S1_MODEL:-iapp/openthai-systemone:0.8b}"
mkdir -p $P/run $P/tmp $P/cache $P/pip-cache $P/hf-cache $P/ollama-models $P/logs

# start our own ollama serve (never reuse / touch someone else's)
start_our_ollama() {
  if [ -f $P/run/ollama.pid ] && grep -qa "$P/ollama-bin" /proc/$(cat $P/run/ollama.pid)/cmdline 2>/dev/null \
     && curl -sf http://$OLLAMA_HOST/api/version >/dev/null; then return 0; fi
  # the child writes its own pid (setsid may fork, so $! is not the server pid)
  cd $P && setsid nohup bash -c 'echo $$ > "$P/run/ollama.pid"; exec nice -n 19 "$P/ollama-bin/bin/ollama" serve' \
    > logs/ollama.log 2>&1 < /dev/null &
  for i in $(seq 1 30); do curl -sf http://$OLLAMA_HOST/api/version >/dev/null && return 0; sleep 1; done
  echo "ollama did not start" >&2; return 1
}
