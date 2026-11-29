#!/usr/bin/env python3
"""No-inference zero-tool request probe for pinned Workspace Control Codex.

This helper is stdlib-only. It launches the exact checksum-pinned Codex CLI
against a loopback fake Responses endpoint, captures the outbound request before
any model can answer, and requires an exact empty model-visible tool list. It
never copies or uses ChatGPT credentials.
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
from types import ModuleType
from typing import Any, Mapping


class ProbeError(RuntimeError):
    pass


PROBE_PROVIDER = "zero_tool_probe"
PROBE_PROMPT = (
    "ZERO_TOOL_PROBE. Do not inspect files, run commands, browse, call tools, "
    "or modify state. Return only the requested structured response."
)


def _child_environment(
    environment: Mapping[str, str],
    *,
    probe_home: Path,
) -> dict[str, str]:
    child = dict(environment)
    for key in (
        "OPENAI_API_KEY",
        "CODEX_ACCESS_TOKEN",
        "CODEX_API_KEY",
        "PYTHONPATH",
        "PYTHONHOME",
    ):
        child.pop(key, None)
    child["CODEX_HOME"] = str(probe_home)
    child["RUST_LOG"] = "warn,codex_=trace"
    child["NO_PROXY"] = "127.0.0.1,localhost"
    child["no_proxy"] = "127.0.0.1,localhost"
    return child


def _load_trusted_helper(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "workspace_control_trusted_calibration_helper",
        path,
    )
    if spec is None or spec.loader is None:
        raise ProbeError("trusted_helper_import_spec_unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    if not isinstance(getattr(module, "CALIBRATION_MODEL", None), str):
        raise ProbeError("trusted_helper_model_missing")
    if not callable(getattr(module, "_tool_free_model_catalog", None)):
        raise ProbeError("trusted_helper_model_catalog_missing")
    return module


def _prepare_probe_home(*, trusted_codex_home: Path, temp_root: Path) -> Path:
    trusted_config = trusted_codex_home / "config.toml"
    if not trusted_config.is_file() or trusted_config.is_symlink():
        raise ProbeError("trusted_codex_config_invalid")
    probe_home = Path(
        tempfile.mkdtemp(prefix="codex-zero-tool-home.", dir=temp_root)
    )
    config_lines = [
        line
        for line in trusted_config.read_text(encoding="utf-8").splitlines()
        if not line.startswith("forced_login_method")
        and not line.startswith("cli_auth_credentials_store")
        and not line.startswith("default_permissions")
    ]
    probe_config = [
        'default_permissions = "zero-tool-probe"',
        *config_lines,
        "",
        "[permissions.zero-tool-probe]",
        'extends = ":read-only"',
        "",
        "[permissions.zero-tool-probe.network]",
        "enabled = true",
        'mode = "full"',
        "allow_local_binding = true",
        "",
        "[permissions.zero-tool-probe.network.domains]",
        '"localhost" = "allow"',
        '"127.0.0.1" = "allow"',
    ]
    (probe_home / "config.toml").write_text(
        "\n".join(probe_config) + "\n",
        encoding="utf-8",
    )
    os.chmod(probe_home, 0o700)
    os.chmod(probe_home / "config.toml", 0o600)
    if (probe_home / "auth.json").exists():
        raise ProbeError("probe_home_must_not_contain_auth")
    return probe_home


def _write_model_catalog(
    *,
    helper: ModuleType,
    temp_root: Path,
) -> Path:
    path = temp_root / "codex-zero-tool.models.json"
    catalog = helper._tool_free_model_catalog()
    path.write_text(json.dumps(catalog, sort_keys=True), encoding="utf-8")
    return path


def _output_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["result_kind", "summary", "evidence_refs"],
        "properties": {
            "result_kind": {"type": "string", "enum": ["RESULT"]},
            "summary": {"type": "string", "enum": ["CALIBRATION_OK"]},
            "evidence_refs": {
                "type": "array",
                "maxItems": 0,
                "items": {"type": "string"},
            },
        },
    }


def _write_output_schema(*, temp_root: Path) -> Path:
    path = temp_root / "codex-zero-tool.schema.json"
    path.write_text(json.dumps(_output_schema(), sort_keys=True), encoding="utf-8")
    return path


def _build_exec_command(
    *,
    codex_bin: str,
    model: str,
    model_catalog: Path,
    output_schema: Path,
    port: int,
) -> list[str]:
    provider = (
        'model_providers.zero_tool_probe={ name = "zero-tool-probe", '
        f'base_url = "http://127.0.0.1:{port}/v1", '
        'wire_api = "responses", requires_openai_auth = false, '
        'request_max_retries = 0, stream_max_retries = 0, '
        'supports_websockets = false }'
    )
    return [
        codex_bin,
        "exec",
        "--json",
        "--ephemeral",
        "--model",
        model,
        "--config",
        "model_reasoning_effort=low",
        "--config",
        f'model_provider={json.dumps(PROBE_PROVIDER)}',
        "--config",
        f"model_catalog_json={json.dumps(str(model_catalog))}",
        "--config",
        provider,
        "--output-schema",
        str(output_schema),
        "-",
    ]


def _validate_observed_request(
    observed: Mapping[str, Any],
    *,
    model: str,
) -> None:
    if "capture_error" in observed:
        raise ProbeError("request_capture_failed")
    if observed.get("path") != "/v1/responses":
        raise ProbeError("unexpected_request_path")
    if observed.get("authorization_header_present") is not False:
        raise ProbeError("authorization_header_present")
    body = observed.get("body")
    if not isinstance(body, Mapping):
        raise ProbeError("request_body_missing")
    if body.get("model") != model:
        raise ProbeError("request_model_mismatch")
    if body.get("tools") != []:
        raise ProbeError("model_visible_tools_present")


def _sanitize_startup_diagnostic(raw: str, *, limit: int = 4096) -> str:
    text = raw[-limit:]
    patterns = (
        (r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s]+", r"\1<REDACTED>"),
        (r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+", r"\1<REDACTED>"),
        (r"(?i)(access[_-]?token\s*[:=]\s*)[^\s,;]+", r"\1<REDACTED>"),
        (r"(?i)(refresh[_-]?token\s*[:=]\s*)[^\s,;]+", r"\1<REDACTED>"),
        (r"\bsk-[A-Za-z0-9_-]{8,}\b", "<REDACTED>"),
    )
    for pattern, replacement in patterns:
        text = re.sub(pattern, replacement, text)
    return text.replace("\r", "\\r").replace("\n", "\\n")


def _stderr_reader(
    proc: subprocess.Popen[str],
    chunks: list[str],
    *,
    limit: int = 32768,
) -> None:
    assert proc.stderr is not None
    total = 0
    for line in proc.stderr:
        chunks.append(line)
        total += len(line)
        while chunks and total > limit:
            removed = chunks.pop(0)
            total -= len(removed)


def run_probe(
    *,
    helper_path: Path,
    codex_bin: str,
    trusted_codex_home: Path,
    temp_root: Path,
    environment: Mapping[str, str],
) -> None:
    helper = _load_trusted_helper(helper_path)
    model = helper.CALIBRATION_MODEL
    model_catalog = _write_model_catalog(helper=helper, temp_root=temp_root)
    output_schema = _write_output_schema(temp_root=temp_root)
    probe_home = _prepare_probe_home(
        trusted_codex_home=trusted_codex_home,
        temp_root=temp_root,
    )
    work = Path(tempfile.mkdtemp(prefix="codex-zero-tool-work.", dir=temp_root))
    subprocess.run(
        ["git", "init", "-q", str(work)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    captured: queue.Queue[dict[str, Any]] = queue.Queue()

    class CaptureHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                body = json.loads(raw)
                if not isinstance(body, dict):
                    raise ValueError("request body must be object")
                captured.put(
                    {
                        "path": self.path,
                        "authorization_header_present": (
                            self.headers.get("Authorization") is not None
                        ),
                        "body": body,
                    }
                )
            except Exception as exc:
                captured.put({"capture_error": type(exc).__name__})
            response = b'{"error":{"message":"zero-tool-probe-stop"}}'
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

    server = ThreadingHTTPServer(("127.0.0.1", 0), CaptureHandler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    port = int(server.server_address[1])

    command = _build_exec_command(
        codex_bin=codex_bin,
        model=model,
        model_catalog=model_catalog,
        output_schema=output_schema,
        port=port,
    )
    proc = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        bufsize=1,
        env=_child_environment(environment, probe_home=probe_home),
        cwd=work,
        shell=False,
    )
    if proc.stdin is None or proc.stderr is None:
        raise ProbeError("codex_exec_stdio_unavailable")

    stderr_chunks: list[str] = []
    stderr_thread = threading.Thread(
        target=_stderr_reader,
        args=(proc, stderr_chunks),
        daemon=True,
    )
    stderr_thread.start()

    try:
        proc.stdin.write(PROBE_PROMPT + "\n")
        proc.stdin.flush()
        proc.stdin.close()
        try:
            observed = captured.get(timeout=10.0)
        except queue.Empty as exc:
            if proc.poll() is None:
                time.sleep(0.05)
            else:
                stderr_thread.join(timeout=0.2)
            diagnostic = _sanitize_startup_diagnostic("".join(stderr_chunks))
            raise ProbeError(
                "no_model_request_captured:"
                f"codex_exec_rc={proc.poll()}:stderr={diagnostic or '<empty>'}"
            ) from exc
        _validate_observed_request(observed, model=model)
        time.sleep(0.2)
        if not captured.empty():
            raise ProbeError("multiple_model_requests_observed")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=1.0)
        stderr_thread.join(timeout=0.2)
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=1.0)


def _self_test() -> int:
    print("WORKSPACE_CONTROL_CODEX_ZERO_TOOL_PROBE_SELF_TEST=PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--helper")
    args = parser.parse_args()
    if args.self_test:
        return _self_test()
    if not args.helper:
        raise ProbeError("trusted_helper_argument_required")
    if any(
        key in os.environ
        for key in ("OPENAI_API_KEY", "CODEX_ACCESS_TOKEN", "CODEX_API_KEY")
    ):
        raise ProbeError("credential_environment_must_be_absent")
    run_probe(
        helper_path=Path(args.helper),
        codex_bin=os.environ["CODEX_BIN"],
        trusted_codex_home=Path(os.environ["CODEX_HOME"]),
        temp_root=Path(os.environ["RUNNER_TEMP"]),
        environment=os.environ,
    )
    print("WORKSPACE_CONTROL_CODEX_ZERO_TOOL_PROBE=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
