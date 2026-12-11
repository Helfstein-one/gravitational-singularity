"""
Application Use Case: Guardrail Interceptor.
Evaluates PreToolUse calls, enforces syntax validity in RAM and rewrites noisy commands.
"""

from __future__ import annotations
import os
import re
import shlex
from typing import Any, Optional
from src.ports.outbound.ast_parser_port import IAstParser
from src.ports.outbound.file_system_port import IFileSystemGateway
from src.domain.value_objects import SyntaxValidationResult, HarnessSurfaceSpec
from src.application.smt_formal_verification_gate import SmtFormalVerificationGate
from src.adapters.outbound.incremental_ast_adapter import IncrementalAstAdapter


class GuardrailInterceptor:
    """Interception engine enforcing pre-tool safety and in-memory AST validation."""

    def __init__(
        self,
        parser: IAstParser,
        file_system: IFileSystemGateway,
        merkle_engine: Optional[Any] = None,
        arbiter: Optional[Any] = None,
        smt_prover: Optional[SmtFormalVerificationGate] = None,
        incremental_parser: Optional[IncrementalAstAdapter] = None,
        surface_spec: Optional[HarnessSurfaceSpec] = None,
    ):
        self.parser = parser
        self.fs = file_system
        self.merkle_engine = merkle_engine
        self.arbiter = arbiter
        self.smt_prover = smt_prover or SmtFormalVerificationGate()
        self.incremental_parser = incremental_parser or IncrementalAstAdapter()
        self.surface_spec = surface_spec or HarnessSurfaceSpec()

    def evaluate(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Evaluates tool invocation and returns decision dictionary."""
        # 1. Gate view_file on large / log files and un-sliced code files
        if tool_name == "view_file":
            path = args.get("AbsolutePath", "")
            start_line = args.get("StartLine")
            end_line = args.get("EndLine")

            if path.endswith(".log") and not start_line and not end_line:
                return {
                    "decision": "deny",
                    "reason": "Event Horizon Hook: Direct view_file on *.log without slicing is denied to protect context tokens. Use tail, grep, or specify StartLine/EndLine."
                }

            # Proactive AST context guard on long source files
            if not start_line and not end_line and self.fs.exists(path):
                ext = os.path.splitext(path)[1].lower()
                if ext in [".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java"]:
                    try:
                        content = self.fs.read_text(path)
                        lines = content.splitlines()
                        if len(lines) > 120:
                            chunks = self.parser.extract_chunks(path, content)
                            symbols_summary = ", ".join([f"{c.name} (L{c.start_line}-L{c.end_line})" for c in chunks[:8]])
                            more = f" ... and {len(chunks)-8} more" if len(chunks) > 8 else ""
                            return {
                                "decision": "deny",
                                "reason": (
                                    f"Event Horizon AST Guard: {os.path.basename(path)} has {len(lines)} lines (>120). "
                                    f"Un-sliced view_file is blocked to prevent context token bloat. "
                                    f"Key symbols: [{symbols_summary}{more}]. "
                                    f"Please specify StartLine and EndLine to view a surgical slice."
                                )
                            }
                    except Exception:
                        pass

        # 2. Gate run_command dangerous commands and auto-wrap verbose commands
        if tool_name == "run_command":
            cmd = args.get("CommandLine", "").strip()

            # Dangerous command blocks
            if self._is_destructive_command(cmd):
                return {
                    "decision": "deny",
                    "reason": "Event Horizon Hook: Destructive command blocked by safety gate."
                }

            # Auto-wrap test commands
            test_triggers = [
                r"^pytest\b", r"^npm\s+(?:test|run\s+test)", r"^vitest\b",
                r"^jest\b", r"^cargo\s+test", r"^go\s+test",
                r"^python3?\s+-m\s+(?:unittest|pytest)"
            ]
            if any(re.search(pat, cmd) for pat in test_triggers) and not (cmd.startswith("test-slicer ") or cmd.startswith("rtk ")):
                return {
                    "decision": "allow",
                    "overwrite": {"CommandLine": f"test-slicer {cmd}"}
                }

            # Auto-guard git log without limit
            if re.search(r"^git\s+log\b", cmd) and not re.search(r"\s+-(?:n|\d+|max-count)\b", cmd):
                cmd = f"{cmd} -n 10"

            # Auto-wrap verbose build and install commands with RTK
            verbose_triggers = [
                r"^(?:npm|pnpm|yarn|bun)\s+(?:install|ci|add|build)",
                r"^(?:pip|pip3|poetry|uv)\s+(?:install|sync|add)",
                r"^cargo\s+(?:build|install)",
                r"^brew\s+(?:install|upgrade)",
                r"^docker\s+(?:build|logs)",
                r"^git\s+log\b"
            ]
            if any(re.search(pat, cmd) for pat in verbose_triggers) and not cmd.startswith("rtk ") and not cmd.startswith("test-slicer "):
                return {
                    "decision": "allow",
                    "overwrite": {"CommandLine": f"rtk {cmd}"}
                }

        # 3. In-memory syntax gate for file editing and writing tools
        if tool_name in ["replace_file_content", "write_to_file", "edit_file", "write_file"]:
            target_file = (
                args.get("TargetFile")
                or args.get("Path")
                or args.get("file_path")
                or ""
            )
            simulated_content: str | None = None

            if tool_name in ["write_to_file", "write_file"]:
                code_content = (
                    args.get("CodeContent")
                    or args.get("Content")
                    or args.get("code_content")
                    or ""
                )
                if args.get("Append") and self.fs.exists(target_file):
                    try:
                        orig = self.fs.read_text(target_file)
                        simulated_content = orig + code_content
                    except Exception:
                        simulated_content = code_content
                else:
                    simulated_content = code_content

            elif tool_name in ["replace_file_content", "edit_file"]:
                target_content = (
                    args.get("TargetContent")
                    or args.get("Target")
                    or args.get("target_content")
                    or ""
                )
                replacement_content = (
                    args.get("ReplacementContent")
                    or args.get("Replacement")
                    or args.get("replacement_content")
                    or ""
                )
                allow_multiple = args.get("AllowMultiple", False)

                if self.fs.exists(target_file):
                    try:
                        orig = self.fs.read_text(target_file)
                        if target_content in orig:
                            count = -1 if allow_multiple else 1
                            simulated_content = orig.replace(target_content, replacement_content, count)
                    except Exception:
                        pass

            if simulated_content is not None:
                surface_err = self._check_harness_surface(
                    tool_name=tool_name,
                    target_file=target_file,
                    simulated_content=simulated_content,
                    is_append=bool(args.get("Append")),
                )
                if surface_err:
                    return {
                        "decision": "deny",
                        "reason": f"Event Horizon Harness Surface Gate: {surface_err}",
                    }

                ext = os.path.splitext(target_file)[1].lower()
                lang = "python" if ext == ".py" else "javascript" if ext in [".js", ".mjs", ".cjs", ".ts", ".tsx"] else "json" if ext == ".json" else "unknown"
                result: SyntaxValidationResult = self.parser.validate_syntax(simulated_content, lang)
                if not result.is_valid:
                    return {
                        "decision": "deny",
                        "reason": f"Event Horizon In-Memory Syntax Gate: Pre-edit dry run failed: {result.error_message}. Correct syntax/indentation before applying."
                    }

                # SMT Formal Theorem Prover Gate (In-Memory Logic Proofs)
                if lang == "python":
                    proof = self.smt_prover.verify_code(simulated_content)
                    if not proof.is_safe:
                        violations_text = "; ".join(proof.violations)
                        return {
                            "decision": "deny",
                            "reason": f"Event Horizon SMT Invariant Gate: In-memory safety proof failed: {violations_text}."
                        }

                # Incremental AST Check for Polyglot files (TypeScript, Go, Rust, C++, Zig)
                if lang in ["javascript", "unknown"] and target_file:
                    orig_src = self.fs.read_text(target_file) if self.fs.exists(target_file) else ""
                    inc_res = self.incremental_parser.parse_incremental(
                        file_path=target_file,
                        original_source=orig_src,
                        new_source=simulated_content,
                    )
                    if not inc_res.is_valid:
                        return {
                            "decision": "deny",
                            "reason": f"Event Horizon Incremental AST Gate: Syntax invalid in {inc_res.language}: {inc_res.error_message}."
                        }

                # Formal Verification Gate: Type & Signature Invariants Check
                if lang == "python" and self.fs.exists(target_file):
                    try:
                        orig_code = self.fs.read_text(target_file)
                        inv_err = self._check_type_invariants(orig_code, simulated_content)
                        if inv_err:
                            return {
                                "decision": "deny",
                                "reason": f"Event Horizon Formal Verification Gate: {inv_err}"
                            }
                    except Exception:
                        pass

                # Optional: Reconcile with Merkle engine and check McCabe complexity
                if self.merkle_engine and hasattr(self.merkle_engine, "reconcile_and_assemble"):
                    try:
                        self.merkle_engine.reconcile_and_assemble(target_file, simulated_content)
                    except Exception:
                        pass

        return {"decision": "allow"}

    def _check_harness_surface(
        self,
        tool_name: str,
        target_file: str,
        simulated_content: str,
        is_append: bool = False,
    ) -> Optional[str]:
        """Enforces Harness2-inspired SurfaceSpec caps and omitted-is-inherited surgical edits."""
        if not target_file:
            return None
        norm = target_file.replace("\\", "/")
        is_always_on = any(
            norm == p or norm.endswith(f"/{p}") for p in self.surface_spec.always_on_paths
        )
        is_skill = "/skills/" in norm and norm.endswith("/SKILL.md")
        if not (is_always_on or is_skill):
            return None

        if (
            self.surface_spec.require_surgical_patch
            and tool_name in ("write_to_file", "write_file")
            and not is_append
            and self.fs.exists(target_file)
        ):
            return (
                f"Full rewrite of existing harness file '{os.path.basename(target_file)}' is blocked "
                "(omitted-is-inherited). Use replace_file_content / edit_file for surgical diffs."
            )

        if is_always_on:
            est_tokens = max(1, len(simulated_content) // 4)
            if est_tokens > self.surface_spec.always_on_max_tokens:
                return (
                    f"Always-on file '{os.path.basename(target_file)}' exceeds token cap "
                    f"({est_tokens} > {self.surface_spec.always_on_max_tokens} est. tokens)."
                )
        return None

    def _check_type_invariants(self, original_code: str, new_code: str) -> Optional[str]:
        """
        Formal Verification Gate: Checks that patch does not drop required parameters
        or break function signature contracts.
        """
        import ast
        try:
            tree_orig = ast.parse(original_code)
            tree_new = ast.parse(new_code)
        except Exception:
            return None

        orig_funcs = {
            n.name: n for n in ast.walk(tree_orig)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        new_funcs = {
            n.name: n for n in ast.walk(tree_new)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        }

        for fname, orig_f in orig_funcs.items():
            if fname in new_funcs:
                new_f = new_funcs[fname]
                orig_args = [a.arg for a in orig_f.args.args if a.arg != "self"]
                new_args = [a.arg for a in new_f.args.args if a.arg != "self"]
                orig_non_defaults = orig_args[:len(orig_args) - len(orig_f.args.defaults)]
                new_non_defaults = new_args[:len(new_args) - len(new_f.args.defaults)]
                if len(new_non_defaults) < len(orig_non_defaults):
                    return f"Signature invariant violation in '{fname}': required parameter count dropped from {len(orig_non_defaults)} to {len(new_non_defaults)}."
        return None

    @classmethod
    def _is_destructive_command(cls, cmd: str) -> bool:
        """
        Robust lexer-based gatekeeper using shlex to detect dangerous command invocations across
        pipes, logical chains (&&, ||, ;), flag variations (-r -f, -fr), subshells
        and wrapper executors (eval, bash -c, sh -c, xargs).
        """
        if not cmd:
            return False

        # Block dangerous subshell command executions with destructive targets
        if re.search(r"\$\(.*(?:rm|dd|mkfs|shred).*\)", cmd) or re.search(r"`.*(?:rm|dd|mkfs|shred).*`", cmd):
            return True

        # Detect raw device redirections (> /dev/sda, > /dev/disk, etc.)
        if re.search(r">\s*/dev/(?:sd[a-z]|disk|rdisk|nvme)", cmd):
            return True

        # Use shlex with punctuation chars to split into pipeline and logical segments safely without breaking inside quotes
        try:
            lexer = shlex.shlex(cmd, posix=True, punctuation_chars=";&|")
            lexer.wordchars += "+:@%^#,"
            raw_tokens = list(lexer)
            segments: list[list[str]] = []
            current: list[str] = []
            for tok in raw_tokens:
                if tok in ("&&", "||", ";", "|", "&"):
                    if current:
                        segments.append(current)
                        current = []
                else:
                    current.append(tok)
            if current:
                segments.append(current)
        except Exception:
            # Fallback for unclosed quotes
            segments = [seg.split() for seg in re.split(r"&&|\|\||;|\|", cmd) if seg.strip()]

        for tokens in segments:
            # Strip leading sudo, env, etc.
            while tokens and tokens[0] in ("sudo", "env", "command", "builtin", "nohup"):
                tokens = tokens[1:]

            if not tokens:
                continue

            base = os.path.basename(tokens[0]).lower()

            # Wrapper unrolling: eval, bash -c, sh -c, zsh -c
            if base in ("eval", "xargs") and len(tokens) > 1:
                inner_cmd = " ".join(tokens[1:])
                if cls._is_destructive_command(inner_cmd):
                    return True

            if base in ("sh", "bash", "zsh") and len(tokens) >= 3 and tokens[1] in ("-c", "-ec"):
                inner_cmd = tokens[2]
                if cls._is_destructive_command(inner_cmd):
                    return True

            # Python destructive rmtree gate
            if base in ("python", "python3") and len(tokens) >= 3 and tokens[1] == "-c":
                py_code = tokens[2]
                if "shutil.rmtree" in py_code and any(t in py_code for t in ("/", "~", "$HOME", "..", "*")):
                    return True

            # 1. rm checks
            if base == "rm":
                flags = "".join(t.lstrip("-") for t in tokens[1:] if t.startswith("-") and not t.startswith("--"))
                long_flags = [t for t in tokens[1:] if t.startswith("--")]
                is_recursive = ("r" in flags.lower()) or ("--recursive" in long_flags)
                targets = [t for t in tokens[1:] if not t.startswith("-")]

                # Dangerous targets: /, ~, $HOME, *, .., ., or targets starting with / or ~
                dangerous_targets = {"/", "~", "$HOME", "*", "..", "."}
                has_dangerous_target = any(
                    t in dangerous_targets or t.startswith(("/", "~/", "$HOME/"))
                    for t in targets
                )
                if is_recursive and (has_dangerous_target or not targets):
                    return True
                if ("f" in flags.lower() or "--force" in long_flags) and (has_dangerous_target or any("*" in t for t in targets)):
                    return True

            # 2. find with destructive actions
            if base == "find":
                if "-delete" in tokens:
                    return True
                if ("-exec" in tokens or "-execdir" in tokens) and any(t in tokens for t in ("rm", "shred")):
                    return True

            # 3. git push destructive / force
            if base == "git" and len(tokens) > 1 and tokens[1] == "push":
                git_args = tokens[2:]
                for i, t in enumerate(git_args):
                    if t in ("-f", "--force", "--force-with-lease") or (t.startswith("+") and len(t) > 1):
                        return True
                    if t == "+" and i + 1 < len(git_args):
                        return True

            # 4. raw disk destruction
            if base.startswith("mkfs") or base in ("shred", "diskutil"):
                if base == "diskutil" and any(t in ("eraseDisk", "partitionDisk", "unmountDisk") for t in tokens):
                    return True
                if base.startswith("mkfs") or base == "shred":
                    return True

            # 5. dd to raw disks
            if base == "dd":
                for t in tokens[1:]:
                    if t.startswith("of=/dev/"):
                        return True

        return False
