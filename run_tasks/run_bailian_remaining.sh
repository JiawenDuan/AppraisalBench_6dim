#!/usr/bin/env bash
# Deprecated: use run_qubrid_remaining.sh (eval now defaults to Qubrid).
exec bash "$(cd "$(dirname "$0")" && pwd)/run_qubrid_remaining.sh" "$@"
