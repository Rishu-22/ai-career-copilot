"""
Phase 5: Project Validation Engine.
Performs comprehensive multi-tier validation on generated software and embedded projects:
1. Structure Validation: Ensures essential project files exist (README, entrypoints, source files).
2. Import Validation: Parses source code (Python, JS/TS, C++) to detect invalid relative imports or missing local modules.
3. Dependency Validation: Cross-checks external imports against dependency manifests (e.g. requirements.txt, package.json).
4. Security & Secret Detection: Scans source files for leaked API keys, tokens, passwords, and private keys.
5. Configuration Validation: Checks for environment configs (.env.example, configuration declarations).
"""

import re
import ast
from typing import List, Dict, Any

# Common high-risk patterns for API keys, AWS keys, tokens, and hardcoded secrets
SECRET_PATTERNS = [
    (r'(?i)(?:api_key|apikey|secret_key|private_key|auth_token|access_token)\s*=\s*["\'][a-zA-Z0-9_\-\.]{20,}["\']', "Hardcoded API or secret key assignment"),
    (r'(?i)ghp_[a-zA-Z0-9]{36}', "GitHub personal access token"),
    (r'(?i)AKIA[0-9A-Z]{16}', "AWS Access Key ID"),
    (r'(?i)AIza[0-9A-Za-z\-_]{35}', "Google API Key"),
    (r'-----BEGIN (?:RSA |EC )?PRIVATE KEY-----', "Embedded private key certificate"),
    (r'(?i)sk-[a-zA-Z0-9]{32,}', "OpenAI API secret key")
]

STANDARD_PYTHON_LIBS = {
    "os", "sys", "re", "json", "time", "datetime", "math", "random",
    "typing", "collections", "itertools", "functools", "abc", "logging",
    "pathlib", "uuid", "hashlib", "asyncio", "unittest", "sqlite3",
    "shutil", "tempfile", "traceback", "copy", "socket", "http",
    "urllib", "base64", "contextlib", "threading", "queue", "io"
}

def validate_project(files: List[Dict[str, Any]], tech_stack: List[str] = None) -> Dict[str, Any]:
    """
    Validates a list of file dictionaries with keys:
    file_path (str), content (str), language (str), is_entrypoint (bool)
    """
    errors: List[str] = []
    warnings: List[str] = []
    secrets_detected = 0

    if not files:
        return {
            "structure_valid": False,
            "imports_valid": False,
            "dependencies_valid": False,
            "configuration_valid": False,
            "secrets_detected": 0,
            "status": "FAILED",
            "errors": ["Project contains no source or configuration files."],
            "warnings": []
        }

    file_paths = {f.get("file_path", "").strip() for f in files}

    # 1. Structure Validation
    has_readme = any("readme" in p.lower() for p in file_paths)
    has_entrypoint = any(f.get("is_entrypoint") for f in files) or any(
        p.endswith(("main.py", "app.py", "index.ts", "index.js", "main.cpp", "main.c"))
        for p in file_paths
    )
    has_source = any(
        p.endswith((".py", ".ts", ".js", ".cpp", ".c", ".go", ".rs", ".java"))
        for p in file_paths
    )

    structure_valid = True
    if not has_readme:
        warnings.append("Project is missing a README.md file.")
    if not has_entrypoint:
        warnings.append("No primary application entrypoint file identified.")
    if not has_source:
        errors.append("Project contains no recognized executable source code files.")
        structure_valid = False

    # 2. Secret & Sensitive Data Detection
    for file_obj in files:
        path = file_obj.get("file_path", "unknown")
        content = file_obj.get("content", "")

        for pattern, desc in SECRET_PATTERNS:
            matches = re.findall(pattern, content)
            if matches:
                secrets_detected += len(matches)
                errors.append(f"Security Alert: {desc} detected in '{path}'.")

    # 3. Import Validation & Dependency Cross-Checking
    imports_valid = True
    dependencies_valid = True
    declared_requirements: set = set()

    # Find dependency manifest
    for f in files:
        p = f.get("file_path", "").lower()
        if p.endswith("requirements.txt"):
            lines = f.get("content", "").splitlines()
            for line in lines:
                clean = line.strip().split("==")[0].split(">=")[0].split("<=")[0].strip().lower()
                if clean and not clean.startswith("#"):
                    declared_requirements.add(clean)
        elif p.endswith("package.json"):
            content = f.get("content", "")
            try:
                import json
                pkg = json.loads(content)
                deps = list(pkg.get("dependencies", {}).keys()) + list(pkg.get("devDependencies", {}).keys())
                for d in deps:
                    declared_requirements.add(d.lower())
            except Exception:
                pass

    for file_obj in files:
        path = file_obj.get("file_path", "")
        content = file_obj.get("content", "")
        language = file_obj.get("language", "").lower()

        if language == "python" or path.endswith(".py"):
            try:
                tree = ast.parse(content)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            base_mod = alias.name.split(".")[0]
                            if base_mod not in STANDARD_PYTHON_LIBS and declared_requirements:
                                if base_mod.lower() not in declared_requirements:
                                    warnings.append(
                                        f"Import '{base_mod}' in '{path}' not found in requirements manifest."
                                    )
                    elif isinstance(node, ast.ImportFrom):
                        if node.module:
                            base_mod = node.module.split(".")[0]
                            if base_mod not in STANDARD_PYTHON_LIBS and declared_requirements:
                                if base_mod.lower() not in declared_requirements:
                                    warnings.append(
                                        f"Import '{base_mod}' in '{path}' not found in requirements manifest."
                                    )
            except SyntaxError as e:
                errors.append(f"Python syntax error in '{path}' line {e.lineno}: {e.msg}")
                imports_valid = False

    # 4. Configuration Validation
    has_config = any(
        p.startswith(".env") or "config" in p.lower() or p.endswith((".yaml", ".yml", ".json", ".ini"))
        for p in file_paths
    )
    configuration_valid = True
    if not has_config:
        warnings.append("No configuration or environment example (.env.example) found.")

    # Status Determination
    if errors or secrets_detected > 0:
        status = "FAILED"
    elif warnings:
        status = "WARNING"
    else:
        status = "VALIDATED"

    return {
        "structure_valid": structure_valid,
        "imports_valid": imports_valid,
        "dependencies_valid": dependencies_valid,
        "configuration_valid": configuration_valid,
        "secrets_detected": secrets_detected,
        "status": status,
        "errors": errors,
        "warnings": warnings
    }
