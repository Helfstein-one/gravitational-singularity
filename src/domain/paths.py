"""
Domain Helper: Portable Configuration & Cache Path Resolution.
Resolves SINGULARITY_HOME without hardcoded user directories:
  1. SINGULARITY_HOME environment variable (if set)
  2. Legacy ~/.gemini/config (if already present on disk)
  3. Standard ~/.config/gravitational-singularity
"""

from __future__ import annotations
import os


def get_singularity_home() -> str:
    """Returns the base directory for Gravitational Singularity state and caches."""
    env_home = os.environ.get("SINGULARITY_HOME")
    if env_home:
        return os.path.expanduser(env_home)

    legacy_home = os.path.expanduser("~/.gemini/config")
    if os.path.isdir(legacy_home):
        return legacy_home

    return os.path.expanduser("~/.config/gravitational-singularity")


def get_singularity_path(*parts: str) -> str:
    """Joins path segments under SINGULARITY_HOME."""
    return os.path.join(get_singularity_home(), *parts)
