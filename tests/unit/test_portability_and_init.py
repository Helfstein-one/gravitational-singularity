import os
import unittest
from unittest.mock import patch
from src.adapters.inbound.doctor_cli import build_init_bundle
from src.domain.paths import get_singularity_home, get_singularity_path


class TestPortabilityAndInit(unittest.TestCase):
    def test_singularity_home_respects_env_var(self):
        with patch.dict(os.environ, {"SINGULARITY_HOME": "/tmp/custom_singularity"}):
            self.assertEqual(get_singularity_home(), "/tmp/custom_singularity")
            self.assertEqual(
                get_singularity_path("cache", "epistemic.db"),
                "/tmp/custom_singularity/cache/epistemic.db",
            )

    def test_singularity_home_falls_back_to_xdg_when_legacy_missing(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SINGULARITY_HOME", None)
            with patch("src.domain.paths.os.path.isdir", return_value=False):
                home = get_singularity_home()
                self.assertTrue(home.endswith(os.path.join(".config", "gravitational-singularity")))

    def test_build_init_bundle_ram_profiles(self):
        b8 = build_init_bundle(8)
        self.assertEqual(b8["profile"], "compact-8gb")
        self.assertNotIn("qwen2.5-coder:7b", b8["recommended_models"])

        b16 = build_init_bundle(16)
        self.assertEqual(b16["profile"], "balanced-16gb")
        self.assertIn("qwen2.5-coder:7b", b16["recommended_models"])

        b32 = build_init_bundle(32)
        self.assertEqual(b32["profile"], "full-32gb")
        self.assertIn("deepseek-r1:7b", b32["recommended_models"])
        self.assertIn("local-llm-mcp", b32["mcp_config"]["mcpServers"])
