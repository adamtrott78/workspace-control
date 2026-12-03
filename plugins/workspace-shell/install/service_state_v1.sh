#!/usr/bin/env bash
# Shared state-preservation helpers for Workspace Shell service upgrades.
# Caller is expected to run with set -euo pipefail and to provide sudo.

declare -Ag WORKSPACE_SHELL_SERVICE_PREEXISTING=()
declare -Ag WORKSPACE_SHELL_SERVICE_WAS_ACTIVE=()
declare -Ag WORKSPACE_SHELL_SERVICE_WAS_ENABLED=()

workspace_shell_systemctl() {
  sudo systemctl "$@"
}

workspace_shell_query_property() {
  local svc="$1"
  local property="$2"
  local value rc
  value="$(workspace_shell_systemctl show -p "$property" --value "$svc" 2>&1)" || {
    rc=$?
    printf 'ERROR: systemctl show %s failed for %s (rc=%s): %s\n' "$property" "$svc" "$rc" "$value" >&2
    return "$rc"
  }
  if [[ -z "$value" ]]; then
    printf 'ERROR: systemctl show %s returned an empty value for %s\n' "$property" "$svc" >&2
    return 1
  fi
  printf '%s\n' "$value"
}

workspace_shell_capture_service_state() {
  local svc load_state active_state unit_file_state
  for svc in "$@"; do
    load_state="$(workspace_shell_query_property "$svc" LoadState)" || return $?
    case "$load_state" in
      not-found)
        WORKSPACE_SHELL_SERVICE_PREEXISTING["$svc"]=0
        WORKSPACE_SHELL_SERVICE_WAS_ACTIVE["$svc"]=0
        WORKSPACE_SHELL_SERVICE_WAS_ENABLED["$svc"]=0
        continue
        ;;
      loaded)
        WORKSPACE_SHELL_SERVICE_PREEXISTING["$svc"]=1
        ;;
      *)
        printf 'ERROR: unsupported LoadState=%s for %s; refusing upgrade\n' "$load_state" "$svc" >&2
        return 1
        ;;
    esac

    active_state="$(workspace_shell_query_property "$svc" ActiveState)" || return $?
    case "$active_state" in
      active) WORKSPACE_SHELL_SERVICE_WAS_ACTIVE["$svc"]=1 ;;
      inactive) WORKSPACE_SHELL_SERVICE_WAS_ACTIVE["$svc"]=0 ;;
      *)
        printf 'ERROR: unsupported ActiveState=%s for %s; refusing upgrade\n' "$active_state" "$svc" >&2
        return 1
        ;;
    esac

    unit_file_state="$(workspace_shell_query_property "$svc" UnitFileState)" || return $?
    case "$unit_file_state" in
      enabled) WORKSPACE_SHELL_SERVICE_WAS_ENABLED["$svc"]=1 ;;
      disabled) WORKSPACE_SHELL_SERVICE_WAS_ENABLED["$svc"]=0 ;;
      *)
        printf 'ERROR: unsupported UnitFileState=%s for %s; refusing upgrade\n' "$unit_file_state" "$svc" >&2
        return 1
        ;;
    esac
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

# Rollback may need to quiesce a unit introduced during the failed upgrade, so
# query the current service manager rather than only the pre-upgrade snapshot.
workspace_shell_stop_existing_services_now() {
  local svc load_state rc=0
  for svc in "$@"; do
    if ! load_state="$(workspace_shell_query_property "$svc" LoadState)"; then
      printf 'ERROR: rollback could not discover current state for %s\n' "$svc" >&2
      rc=1
      continue
    fi
    case "$load_state" in
      not-found) ;;
      loaded)
        if ! workspace_shell_systemctl stop "$svc"; then
          printf 'ERROR: rollback failed to stop %s\n' "$svc" >&2
          rc=1
        fi
        ;;
      *)
        printf 'ERROR: rollback saw unsupported LoadState=%s for %s\n' "$load_state" "$svc" >&2
        rc=1
        ;;
    esac
  done
  return "$rc"
}

workspace_shell_restore_service_state() {
  local svc rc=0
  for svc in "$@"; do
    [[ "${WORKSPACE_SHELL_SERVICE_PREEXISTING[$svc]:-0}" == "1" ]] || continue

    if [[ "${WORKSPACE_SHELL_SERVICE_WAS_ENABLED[$svc]:-0}" == "1" ]]; then
      if ! workspace_shell_systemctl enable "$svc" >/dev/null; then
        printf 'ERROR: rollback failed to enable %s\n' "$svc" >&2
        rc=1
      fi
    else
      if ! workspace_shell_systemctl disable "$svc" >/dev/null; then
        printf 'ERROR: rollback failed to disable %s\n' "$svc" >&2
        rc=1
      fi
    fi

    if [[ "${WORKSPACE_SHELL_SERVICE_WAS_ACTIVE[$svc]:-0}" == "1" ]]; then
      if ! workspace_shell_systemctl start "$svc"; then
        printf 'ERROR: rollback failed to start %s\n' "$svc" >&2
        rc=1
      fi
    else
      if ! workspace_shell_systemctl stop "$svc"; then
        printf 'ERROR: rollback failed to restore inactive state for %s\n' "$svc" >&2
        rc=1
      fi
    fi
  done
  return "$rc"
}
