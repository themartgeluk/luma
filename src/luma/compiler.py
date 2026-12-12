"""Native LUMA compiler: shared frontend -> IR -> native VM bytecode -> C11 host executable."""
from __future__ import annotations

import sys
import json
import os
import re
import shutil
import subprocess
import sysconfig
import tempfile
from pathlib import Path

from .ir import IRModule, lower_program, optimize


class CompileError(Exception):
    pass


class CBackend:
    """Emit verified native VM instructions as a small C11 program."""

    OPCODES = {
        "PUSH_NIL": "LUMA_OP_PUSH_NIL",
        "PUSH_BOOL": "LUMA_OP_PUSH_BOOL",
        "PUSH_NUMBER": "LUMA_OP_PUSH_NUMBER",
        "PUSH_STRING": "LUMA_OP_PUSH_STRING",
        "NEW_LIST": "LUMA_OP_NEW_LIST",
        "LIST_APPEND": "LUMA_OP_LIST_APPEND",
        "NEW_OBJECT": "LUMA_OP_NEW_OBJECT",
        "SET_PROPERTY": "LUMA_OP_SET_PROPERTY",
        "GET_INDEX": "LUMA_OP_GET_INDEX",
        "SET_INDEX": "LUMA_OP_SET_INDEX",
        "MAKE_FUNCTION": "LUMA_OP_MAKE_FUNCTION",
        "DEFINE": "LUMA_OP_DEFINE",
        "LOAD": "LUMA_OP_LOAD",
        "STORE": "LUMA_OP_STORE",
        "POP": "LUMA_OP_POP",
        "DEFINE_LOCAL": "LUMA_OP_DEFINE_LOCAL",
        "LOAD_LOCAL": "LUMA_OP_LOAD_LOCAL",
        "STORE_LOCAL": "LUMA_OP_STORE_LOCAL",
        "CALL_USER": "LUMA_OP_CALL_USER",
        "CHECK_ARITY": "LUMA_OP_CHECK_ARITY",
        "BIND_ARG": "LUMA_OP_BIND_ARG",
        "ENTER_FUNCTION": "LUMA_OP_ENTER_FUNCTION",
        "RETURN": "LUMA_OP_RETURN",
        "NEGATE": "LUMA_OP_NEGATE",
        "NOT": "LUMA_OP_NOT",
        "TO_BOOL": "LUMA_OP_TO_BOOL",
        "ADD": "LUMA_OP_ADD",
        "SUBTRACT": "LUMA_OP_SUBTRACT",
        "MULTIPLY": "LUMA_OP_MULTIPLY",
        "DIVIDE": "LUMA_OP_DIVIDE",
        "REMAINDER": "LUMA_OP_REMAINDER",
        "POWER": "LUMA_OP_POWER",
        "EQUAL": "LUMA_OP_EQUAL",
        "NOT_EQUAL": "LUMA_OP_NOT_EQUAL",
        "LESS": "LUMA_OP_LESS",
        "LESS_EQUAL": "LUMA_OP_LESS_EQUAL",
        "GREATER": "LUMA_OP_GREATER",
        "GREATER_EQUAL": "LUMA_OP_GREATER_EQUAL",
        "AND": "LUMA_OP_AND",
        "OR": "LUMA_OP_OR",
        "PRINT": "LUMA_OP_PRINT",
        "GET_PROPERTY": "LUMA_OP_GET_PROPERTY",
        "CALL": "LUMA_OP_CALL",
        "JUMP": "LUMA_OP_JUMP",
        "JUMP_IF_FALSE": "LUMA_OP_JUMP_IF_FALSE",
        "LOOP_RESET": "LUMA_OP_LOOP_RESET",
        "LOOP_GUARD": "LUMA_OP_LOOP_GUARD",
        "REPEAT_INIT": "LUMA_OP_REPEAT_INIT",
        "REPEAT_TEST": "LUMA_OP_REPEAT_TEST",
        "REPEAT_DECREMENT": "LUMA_OP_REPEAT_DECREMENT",
        "HALT": "LUMA_OP_HALT",
    }
    NATIVE_BUILTINS = {"input", "length", "type", "number", "range", "clock"}

    BINARY = {
        "PLUS": "ADD", "MINUS": "SUBTRACT", "STAR": "MULTIPLY",
        "SLASH": "DIVIDE", "PERCENT": "REMAINDER", "POWER": "POWER",
        "EQ": "EQUAL", "NE": "NOT_EQUAL", "LT": "LESS", "LE": "LESS_EQUAL",
        "GT": "GREATER", "GE": "GREATER_EQUAL", "AND": "AND", "OR": "OR",
    }

    def __init__(self, module: IRModule, debug: bool = False):
        self.module = module
        self.debug = debug
        self.instructions: list[dict] = []
        self.scopes: list[dict[str, str]] = [{}]
        self.name_counter = 0
        self.loop_counter = 0
        self.loops: list[dict] = []
        self.function_depth = 0
        self.function_nodes: dict[str, object] = {}
        self.function_entries: dict[str, int] = {}
        self.function_calls: list[tuple[int, str]] = []
        self.function_value_refs: list[tuple[int, int]] = []
        self.function_descriptors: list[dict] = []
        self.function_bindings: dict[int, str] = {}

    def fail(self, node, message: str):
        raise CompileError(
            f"{self.module.source}:{node.line}:{node.column}: native compiler: {message}"
        )

    def emit(self, opcode: str, node=None, *, operand: int = 0,
             number: float = 0.0, text: str | None = None):
        if opcode not in self.OPCODES:
            raise CompileError(f"internal compiler error: unknown opcode {opcode}")
        self.instructions.append({
            "opcode": opcode,
            "operand": operand,
            "number": number,
            "text": text,
            "line": getattr(node, "line", 1),
        })
        return len(self.instructions) - 1

    def patch(self, index: int, target: int):
        self.instructions[index]["operand"] = target

    def internal_name(self, prefix: str) -> str:
        self.name_counter += 1
        return f"__luma_{prefix}_{self.name_counter}"

    def define_name(self, source_name: str, node) -> str:
        if source_name in self.scopes[-1]:
            self.fail(node, f"'{source_name}' is already defined in this scope")
        if not self.function_depth and source_name in self.function_nodes:
            self.fail(node, f"'{source_name}' conflicts with a function declaration")
        internal = self.internal_name(source_name)
        self.scopes[-1][source_name] = internal
        return internal

    def lookup(self, source_name: str, node) -> tuple[str, str]:
        for index in range(len(self.scopes) - 1, -1, -1):
            scope = self.scopes[index]
            if source_name in scope:
                return ("local" if self.function_depth and index > 0 else "global",
                        scope[source_name])
        self.fail(node, f"undefined variable '{source_name}'")

    def expression(self, node):
        if node.op == "literal":
            value = node.args[0]
            if value is None:
                self.emit("PUSH_NIL", node)
            elif isinstance(value, bool):
                self.emit("PUSH_BOOL", node, operand=1 if value else 0)
            elif isinstance(value, (int, float)):
                self.emit("PUSH_NUMBER", node, number=float(value))
            elif isinstance(value, str):
                self.emit("PUSH_STRING", node, text=value)
            else:
                self.fail(node, "unsupported literal type")
            return
        if node.op == "load":
            name = node.args[0]
            if name == "plugins":
                self.emit("LOAD", node, text="plugins")
            elif name in self.function_nodes and not any(name in scope for scope in self.scopes):
                self.emit("LOAD", node, text=name)
            elif name in self.NATIVE_BUILTINS and not any(name in scope for scope in self.scopes):
                self.emit("LOAD", node, text=name)
            else:
                scope, internal = self.lookup(name, node)
                self.emit("LOAD_LOCAL" if scope == "local" else "LOAD", node, text=internal)
            return
        if node.op == "unary":
            self.expression(node.children[0])
            op = {"MINUS": "NEGATE", "NOT": "NOT"}.get(node.args[0])
            if not op:
                self.fail(node, "unsupported unary operator")
            self.emit(op, node)
            return
        if node.op == "binary":
            source_op = node.args[0]
            if source_op == "AND":
                self.expression(node.children[0])
                false_jump = self.emit("JUMP_IF_FALSE", node, operand=-1)
                self.expression(node.children[1])
                self.emit("TO_BOOL", node)
                end_jump = self.emit("JUMP", node, operand=-1)
                self.patch(false_jump, len(self.instructions))
                self.emit("PUSH_BOOL", node, operand=0)
                self.patch(end_jump, len(self.instructions))
                return
            if source_op == "OR":
                self.expression(node.children[0])
                right_jump = self.emit("JUMP_IF_FALSE", node, operand=-1)
                self.emit("PUSH_BOOL", node, operand=1)
                end_jump = self.emit("JUMP", node, operand=-1)
                self.patch(right_jump, len(self.instructions))
                self.expression(node.children[1])
                self.emit("TO_BOOL", node)
                self.patch(end_jump, len(self.instructions))
                return
            self.expression(node.children[0])
            self.expression(node.children[1])
            op = self.BINARY.get(source_op)
            if not op:
                self.fail(node, "unsupported binary operator")
            self.emit(op, node)
            return
        if node.op == "list":
            self.emit("NEW_LIST", node)
            for item in node.children:
                self.expression(item)
                self.emit("LIST_APPEND", item)
            return
        if node.op == "object":
            self.emit("NEW_OBJECT", node)
            for key, value in zip(node.args, node.children):
                self.expression(value)
                self.emit("SET_PROPERTY", value, text=key)
            return
        if node.op == "index":
            self.expression(node.children[0])
            self.expression(node.children[1])
            self.emit("GET_INDEX", node)
            return
        if node.op == "property":
            self.expression(node.children[0])
            self.emit("GET_PROPERTY", node, text=node.args[0])
            return
        if node.op == "call":
            if not node.children:
                self.fail(node, "call expression has no callee")
            self.expression(node.children[0])
            for argument in node.children[1:]:
                self.expression(argument)
            self.emit("CALL", node, operand=len(node.children) - 1)
            return
        self.fail(node, f"expression '{node.op}' is not supported by the native VM")

    def block(self, node):
        self.scopes.append({})
        if self.function_depth:
            for child in node.children:
                if child.op == "function":
                    name, _ = child.args
                    self.function_bindings[id(child)] = self.define_name(name, child)
        for child in node.children:
            self.statement(child)
        self.scopes.pop()

    def statement(self, node):
        if node.op in ("define", "const"):
            name = self.define_name(node.args[0], node)
            self.expression(node.children[0])
            self.emit("DEFINE_LOCAL" if self.function_depth else "DEFINE", node, text=name)
            return
        if node.op == "assign":
            target = node.children[0]
            if target.op == "property":
                if node.args[0] != "EQUAL":
                    self.fail(node, "compound assignment to properties is not supported by the native VM")
                self.expression(target.children[0])
                self.expression(node.children[1])
                self.emit("SET_PROPERTY", node, text=target.args[0])
                self.emit("POP", node)
                return
            if target.op == "index":
                if node.args[0] != "EQUAL":
                    self.fail(node, "compound assignment to indexes is not supported by the native VM")
                self.expression(target.children[0])
                self.expression(target.children[1])
                self.expression(node.children[1])
                self.emit("SET_INDEX", node)
                return
            if target.op != "load":
                self.fail(node, "unsupported native VM assignment target")
            scope, name = self.lookup(target.args[0], node)
            store_op = "STORE_LOCAL" if scope == "local" else "STORE"
            load_op = "LOAD_LOCAL" if scope == "local" else "LOAD"
            op = node.args[0]
            if op == "EQUAL":
                self.expression(node.children[1])
                self.emit(store_op, node, text=name)
                return
            compound = {
                "PLUS_EQUAL": "ADD", "MINUS_EQUAL": "SUBTRACT",
                "STAR_EQUAL": "MULTIPLY", "SLASH_EQUAL": "DIVIDE",
                "POWER_EQUAL": "POWER",
            }.get(op)
            if not compound:
                self.fail(node, "unsupported compound assignment")
            self.emit(load_op, node, text=name)
            self.expression(node.children[1])
            self.emit(compound, node)
            self.emit(store_op, node, text=name)
            return
        if node.op == "print":
            self.expression(node.children[0])
            self.emit("PRINT", node)
            return
        if node.op == "evaluate":
            self.expression(node.children[0])
            self.emit("POP", node)
            return
        if node.op == "branch":
            count = node.args[0]
            end_jumps = []
            for index in range(count):
                condition, body = node.children[index * 2:index * 2 + 2]
                self.expression(condition)
                false_jump = self.emit("JUMP_IF_FALSE", condition, operand=-1)
                self.block(body)
                end_jumps.append(self.emit("JUMP", node, operand=-1))
                self.patch(false_jump, len(self.instructions))
            otherwise = node.children[-1]
            if otherwise.children:
                self.block(otherwise)
            end = len(self.instructions)
            for jump in end_jumps:
                self.patch(jump, end)
            return
        if node.op == "while":
            condition, body = node.children
            slot = len(self.loops)
            if slot >= 128:
                self.fail(node, "native VM supports at most 128 nested/sequential loop slots")
            self.emit("LOOP_RESET", node, operand=slot)
            start = len(self.instructions)
            self.expression(condition)
            exit_jump = self.emit("JUMP_IF_FALSE", condition, operand=-1)
            self.emit("LOOP_GUARD", node, operand=slot)
            loop = {"breaks": [], "continue_target": start, "continues": []}
            self.loops.append(loop)
            self.block(body)
            for jump in loop["continues"]:
                self.patch(jump, loop["continue_target"])
            self.emit("JUMP", node, operand=start)
            end = len(self.instructions)
            self.patch(exit_jump, end)
            for jump in loop["breaks"]:
                self.patch(jump, end)
            self.loops.pop()
            return
        if node.op == "repeat":
            count, body = node.children
            counter = self.internal_name("repeat")
            self.expression(count)
            self.emit("REPEAT_INIT", node, text=counter)
            start = len(self.instructions)
            self.emit("REPEAT_TEST", node, text=counter)
            exit_jump = self.emit("JUMP_IF_FALSE", node, operand=-1)
            loop = {"breaks": [], "continue_target": -1, "continues": []}
            self.loops.append(loop)
            self.block(body)
            decrement = len(self.instructions)
            loop["continue_target"] = decrement
            for jump in loop["continues"]:
                self.patch(jump, decrement)
            self.emit("REPEAT_DECREMENT", node, text=counter)
            self.emit("JUMP", node, operand=start)
            end = len(self.instructions)
            self.patch(exit_jump, end)
            for jump in loop["breaks"]:
                self.patch(jump, end)
            self.loops.pop()
            return
        if node.op == "return":
            if not self.function_depth:
                self.fail(node, "return can only be used inside a function")
            if node.children:
                self.expression(node.children[0])
                self.emit("RETURN", node, operand=1)
            else:
                self.emit("RETURN", node, operand=0)
            return
        if node.op == "function":
            name, params = node.args
            if self.function_depth:
                internal = self.function_bindings.get(id(node))
                if internal is None:
                    self.fail(node, "nested function declaration has no lexical binding")
                ref = self.emit("MAKE_FUNCTION", node, operand=-1, number=float(len(params)))
                descriptor_index = len(self.function_descriptors)
                self.function_value_refs.append((ref, descriptor_index))
                self.function_descriptors.append({
                    "name": name, "node": node,
                    "lexical_scopes": [dict(scope) for scope in self.scopes],
                })
                self.emit("DEFINE_LOCAL", node, text=internal)
            else:
                if name in self.scopes[0]:
                    self.fail(node, f"'{name}' conflicts with an existing global binding")
                ref = self.emit("MAKE_FUNCTION", node, operand=-1, number=float(len(params)))
                descriptor_index = len(self.function_descriptors)
                self.function_value_refs.append((ref, descriptor_index))
                self.function_descriptors.append({
                    "name": name, "node": node,
                    "lexical_scopes": [dict(self.scopes[0])],
                })
                self.emit("DEFINE", node, text=name)
            return
        if node.op in ("break", "continue"):
            if not self.loops:
                self.fail(node, f"{node.op} outside a loop")
            if node.op == "break":
                self.loops[-1]["breaks"].append(self.emit("JUMP", node, operand=-1))
            else:
                self.loops[-1]["continues"].append(
                    self.emit("JUMP", node, operand=self.loops[-1]["continue_target"])
                )
            return
        if node.op == "block":
            self.block(node)
            return
        self.fail(node, f"'{node.op}' is not supported by the native VM")

    @staticmethod
    def c_string(value: str) -> str:
        return json.dumps(value, ensure_ascii=True)

    def generate(self) -> str:
        for node in self.module.body:
            if node.op == "function":
                name, params = node.args
                if name in self.function_nodes:
                    self.fail(node, f"duplicate function '{name}'")
                if any(has_default for _, has_default in params):
                    self.fail(node, "default parameters are not supported by the native VM yet")
                self.function_nodes[name] = node
        for node in self.module.body:
            self.statement(node)
        self.emit("HALT")
        descriptor_index = 0
        while descriptor_index < len(self.function_descriptors):
            descriptor = self.function_descriptors[descriptor_index]
            node = descriptor["node"]
            params = node.args[1]
            if any(has_default for _, has_default in params):
                self.fail(node, "default parameters are not supported by the native VM yet")
            descriptor["entry"] = len(self.instructions)
            previous_scopes, previous_loops = self.scopes, self.loops
            self.scopes = [dict(scope) for scope in descriptor["lexical_scopes"]] + [{}]
            self.loops = []
            self.function_depth += 1
            self.emit("CHECK_ARITY", node, operand=len(params))
            for index, (parameter_name, _) in enumerate(params):
                internal = self.define_name(parameter_name, node)
                self.emit("BIND_ARG", node, operand=index, text=internal)
            self.emit("ENTER_FUNCTION", node)
            self.block(node.children[0])
            self.emit("RETURN", node, operand=0)
            self.function_depth -= 1
            self.scopes, self.loops = previous_scopes, previous_loops
            descriptor_index += 1
        for call_index, called_name in self.function_calls:
            if called_name not in self.function_entries:
                self.fail(self.module.body[0], f"undefined native function '{called_name}'")
            self.patch(call_index, self.function_entries[called_name])
        for instruction_index, target_index in self.function_value_refs:
            if target_index >= len(self.function_descriptors):
                self.fail(self.module.body[0], "invalid function descriptor reference")
            self.patch(instruction_index, self.function_descriptors[target_index]["entry"])
        lines = [
            "/* Generated by LUMA: bytecode executed by the native C11 VM. */",
            '#include "luma_vm.h"',
            "#include <stdio.h>",
            "",
            "static const LumaInstruction luma_program[] = {",
        ]
        for item in self.instructions:
            text = "NULL" if item["text"] is None else self.c_string(item["text"])
            length = 0 if item["text"] is None else len(item["text"].encode("utf-8"))
            lines.append(
                "    {%s, %d, %.17g, %s, %du, %d},"
                % (self.OPCODES[item["opcode"]], item["operand"],
                   item["number"], text, length, item["line"])
            )
        lines.extend([
            "};",
            "",
            "int luma_program_run(LumaRuntime *runtime) {",
            "    return luma_vm_execute(runtime, luma_program,",
            "                            sizeof(luma_program) / sizeof(luma_program[0]));",
            "}",
            "",
            "#ifndef LUMA_NO_MAIN",
            "int main(void) {",
            "    LumaRuntime *runtime = luma_runtime_new();",
            "    if (!runtime) return 70;",
            "    int status = luma_program_run(runtime);",
            "    const char *error = luma_runtime_error(runtime);",
            "    if (error) fprintf(stderr, \"%s\\n\", error);",
            "    luma_runtime_free(runtime);",
            "    return status;",
            "}",
            "#endif",
            "",
        ])
        return "\n".join(lines)


def find_c_compiler():
    for candidate in (os.environ.get("CC"), "clang", "gcc", "cc"):
        if candidate and shutil.which(candidate):
            return candidate
    raise CompileError(
        "No C compiler found. Install Clang or GCC and ensure 'cc', 'clang', or 'gcc' is on PATH."
    )


def native_runtime_dir() -> Path:
    source_root = Path(__file__).resolve().parents[2]
    candidates = [
        source_root / "native" / "runtime",
        Path(sys.executable).resolve().parent / "share" / "luma" / "native" / "runtime",
        Path(sysconfig.get_path("data")) / "share" / "luma" / "native" / "runtime",
    ]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.insert(0, Path(meipass) / "share" / "luma" / "native" / "runtime")
    for candidate in candidates:
        if (candidate / "luma_runtime.c").is_file() and (candidate / "luma_vm.c").is_file() and (candidate / "luma_stdlib.c").is_file():
            return candidate
    raise CompileError(
        "The LUMA native runtime sources are missing. Reinstall LUMA with native runtime "
        "support or use a complete source checkout."
    )


def compile_file(source_path, output=None, mode="debug", target="native"):
    if target != "native":
        raise CompileError(f"Unsupported target '{target}'. Only --target native is available.")
    path = Path(source_path).resolve()
    source = path.read_text(encoding="utf-8")
    from .lexer import lex
    from .parser import parse
    from .errors import LumaError
    from .type_checker import check_program

    try:
        program = parse(lex(source, str(path)), source, str(path))
        check_program(program, filename=str(path), source=source)
    except LumaError:
        raise
    try:
        module = optimize(lower_program(program, path.stem, str(path)), mode)
    except ValueError as exc:
        raise CompileError(f"{path}: native compiler: {exc}") from exc
    generated = CBackend(module, debug=(mode == "debug")).generate()
    compiler = find_c_compiler()
    suffix = ".exe" if os.name == "nt" else ""
    destination = Path(output) if output else Path("dist") / (path.stem + suffix)
    destination.parent.mkdir(parents=True, exist_ok=True)
    runtime_dir = native_runtime_dir()
    flags = ["-std=c11", "-Wall", "-Wextra"]
    flags += ["-O2", "-DNDEBUG"] if mode == "release" else ["-O0", "-g"]

    if mode == "debug":
        c_dir = destination.parent / ".luma"
        c_dir.mkdir(parents=True, exist_ok=True)
        c_file = c_dir / (destination.name + ".c")
        c_file.write_text(generated, encoding="utf-8")
        command = [
            compiler, *flags, "-I", str(runtime_dir), str(c_file),
            str(runtime_dir / "luma_vm.c"), str(runtime_dir / "luma_runtime.c"),
            str(runtime_dir / "luma_stdlib.c"),
            "-lm", "-o", str(destination.resolve()),
        ]
        result = subprocess.run(command, capture_output=True, text=True)
    else:
        with tempfile.TemporaryDirectory(prefix="luma-build-") as temp:
            c_file = Path(temp) / "program.c"
            c_file.write_text(generated, encoding="utf-8")
            command = [
                compiler, *flags, "-I", str(runtime_dir), str(c_file),
                str(runtime_dir / "luma_vm.c"), str(runtime_dir / "luma_runtime.c"),
                str(runtime_dir / "luma_stdlib.c"), "-lm", "-o", str(destination.resolve()),
            ]
            result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise CompileError(
            "Native VM compilation failed:\n" + (result.stderr.strip() or result.stdout.strip())
        )
    return destination.resolve()


def clean_build():
    path = Path("dist")
    if path.exists():
        import shutil as _shutil
        _shutil.rmtree(path)
    return path


def run_executable(name):
    path = Path(name)
    if not path.exists():
        candidate = Path("dist") / (
            name + (".exe" if os.name == "nt" and not name.endswith(".exe") else "")
        )
        if candidate.exists():
            path = candidate
    if not path.exists():
        raise CompileError(
            f"Executable not found: {name}. Build it first with 'luma build'."
        )
    return subprocess.run([str(path.resolve())]).returncode
