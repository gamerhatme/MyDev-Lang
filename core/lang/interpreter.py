#!/usr/bin/env python3
import ast, json, operator, os, re, socket, subprocess, sys, time
from pathlib import Path

SOCK_PATH = Path("/tmp/dorisd.sock")
ROOT_DIR = Path(os.environ.get("MYDEV_ROOT", "/opt/mydev"))
DORISD_ENTRY = ROOT_DIR / "daemons" / "dorisd.py"
SAFE_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}

class ReturnSignal(Exception):
    def __init__(self, v): self.value = v
class BreakSignal(Exception): pass
class ContinueSignal(Exception): pass

class MyDevInterpreter:
    def __init__(self, args=None, quiet=False):
        args = args or []
        self.quiet = quiet
        self.is_mod = "MYDEV_MOD_ID" in os.environ
        self.perms = set(filter(None, os.environ.get("MYDEV_MOD_PERMS", "").split(",")))
        self.vars = {"BACKEND": os.environ.get("MYDEV_BACKEND", "standalone"), "MOD_ID": os.environ.get("MYDEV_MOD_ID", "script"), "ARGC": len(args), "ARGS": args, "@": " ".join(args), "true": True, "false": False, "null": None}
        for i, v in enumerate(args, 1): self.vars[str(i)] = self._coerce(v)
        self.functions = {}

    def _check_fs(self, perm, target):
        p = Path(str(target))
        if self.is_mod:
            if perm not in self.perms: raise PermissionError(f"Mod '{self.vars['MOD_ID']}' lacks '{perm}' permission")
            p = Path.cwd() / p.name
        return p

    def _coerce(self, s):
        s = s.strip()
        if s.lower() in ("true", "false", "null"): return {"true": True, "false": False, "null": None}[s.lower()]
        try: return int(s)
        except ValueError:
            try: return float(s)
            except ValueError: return s

    def ensure_dorisd(self):
        if not DORISD_ENTRY.is_file(): return
        if SOCK_PATH.exists():
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                    s.settimeout(0.3); s.connect(str(SOCK_PATH)); return
            except OSError: SOCK_PATH.unlink(missing_ok=True)
        if not self.quiet: print("[mydev] dorisd offline — starting dorisd + Glycosys...")
        env = {**os.environ, "PYTHONPATH": f"{ROOT_DIR}:{ROOT_DIR / 'sdk'}"}
        subprocess.Popen(["python3", str(DORISD_ENTRY)], cwd=str(ROOT_DIR), env=env, stdout=open("/tmp/dorisd.log", "a"), stderr=subprocess.STDOUT, start_new_session=True)
        for _ in range(30):
            if SOCK_PATH.exists():
                try:
                    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                        s.settimeout(0.2); s.connect(str(SOCK_PATH))
                        if not self.quiet: print("[mydev] dorisd online (/tmp/dorisd.sock)")
                        return
                except OSError: pass
            time.sleep(0.1)
        raise RuntimeError("Timed out waiting for dorisd")

    def _expand(self, text):
        return re.sub(r"\$([A-Za-z0-9_@]+)", lambda m: json.dumps(self.vars[m.group(1)]) if isinstance(self.vars.get(m.group(1)), (dict, list)) else str(self.vars.get(m.group(1), os.environ.get(m.group(1), f"${m.group(1)}"))), text)

    def dorisd_cmd(self, cmd, **extra):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.connect(str(SOCK_PATH)); s.sendall((json.dumps({"cmd": cmd, **extra}) + "\n").encode())
            return json.loads(s.recv(65536).decode().strip())
    def eval_expr(self, expr):
        expr = expr.strip()
        if expr in ("audit", "mods", "reload"):
            return self.dorisd_cmd({"audit": "sysra1n.audit", "mods": "mod.list", "reload": "mod.reload"}[expr])
        if expr.startswith("emit "):
            p = expr[5:].strip().split(" ", 1)
            return self.dorisd_cmd("mod.emit", event=p[0], payload=json.loads(self._expand(p[1])) if len(p) > 1 else {})
        code = re.sub(r"\$([A-Za-z_][A-Za-z0-9_]*)", r"\1", expr)
        return self._eval_ast(ast.parse(code, mode="eval").body)

    def _builtin_call(self, fn, args):
        if fn in ("len", "str", "int", "float", "round"): return {"len": len, "str": str, "int": int, "float": float, "round": round}[fn](*args)
        if fn == "read_file": return self._check_fs("fs_read", args[0]).read_text(encoding="utf-8")
        if fn == "write_file":
            p = self._check_fs("fs_write", args[0]); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(str(args[1]), encoding="utf-8"); return True
        if fn == "append_file":
            p = self._check_fs("fs_write", args[0]); p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("a", encoding="utf-8") as f: f.write(str(args[1]))
            return True
        if fn == "file_exists": return self._check_fs("fs_read", args[0]).exists()
        if fn == "delete_file":
            p = self._check_fs("fs_write", args[0]); p.unlink(missing_ok=True); return True
        if fn == "json_parse": return json.loads(str(args[0]))
        if fn == "json_stringify": return json.dumps(args[0])
        return None

    def _eval_ast(self, n):
        if isinstance(n, ast.Constant): return n.value
        if isinstance(n, ast.Name): return self.vars[n.id] if n.id in self.vars else os.environ[n.id]
        if isinstance(n, ast.List): return [self._eval_ast(e) for e in n.elts]
        if isinstance(n, ast.Dict): return {self._eval_ast(k): self._eval_ast(v) for k, v in zip(n.keys, n.values)}
        if isinstance(n, ast.Subscript): return self._eval_ast(n.value)[self._eval_ast(n.slice)]
        if isinstance(n, ast.UnaryOp): return SAFE_OPS[type(n.op)](self._eval_ast(n.operand))
        if isinstance(n, ast.BinOp): return SAFE_OPS[type(n.op)](self._eval_ast(n.left), self._eval_ast(n.right))
        if isinstance(n, ast.Compare):
            l = self._eval_ast(n.left)
            for op, c in zip(n.ops, n.comparators):
                r = self._eval_ast(c)
                if not SAFE_OPS[type(op)](l, r): return False
                l = r
            return True
        if isinstance(n, ast.BoolOp):
            vals = [bool(self._eval_ast(v)) for v in n.values]
            return all(vals) if isinstance(n.op, ast.And) else any(vals)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            fn, args = n.func.id, [self._eval_ast(a) for a in n.args]
            if fn in ("len", "str", "int", "float", "round", "read_file", "write_file", "append_file", "file_exists", "delete_file", "json_parse", "json_stringify"):
                return self._builtin_call(fn, args)
            if fn in self.functions:
                params, body = self.functions[fn]
                saved = self.vars.copy()
                try:
                    self.vars.update(zip(params, args)); self.exec_block(body); return None
                except ReturnSignal as ret: return ret.value
                finally: self.vars = saved
        raise SyntaxError(f"Unsupported: {ast.dump(n)}")

    def _block_end(self, lines, i):
        d, elifs, el = 0, [], None
        for idx in range(i, len(lines)):
            s = lines[idx].strip()
            if s.startswith(("if ", "while ", "for ", "repeat ", "fn ")): d += 1
            elif s.startswith("elif ") and d == 1: elifs.append((idx, s[5:].strip()))
            elif s == "else" and d == 1 and el is None: el = idx
            elif s == "end":
                d -= 1
                if d == 0: return idx, elifs, el
        raise SyntaxError(f"Unclosed block at line {i + 1}")

    def exec_block(self, lines, start=0, end=None):
        end = len(lines) if end is None else end
        i = start
        while i < end:
            s = lines[i].strip()
            if not s or s.startswith(("#", "//")): i += 1; continue
            if s.startswith("fn "):
                ei, _, _ = self._block_end(lines, i)
                nm, prm = s[3:].strip().split("(", 1)
                self.functions[nm.strip()] = ([p.strip() for p in prm[:-1].split(",") if p.strip()], lines[i + 1:ei])
                i = ei + 1; continue
            if s.startswith("if "):
                ei, elifs, el = self._block_end(lines, i)
                pts = [(s[3:].strip(), i)] + [(c, l) for l, c in elifs] + ([(None, el)] if el is not None else [])
                for bi, (cs, bs) in enumerate(pts):
                    be = pts[bi + 1][1] if bi + 1 < len(pts) else ei
                    if cs is None or bool(self.eval_expr(cs)): self.exec_block(lines, bs + 1, be); break
                i = ei + 1; continue
            if s.startswith("while "):
                ei, _, _ = self._block_end(lines, i)
                while bool(self.eval_expr(s[6:])):
                    try: self.exec_block(lines, i + 1, ei)
                    except ContinueSignal: continue
                    except BreakSignal: break
                i = ei + 1; continue
            if s.startswith("for "):
                ei, _, _ = self._block_end(lines, i)
                vn, it = s[4:].split(" in ", 1)
                for item in self.eval_expr(it):
                    self.vars[vn.strip()] = item
                    try: self.exec_block(lines, i + 1, ei)
                    except ContinueSignal: continue
                    except BreakSignal: break
                i = ei + 1; continue
            if s.startswith("repeat "):
                ei, _, _ = self._block_end(lines, i)
                for li in range(int(self.eval_expr(s[7:]))):
                    self.vars["LOOP_INDEX"] = li
                    try: self.exec_block(lines, i + 1, ei)
                    except ContinueSignal: continue
                    except BreakSignal: break
                i = ei + 1; continue
            self.exec_single(s); i += 1

    def exec_single(self, s):
        if s == "break": raise BreakSignal()
        if s == "continue": raise ContinueSignal()
        if s.startswith("return"): raise ReturnSignal(self.eval_expr(s[6:]) if s[6:].strip() else None)
        if s.startswith(("set ", "let ")):
            k, ex = s[4:].split("=", 1); self.vars[k.strip()] = self.eval_expr(ex)
        elif s.startswith("push "):
            t, ex = s[5:].split(",", 1); self.vars[t.strip()].append(self.eval_expr(ex))
        elif s.startswith(("log ", "print ")):
            arg = s.split(" ", 1)[1].strip()
            msg = self._expand(arg[1:-1]) if len(arg) >= 2 and arg[0] == arg[-1] and arg[0] in "\"'" else str(self.eval_expr(arg))
            print(f"[.mydev] {msg}")
        elif s in ("audit", "mods", "reload"):
            res = self.eval_expr(s)
            if not self.quiet: print(f"[.mydev -> {s}]", json.dumps(res))
        elif s.startswith("emit "):
            res = self.eval_expr(s)
            if not self.quiet: print("[.mydev -> emit]", json.dumps(res))
        else: self.eval_expr(s)

    def run_file(self, target):
        for c in (Path(target), Path(f"{target}.mydev"), ROOT_DIR / target, ROOT_DIR / f"{target}.mydev", ROOT_DIR / "scripts" / target, ROOT_DIR / "scripts" / f"{target}.mydev"):
            if c.is_file() and c.suffix == ".mydev":
                if not self.is_mod: self.ensure_dorisd()
                self.exec_block(c.read_text().splitlines()); return
        raise FileNotFoundError(f"Missing .mydev script: {target}")

if __name__ == "__main__":
    argv = [a for a in sys.argv[1:] if a not in ("--quiet", "-q")]
    quiet = len(argv) != len(sys.argv[1:])
    if not argv: sys.exit("Usage: mydev [--quiet] <SCRIPT> [args...] | --status | --reload | --stop")
    itp = MyDevInterpreter(argv[1:], quiet=quiet)
    if argv[0] == "--status": itp.ensure_dorisd(); print(json.dumps(itp.dorisd_cmd("sysra1n.audit"), indent=2))
    elif argv[0] == "--reload": itp.ensure_dorisd(); print(json.dumps(itp.dorisd_cmd("mod.reload"), indent=2))
    elif argv[0] == "--stop": subprocess.run(["pkill", "-f", "daemons/dorisd.py"]); SOCK_PATH.unlink(missing_ok=True); print("[mydev] dorisd stopped.")
    else: itp.run_file(argv[0])
