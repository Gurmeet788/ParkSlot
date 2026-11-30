"""Tests for configuration validation."""

import os
from unittest.mock import patch
import pytest


def test_missing_env_raises_runtime_error():
    import config

    with patch.dict(os.environ, {"SUPABASE_URL": ""}, clear=False):
        with pytest.raises(RuntimeError) as exc_info:
            config._get_required_env("SUPABASE_URL")
        assert "Missing required environment variable: SUPABASE_URL" in str(exc_info.value)
