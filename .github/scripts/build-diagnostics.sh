#!/usr/bin/env bash
set -euo pipefail

log_dir="$RUNNER_TEMP/aera-logs"
mkdir -p "$log_dir"

sample() {
    local pressure
    printf '\n=== %s ===\n' "$(date -u +%FT%TZ)"
    free -h
    df -h "$RUNNER_TEMP"
    df -i "$RUNNER_TEMP"
    uptime
    for pressure in cpu memory io; do
        if [[ -r /proc/pressure/$pressure ]]; then
            printf '%s pressure:\n' "$pressure"
            cat "/proc/pressure/$pressure"
        fi
    done
    ps -eo pid,ppid,%cpu,%mem,rss,stat,comm --sort=-rss | sed -n '1,12p'
}

case "${1:-}" in
    sample)
        sample
        ;;
    monitor)
        # Stop promptly even if the parent exits during sleep.
        sleeper=
        trap 'if [[ -n $sleeper ]]; then kill "$sleeper" 2>/dev/null || :; fi; exit 0' TERM INT
        while :; do
            sample 2>&1 | tee -a "$log_dir/resources.log"
            sleep 30 &
            sleeper=$!
            wait "$sleeper"
            sleeper=
        done
        ;;
    collect)
        {
            printf 'commit=%s\nrun_id=%s\nattempt=%s\n' "$GITHUB_SHA" "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT"
            uname -a
            nproc
            sample
            printf '\n=== Kernel warnings / OOM evidence ===\n'
            sudo -n dmesg --level=emerg,alert,crit,err,warn --time-format iso || true
        } > "$log_dir/runner.log" 2>&1

        # Do not archive sources, output images, or build intermediates.
        if [[ -n ${AERA_SRC:-} && -d $AERA_SRC/out ]]; then
            shopt -s nullglob
            for dir in out out/soong; do
                files=("$AERA_SRC/$dir/"*.log "$AERA_SRC/$dir/"*.log.gz
                       "$AERA_SRC/$dir/"*.trace.gz "$AERA_SRC/$dir/"*metrics*
                       "$AERA_SRC/$dir/"build_error "$AERA_SRC/$dir/".ninja_log)
                for file in "${files[@]}"; do
                    if [[ -f $file ]]; then
                        mkdir -p "$log_dir/$dir"
                        cp -- "$file" "$log_dir/$dir/" || true
                    fi
                done
            done
        fi
        ;;
    *)
        printf 'Usage: %s {sample|monitor|collect}\n' "$0" >&2
        exit 2
        ;;
esac
