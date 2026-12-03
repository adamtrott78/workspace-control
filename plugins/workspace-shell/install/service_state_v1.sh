#!/usr/bin/env bash
# Shared state-preservation helpers for Workspace Shell service upgrades.
# Caller is expected to run with set -euo pipefail and to provide sudo.

declare -Ag WORKSPACE_SHELL_SERVICE_PREEXISTING=()
declare -Ag WORKSPACE_SHELL_SERVICE_WAS_ACTIVE=()
declare -Ag WORKSPACE_SHELL_SERVICE_WAS_ENABLED=()

workspace_shell_systemctl() {
  sudo systemctl "$@"
}

workspace_shell_capture_service_state() {
  local svc load_state
  for svc in "$@"; do
    load_state="$(workspace_shell_systemctl show -p LoadState --value "$svc" 2>/dev/null || true)"
    if [[ -n "$load_state" && "$load_state" != "not-found" ]]; then
      WORKSPACE_SHELL_SERVICE_PREEXISTING["$svc"]=1
      if workspace_shell_systemctl is-active --quiet "$svc"; then
        WORKSPACE_SHELL_SERVICE_WAS_ACTIVE["$svc"]=1
      else
        WORKSPACE_SHELL_SERVICE_WAS_ACTIVE["$svc"]=0
      fi
      if workspace_shell_systemctl is-enabled --quiet "$svc" >/dev/null 2>&1; then
        WORKSPACE_SHELL_SERVICE_WAS_ENABLED["$svc"]=1
      else
        WORKSPACE_SHELL_SERVICE_WAS_ENABLED["$svc"]=0
      fi
    else
      WORKSPACE_SHELL_SERVICE_PREEXISTING["$svc"]=0
      WORKSPACE_SHELL_SERVICE_WAS_ACTIVE["$svc"]=0
      WORKSPACE_SHELL_SERVICE_WAS_ENABLED["$svc"]=0
    fi
  done
}

workspace_shell_stop_preexisting_services() {
  local svc
  for svc in "$@"; do
    if [[ "${WORKSPACE_SHELL_SERVICE_PREEXISTING[$svc]:-0}" == "1" ]]; then
      workspace_shell_systemctl stop "$svc"
    fi
  done
}

workspace_shell_restore_service_state() {
  local svc rc=0
  for svc in "$@"; do
    [[ "${WORKSPACE_SHELL_SERVICE_PREEXISTING[$svc]:-0}" == "1" ]] || continue

    if [[ "${WORKSPACE_SHELL_SERVICE_WAS_ENABLED[$svc]:-0}" == "1" ]]; then
      workspace_shell_systemctl enable "$svc" >/dev/null 2>&1 || rc=1
    else
      workspace_shell_systemctl disable "$svc" >/dev/null 2>&1 || rc=1
    fi

    if [[ "${WORKSPACE_SHELL_SERVICE_WAS_ACTIVE[$svc]:-0}" == "1" ]]; then
      workspace_shell_systemctl start "$svc" || rc=1
    else
      workspace_shell_systemctl stop "$svc" || rc=1
    fi
  done
  return "$rc"
}
