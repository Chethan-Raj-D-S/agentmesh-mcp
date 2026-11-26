"""Static AST code analysis for detecting hazardous imports and operations before execution."""
from __future__ import annotations

import ast
from typing import List, Set, Tuple

FORBIDDEN_MODULES: Set[str] = {
    "subprocess",
    "shutil",
    "ctypes",
    "pty",
    "socket",
    "http.server",
    "paramiko",
}

FORBIDDEN_CALLS: Set[str] = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "os.system",
    "os.popen",
    "os.spawn",
    "os.remove",
    "os.rmdir",
    "os.unlink",
}


class SecurityASTValidator(ast.NodeVisitor):
    def __init__(self):
        self.violations: List[str] = []

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            base_mod = alias.name.split(".")[0]
            if base_mod in FORBIDDEN_MODULES:
                self.violations.append(f"Forbidden module import: '{alias.name}'")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        if node.module:
            base_mod = node.module.split(".")[0]
            if base_mod in FORBIDDEN_MODULES:
                self.violations.append(f"Forbidden module import from: '{node.module}'")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        call_name = ""
        if isinstance(node.func, ast.Name):
            call_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name):
                call_name = f"{node.func.value.id}.{node.func.attr}"

        if call_name in FORBIDDEN_CALLS:
            self.violations.append(f"Forbidden dangerous function call: '{call_name}'")
        self.generic_visit(node)


def validate_python_code(code: str) -> Tuple[bool, List[str]]:
    """Inspects Python code AST for security vulnerabilities."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return False, [f"Syntax Error in generated code: {str(e)}"]

    validator = SecurityASTValidator()
    validator.visit(tree)
    if validator.violations:
        return False, validator.violations
    return True, []
