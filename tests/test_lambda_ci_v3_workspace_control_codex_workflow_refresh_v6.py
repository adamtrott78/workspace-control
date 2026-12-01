from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import lambda_ci_policy_compiler as compiler  # noqa: E402
import lambda_ci_v3_reconciler as reconciler  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "codex_workflow_refresh_v6",
    SCRIPTS / "lambda_ci_v3_workspace_control_codex_workflow_refresh_v6.py",
)
refresh = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules["codex_workflow_refresh_v6"] = refresh
spec.loader.exec_module(refresh)

HELPER = (
    SCRIPTS / "lambda_ci_v3_workspace_control_codex_workflow_refresh_v6.py"
).read_text(encoding="utf-8")
REC = (SCRIPTS / "lambda_ci_v3_reconciler.py").read_text(encoding="utf-8")


class WorkspaceControlCodexWorkflowRefreshV6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        compiled = compiler.compile_policy(ROOT)
        cls.current = compiled["controller_projections"][refresh.TARGET_CLASS]

    def predecessor_policy(self) -> dict:
        value = copy.deepcopy(self.current)
        by_route = {
            row["route_id"]: row
            for row in value["trusted_workflows"]
        }
        by_route["codex-bootstrap"]["blob_sha"] = refresh.OLD_BLOB
        by_route["control-validation"]["blob_sha"] = refresh.VALIDATION_OLD_BLOB
        value["controller_policy_sha256"] = refresh.policy_digest(value)
        return value

    def test_exact_v5_and_v6_workflow_lineage(self):
        self.assertEqual(
            refresh.OLD_BLOB,
            "561ac3909329a2d2e501ac7f629413d75605ba17",
        )
        self.assertEqual(
            refresh.NEW_BLOB,
            "62b6f8f5b100d6bcabe656feffd447a2917c61ce",
        )
        self.assertEqual(
            refresh.VALIDATION_OLD_BLOB,
            "ec04237b005491945fc06fe5afb051e12bcd425e",
        )
        self.assertEqual(
            refresh.VALIDATION_NEW_BLOB,
            refresh.VALIDATION_OLD_BLOB,
        )
        self.assertEqual(
            reconciler.WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_BLOB,
            refresh.OLD_BLOB,
        )
        self.assertEqual(
            reconciler.WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_BLOB,
            refresh.NEW_BLOB,
        )
        self.assertEqual(
            reconciler.WORKSPACE_CONTROL_CODEX_WORKFLOW_BLOB,
            refresh.NEW_BLOB,
        )

    def test_v6_refresh_changes_only_codex_workflow_and_policy_digest(self):
        before = self.predecessor_policy()
        after = refresh.build_refreshed_policy(before)
        before_routes = {
            row["route_id"]: row for row in before["trusted_workflows"]
        }
        after_routes = {
            row["route_id"]: row for row in after["trusted_workflows"]
        }
        self.assertEqual(
            before_routes["control-validation"]["blob_sha"],
            refresh.VALIDATION_OLD_BLOB,
        )
        self.assertEqual(
            after_routes["control-validation"]["blob_sha"],
            refresh.VALIDATION_OLD_BLOB,
        )
        self.assertEqual(
            before_routes["codex-bootstrap"]["blob_sha"],
            refresh.OLD_BLOB,
        )
        self.assertEqual(
            after_routes["codex-bootstrap"]["blob_sha"],
            refresh.NEW_BLOB,
        )
        changed = {
            key
            for key in set(before) | set(after)
            if before.get(key) != after.get(key)
        }
        self.assertEqual(
            changed,
            {"trusted_workflows", "controller_policy_sha256"},
        )

    def test_v6_receipt_is_separate_and_binds_v5_receipt(self):
        self.assertNotEqual(refresh.PRIOR_REFRESH_ACTIVE, refresh.REFRESH_ACTIVE)
        self.assertEqual(
            refresh.PRIOR_REFRESH_ACTIVE,
            reconciler.WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT,
        )
        self.assertEqual(
            refresh.REFRESH_ACTIVE,
            reconciler.WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT,
        )
        for marker in (
            "REFRESH_WORKSPACE_CONTROL_CODEX_WORKFLOW_V6",
            '"mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6"',
            '"previous_refresh_receipt_sha256": sha(prior_refresh_raw)',
            '"previous_validation_workflow_blob_sha": VALIDATION_OLD_BLOB',
            '"validation_workflow_blob_sha": VALIDATION_NEW_BLOB',
            "PRIOR_REFRESH_ACTIVE.read_bytes() != prior_refresh_raw",
        ):
            self.assertIn(marker, HELPER)

    def test_v6_final_quiescence_still_guards_first_managed_write(self):
        events: list[str] = []
        mutation_state = {"started": False}
        late = {"present": False}

        def stop(*_args):
            events.append("stop")

        def inactive():
            events.append("inactive")
            return {}

        def quiescence():
            events.append("quiescence")
            if late["present"]:
                raise refresh.RefreshError("late target work appeared")

        def predecessor(**_kwargs):
            events.append("predecessor")
            late["present"] = True

        with (
            mock.patch.object(refresh, "run_systemctl", side_effect=stop),
            mock.patch.object(
                refresh,
                "require_target_inactive",
                side_effect=inactive,
            ),
            mock.patch.object(
                refresh,
                "require_target_quiescent",
                side_effect=quiescence,
            ),
            mock.patch.object(
                refresh,
                "require_predecessor_unchanged",
                side_effect=predecessor,
            ),
            mock.patch.object(refresh, "atomic_file") as atomic_file,
        ):
            with self.assertRaisesRegex(
                refresh.RefreshError,
                "late target work appeared",
            ):
                refresh.stop_target_close_quiescence_and_write_first_policy(
                    root_policy_raw=b"root",
                    active_route_raw=b"route",
                    prior_refresh_raw=b"prior",
                    policy_raw=b"policy",
                    reconciler_raw=b"reconciler",
                    reconciler_override_raw=b"override",
                    others_before={},
                    refreshed_policy_raw=b"new-policy",
                    mutation_state=mutation_state,
                )

        self.assertEqual(
            events,
            ["stop", "inactive", "quiescence", "predecessor", "quiescence"],
        )
        self.assertFalse(mutation_state["started"])
        atomic_file.assert_not_called()

    def test_reconciler_layers_v6_over_v5(self):
        for marker in (
            "WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT",
            "def _workspace_control_codex_workflow_refresh_v6(",
            "workspace_codex_refresh_v6",
        ):
            self.assertIn(marker, REC)
        layer = REC.index("workspace_codex_refresh = (")
        v1_call = REC.index(
            "_workspace_control_codex_workflow_refresh(workspace_codex_route)",
            layer,
        )
        v2_call = REC.index(
            "_workspace_control_codex_workflow_refresh_v2(",
            layer,
        )
        v3_call = REC.index(
            "_workspace_control_codex_workflow_refresh_v3(",
            layer,
        )
        v4_call = REC.index(
            "_workspace_control_codex_workflow_refresh_v4(",
            layer,
        )
        v5_call = REC.index(
            "_workspace_control_codex_workflow_refresh_v5(",
            layer,
        )
        v6_call = REC.index(
            "_workspace_control_codex_workflow_refresh_v6(",
            layer,
        )
        effective = REC.index("workspace_codex_effective = (", layer)
        self.assertLess(v1_call, v2_call)
        self.assertLess(v2_call, v3_call)
        self.assertLess(v3_call, v4_call)
        self.assertLess(v4_call, v5_call)
        self.assertLess(v5_call, v6_call)
        self.assertLess(v6_call, effective)

    def test_v6_effective_state_uses_current_validation_workflow_blob(self):
        self.assertEqual(
            reconciler._workspace_control_codex_expected_validation_blob(
                {"mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3"}
            ),
            reconciler.WORKSPACE_CONTROL_VALIDATION_WORKFLOW_BLOB,
        )
        self.assertEqual(
            reconciler._workspace_control_codex_expected_validation_blob(
                {"mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6"}
            ),
            reconciler.WORKSPACE_CONTROL_VALIDATION_WORKFLOW_BLOB,
        )
        self.assertEqual(
            reconciler._workspace_control_codex_expected_validation_blob(
                {"mode": "V3_WORKSPACE_CONTROL_CODEX_BOOTSTRAP_ROUTE_OVERRIDE"}
            ),
            reconciler.WORKSPACE_CONTROL_VALIDATION_WORKFLOW_INITIAL_BLOB,
        )

    def test_v6_refresh_does_not_widen_root_capacity_gpu_or_validation_workflow(self):
        for forbidden in (
            'atomic_file(ROOT_POLICY',
            'atomic_json(ROOT_POLICY',
            "max_active_runners",
            "reserved_project_slots",
            "CUDA_VISIBLE_DEVICES",
            "NVIDIA_VISIBLE_DEVICES",
            "/dev/nvidia",
        ):
            self.assertNotIn(forbidden, HELPER)
        self.assertEqual(refresh.VALIDATION_OLD_BLOB, refresh.VALIDATION_NEW_BLOB)


if __name__ == "__main__":
    unittest.main()
