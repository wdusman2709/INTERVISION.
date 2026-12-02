import ast

RISKY_CALLS = {"eval", "exec", "compile", "__import__", "open", "input"}
RISKY_ATTRS = {("os", "system"), ("subprocess", "run"), ("subprocess", "Popen"), ("subprocess", "call"), ("shutil", "rmtree")}

def inspect_python(source):
    """Static analysis only. The code is parsed with ast and NEVER executed."""
    base = {"valid": False, "message": "", "functions": 0, "classes": 0, "imports": [], "warnings": [], "lines": 0}
    if not str(source).strip():
        return {**base, "message": "Paste some Python code to check."}
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {**base, "message": f"Line {exc.lineno}: {exc.msg}", "lines": len(source.splitlines())}
    imports, warnings = set(), []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import): imports |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module: imports.add(n.module.split(".")[0])
        elif isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and f.id in RISKY_CALLS:
                warnings.append(f"Line {n.lineno}: call to {f.id}() — review before running this code anywhere.")
            elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and (f.value.id, f.attr) in RISKY_ATTRS:
                warnings.append(f"Line {n.lineno}: call to {f.value.id}.{f.attr}() — review before running this code anywhere.")
    return {"valid": True, "message": "Python syntax is valid.",
            "functions": sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in ast.walk(tree)),
            "classes": sum(isinstance(n, ast.ClassDef) for n in ast.walk(tree)),
            "imports": sorted(imports), "warnings": warnings, "lines": len(source.splitlines())}
