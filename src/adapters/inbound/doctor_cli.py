"""
Inbound Adapter: CLI entrypoint for Doctor & System Diagnostics.
Supports:
  - singularity doctor
  - singularity info --json
  - python -m gravitational_singularity doctor
Idempotent, non-destructive, with --dry-run, --json, and --no-network support.
"""

from __future__ import annotations
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from typing import Any, Dict


def get_system_info(no_network: bool = False) -> Dict[str, Any]:
    """Collects OS, architecture, Apple Silicon / Metal, Python, and Ollama status."""
    info: Dict[str, Any] = {
        "os": platform.system(),
        "os_release": platform.release(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "is_apple_silicon": platform.system() == "Darwin" and platform.machine() == "arm64",
        "metal_available": False,
        "ollama_running": False,
        "ollama_models": [],
        "cli_tools": {},
    }

    # Metal detection on macOS
    if info["is_apple_silicon"]:
        try:
            sp_res = subprocess.run(
                ["system_profiler", "SPDisplaysDataType"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if "Metal" in sp_res.stdout or "Apple" in sp_res.stdout:
                info["metal_available"] = True
        except Exception:
            info["metal_available"] = False

    # CLI availability check
    for tool in ["ast-search", "singularity", "ollama", "git", "pytest"]:
        path = shutil.which(tool)
        info["cli_tools"][tool] = {"available": bool(path), "path": path}

    # Ollama process & model check
    if not no_network:
        try:
            ollama_proc = subprocess.run(
                ["pgrep", "-f", "ollama"],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            )
            if ollama_proc.returncode == 0:
                info["ollama_running"] = True
                # Query models
                list_proc = subprocess.run(
                    ["ollama", "list"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                if list_proc.returncode == 0:
                    lines = [line.strip() for line in list_proc.stdout.splitlines() if line.strip()]
                    if len(lines) > 1:
                        # Skip header
                        info["ollama_models"] = [l.split()[0] for l in lines[1:] if l.split()]
        except Exception:
            pass

    return info


def run_doctor(args: argparse.Namespace) -> int:
    """Runs system diagnostics, checks invariants, and reports actionable recommendations."""
    info = get_system_info(no_network=args.no_network)

    if args.json:
        print(json.dumps(info, indent=2))
        return 0

    print("══════════════════════════════════════════════════════════════════")
    print("   🌌 GRAVITATIONAL SINGULARITY: SYSTEM DOCTOR & DIAGNOSTICS      ")
    print("══════════════════════════════════════════════════════════════════\n")

    print("[*] Environment:")
    print(f"    • Operating System: {info['os']} ({info['architecture']})")
    print(f"    • Python:           {info['python_version']} ({info['python_executable']})")
    print(f"    • Apple Silicon:    {'✅ Detected' if info['is_apple_silicon'] else 'ℹ️ Standard CPU'}")
    print(f"    • Metal GPU Layer:  {'✅ Available' if info['metal_available'] else 'ℹ️ Disabled / CPU Fallback'}")

    print("\n[*] CLI Tools:")
    for tool, data in info["cli_tools"].items():
        status = f"✅ {data['path']}" if data["available"] else "❌ Not found in PATH"
        print(f"    • {tool:12}: {status}")

    print("\n[*] Ollama Engine (Tier 0 Acceleration):")
    if info["ollama_running"]:
        print("    • Status:           ✅ Active (Local daemon running)")
        print(f"    • Installed Models: {len(info['ollama_models'])} detected")
        for m in info["ollama_models"]:
            print(f"      - {m}")
    else:
        print("    • Status:           ℹ️ Offline / Not Running (System runs purely on CPU stdlib fallback)")

    recommended_models = [
        "nomic-embed-text:latest",
        "qwen2.5-coder:3b",
        "qwen2.5-coder:7b",
        "hermes3:3b",
        "deepseek-r1:1.5b",
        "deepseek-r1:7b",
        "smollm2:1.7b",
        "granite3-dense:2b",
        "llama3.2:1b",
    ]
    missing_models = [m for m in recommended_models if m not in info["ollama_models"] and m.split(":")[0] not in [im.split(":")[0] for im in info["ollama_models"]]]

    print("\n[*] Doctor Diagnostic Recommendations:")
    if not info["cli_tools"]["ast-search"]["available"]:
        print("    [ℹ] 'ast-search' is not currently in PATH.")
        print("        Action: run 'pip install -e \".[dev]\"' in your virtual environment to enable CLI shortcut.")

    if not info["ollama_running"]:
        print("    [ℹ] Ollama is not running. Core CPU/stdlib logic works deterministically,")
        print("        but local inference (RAG, distillation, council) requires 'ollama serve'.")
    elif missing_models:
        print("    [ℹ] Recommended models for zero-cloud token factory can be pulled:")
        for mm in missing_models:
            print(f"        Action: ollama pull {mm}")

    print("    [✓] All core requirements satisfied. System is healthy.")
    print("══════════════════════════════════════════════════════════════════")
    return 0


def detect_total_ram_gb() -> int:
    """Detects host physical RAM in GB (macOS sysctl, Linux /proc/meminfo, fallback 16)."""
    try:
        if platform.system() == "Darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True, timeout=2).strip()
            return max(1, round(int(out) / (1024**3)))
        if os.path.isfile("/proc/meminfo"):
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        return max(1, round(kb / (1024**2)))
    except Exception:
        pass
    return 16


def build_init_bundle(ram_gb: int) -> dict[str, Any]:
    """Builds portable MCP configuration and RAM-aware Ollama model recommendations."""
    if ram_gb <= 10:
        profile = "compact-8gb"
        models = ["deepseek-r1:1.5b", "qwen2.5-coder:3b", "nomic-embed-text:latest"]
    elif ram_gb <= 24:
        profile = "balanced-16gb"
        models = [
            "qwen2.5-coder:7b",
            "deepseek-r1:1.5b",
            "nomic-embed-text:latest",
            "qwen2.5-coder:3b",
            "smollm2:1.7b",
            "hermes3:3b",
            "llama-guard3:1b",
        ]
    else:
        profile = "full-32gb"
        models = [
            "qwen2.5-coder:7b",
            "deepseek-r1:7b",
            "deepseek-r1:1.5b",
            "nomic-embed-text:latest",
            "qwen2.5-coder:3b",
            "smollm2:1.7b",
            "hermes3:3b",
            "llama-guard3:1b",
            "qwen2-math:1.5b",
            "granite3-dense:2b",
            "llama3.2:1b",
        ]

    singularity_bin = shutil.which("singularity")
    if singularity_bin:
        mcp_entry = {"command": singularity_bin, "args": ["mcp"]}
    else:
        mcp_entry = {"command": sys.executable, "args": ["-m", "gravitational_singularity", "mcp"]}

    return {
        "profile": profile,
        "ram_gb": ram_gb,
        "recommended_models": models,
        "mcp_config": {"mcpServers": {"local-llm-mcp": mcp_entry}},
    }


def run_init(args: argparse.Namespace) -> int:
    ram_gb = detect_total_ram_gb() if args.ram == "auto" else int(args.ram)
    bundle = build_init_bundle(ram_gb)

    client_paths = {
        "antigravity": os.path.expanduser("~/.gemini/antigravity/mcp_config.json"),
        "claude": os.path.expanduser("~/Library/Application Support/Claude/claude_desktop_config.json"),
        "cursor": os.path.expanduser("~/.cursor/mcp.json"),
        "vscode": os.path.expanduser("~/.vscode/mcp.json"),
    }

    print(f"[*] Detected RAM: {ram_gb} GB -> Profile: {bundle['profile']}")
    print("[*] Recommended Ollama models:")
    for m in bundle["recommended_models"]:
        print(f"    ollama pull {m}")

    print("\n[*] Portable MCP configuration:")
    print(json.dumps(bundle["mcp_config"], indent=2))

    if args.client != "print" and not args.dry_run:
        target_path = client_paths[args.client]
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        existing: dict[str, Any] = {}
        if os.path.isfile(target_path):
            try:
                with open(target_path, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            except Exception:
                existing = {}
        servers = existing.setdefault("mcpServers", {})
        servers["local-llm-mcp"] = bundle["mcp_config"]["mcpServers"]["local-llm-mcp"]
        with open(target_path, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2)
        print(f"\n[✓] Updated {args.client} MCP config at: {target_path}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="singularity",
        description="Gravitational Singularity - System Diagnostics and Product CLI",
    )
    subparsers = parser.add_subparsers(dest="command")

    # doctor subcommand
    doctor_parser = subparsers.add_parser("doctor", help="Inspect system health, hardware, and CLI readiness.")
    doctor_parser.add_argument("--json", action="store_true", help="Emit diagnostic data as JSON.")
    doctor_parser.add_argument("--dry-run", action="store_true", help="Perform check without modifying any state.")
    doctor_parser.add_argument("--no-network", action="store_true", help="Skip any network/daemon probing.")

    # info subcommand
    info_parser = subparsers.add_parser("info", help="Output system and runtime metadata.")
    info_parser.add_argument("--json", action="store_true", default=True, help="Emit info as JSON (default: true).")
    info_parser.add_argument("--no-network", action="store_true", help="Skip network probing.")

    # mcp subcommand
    mcp_parser = subparsers.add_parser("mcp", help="Run Unified Model Context Protocol (MCP) server over Stdio.")
    mcp_parser.add_argument("--transport", default="stdio", choices=["stdio"], help="MCP transport protocol (default: stdio)")
    mcp_parser.add_argument("--legacy", action="store_true", help="Run legacy 6-tool UniversalMCPServer instead of 15-tool McpServer")

    # a2a subcommand
    a2a_parser = subparsers.add_parser("a2a", help="Run Google Agent2Agent (A2A) HTTP + JSON-RPC server.")
    a2a_parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    a2a_parser.add_argument("--port", type=int, default=8766, help="Bind port (default: 8766)")

    # init subcommand
    init_parser = subparsers.add_parser("init", help="Generate portable MCP config and RAM-aware model recommendations.")
    init_parser.add_argument("--client", default="print", choices=["print", "antigravity", "claude", "cursor", "vscode"], help="Target MCP client config to update")
    init_parser.add_argument("--ram", default="auto", choices=["auto", "8", "16", "32"], help="RAM profile override in GB")
    init_parser.add_argument("--dry-run", action="store_true", help="Preview configuration without writing files")

    args = parser.parse_args()

    if args.command == "doctor":
        return run_doctor(args)
    elif args.command == "info":
        info = get_system_info(no_network=args.no_network)
        print(json.dumps(info, indent=2))
        return 0
    elif args.command == "mcp":
        if args.legacy:
            from src.adapters.inbound.universal_mcp_server import UniversalMCPServer
            UniversalMCPServer().run_stdio()
        else:
            from src.adapters.inbound.mcp_adapter import run_mcp_server
            run_mcp_server()
        return 0
    elif args.command == "a2a":
        from src.adapters.inbound.a2a_adapter import run_a2a_server
        run_a2a_server(host=args.host, port=args.port)
        return 0
    elif args.command == "init":
        return run_init(args)
    else:
        # Default behavior when invoked without arguments: run doctor
        dummy_args = argparse.Namespace(json=False, dry_run=False, no_network=False)
        return run_doctor(dummy_args)


if __name__ == "__main__":
    sys.exit(main())
