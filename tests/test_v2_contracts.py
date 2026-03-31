"""Formal regression tests for the documented v2 CLI contract."""

from __future__ import annotations

import importlib.util
import shutil
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
VERIFY_SCRIPT = REPO_ROOT / "v2" / "verify_compatibility.py"


def load_verify_module():
    """Load the verification helper as a module without requiring package setup."""
    spec = importlib.util.spec_from_file_location("verify_compatibility", VERIFY_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load verification script: {VERIFY_SCRIPT}")

    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(spec.name, module)
    spec.loader.exec_module(module)
    return module


class V2CliContractTests(unittest.TestCase):
    """Replay the documented compatibility scenarios through unittest."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the helper module once and create isolated workspaces lazily."""
        cls.verify_module = load_verify_module()
        cls.workspaces = {}

    @classmethod
    def tearDownClass(cls) -> None:
        """Remove all temporary workspaces created by the test suite."""
        for temp_root, _ in cls.workspaces.values():
            shutil.rmtree(temp_root, ignore_errors=True)

    def _run_workspace_cases(self, workspace_name: str) -> None:
        """Run the ordered case sequence for one logical workspace."""
        if workspace_name not in self.workspaces:
            self.workspaces[workspace_name] = self.verify_module.prepare_workspace(REPO_ROOT)

        _, copied_v2_dir = self.workspaces[workspace_name]
        workspace_cases = [
            case
            for case in self.verify_module.build_cases()
            if case.workspace == workspace_name
        ]

        for case in workspace_cases:
            with self.subTest(case=case.name):
                ok, message = self.verify_module.run_case(copied_v2_dir, case)
                self.assertTrue(ok, message)

    def test_legacy_contract_cases(self) -> None:
        """Ensure all v1 compatibility scenarios still pass in v2."""
        self._run_workspace_cases("legacy")

    def test_v2_feature_cases(self) -> None:
        """Ensure all documented v2-only scenarios continue to pass."""
        self._run_workspace_cases("v2")


if __name__ == "__main__":
    unittest.main()
