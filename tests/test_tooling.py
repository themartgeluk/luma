from __future__ import annotations
import io, json, tempfile, unittest
from pathlib import Path
from luma.tooling import format_source, lint_source, LanguageServer, docs_main, debug_main
from luma.cli import compile_source
from luma.interpreter import Interpreter

class ToolingTests(unittest.TestCase):
    def test_formatter_normalizes_spacing_indentation_and_is_stable(self):
        source='let name="Alex"\nif name\n  say "Hello"\nend\n'
        formatted=format_source(source)
        self.assertIn('let name = "Alex"',formatted)
        self.assertIn('    say "Hello"',formatted)
        self.assertEqual(format_source(formatted),formatted)
        self.assertIn("2 ** 3",format_source("say 2**3"))
        self.assertIn("say - 1",format_source("say -1"))
    def test_formatter_preserves_comments_and_strings(self):
        source='# heading\nlet text="a=b # c" # note\nsay text\n'
        result=format_source(source)
        self.assertIn('# heading',result);self.assertIn('"a=b # c"',result);self.assertIn('# note',result)
    def test_formatter_leaves_multiline_strings_untouched(self):
        source='say """first line\n  keep   spacing\nlast line"""\n'
        self.assertEqual(format_source(source),source)
    def test_linter_detects_unused_and_division_by_zero(self):
        issues=lint_source('let unused = 1\nsay 4 / 0')
        rules={x["rule"] for x in issues}
        self.assertIn("unused-variable",rules);self.assertIn("division-by-zero",rules)
    def test_linter_handles_malformed_input(self):
        issues=lint_source('function broken(\n')
        self.assertTrue(issues);self.assertEqual(issues[0]["severity"],"error")
    def test_lsp_initialize_and_completion(self):
        server=LanguageServer();result=server.request("initialize",{},lambda x:None)
        self.assertIn("completionProvider",result["capabilities"])
        uri="file:///test.luma";server.documents[uri]='function greet(name)\n return "Hello, {name}"\nend\nsay gr'
        completion=server.request("textDocument/completion",{"textDocument":{"uri":uri}},lambda x:None)
        labels={x["label"] for x in completion["items"]}
        self.assertIn("greet",labels);self.assertIn("say",labels)
    def test_lsp_definition_hover_references_and_rename(self):
        server=LanguageServer();uri="file:///test.luma";server.documents[uri]='/// Greets someone.\nfunction greet(name)\n return name\nend\nsay greet("A")'
        pos={"line":4,"character":6}
        definition=server.request("textDocument/definition",{"textDocument":{"uri":uri},"position":pos},lambda x:None)
        self.assertEqual(definition["range"]["start"]["line"],1)
        hover=server.request("textDocument/hover",{"textDocument":{"uri":uri},"position":pos},lambda x:None)
        self.assertIn("Greets someone",hover["contents"]["value"])
        rename=server.request("textDocument/rename",{"textDocument":{"uri":uri},"position":pos,"newName":"welcome"},lambda x:None)
        self.assertGreaterEqual(len(rename["changes"][uri]),2)
    def test_lsp_document_symbols_and_formatting(self):
        server=LanguageServer();uri="file:///test.luma";server.documents[uri]='function greet(name)\n say name\nend'
        symbols=server.request("textDocument/documentSymbol",{"textDocument":{"uri":uri}},lambda x:None)
        self.assertEqual(symbols[0]["name"],"greet")
        edits=server.request("textDocument/formatting",{"textDocument":{"uri":uri}},lambda x:None)
        self.assertIn("newText",edits[0])
    def test_lsp_diagnostics_survive_incomplete_input(self):
        server=LanguageServer();uri="file:///test.luma";server.documents[uri]='function half('
        emitted=[];server.publish(uri,emitted.append)
        self.assertEqual(emitted[0]["method"],"textDocument/publishDiagnostics")
        self.assertEqual(len(emitted[0]["params"]["diagnostics"]),1)
    def test_linter_ignore_directive_and_code_action(self):
        source="# luma: ignore unused-variable\nlet unused = 1"
        self.assertNotIn("unused-variable",{x["rule"] for x in lint_source(source)})
        server=LanguageServer();uri="file:///test.luma";server.documents[uri]="let unused = 1"
        diagnostic={"code":"unused-variable","range":{"start":{"line":0,"character":4}}}
        actions=server.request("textDocument/codeAction",{"textDocument":{"uri":uri},"context":{"diagnostics":[diagnostic]}},lambda x:None)
        self.assertEqual(len(actions),1)
        self.assertIn("# luma: ignore unused-variable",actions[0]["edit"]["changes"][uri][0]["newText"])
    def test_lsp_stdio_protocol(self):
        server=LanguageServer()
        msg=json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}).encode()
        stream=io.BytesIO(b"Content-Length: "+str(len(msg)).encode()+b"\r\n\r\n"+msg)
        output=io.BytesIO();server.serve(stream,output)
        raw=output.getvalue().split(b"\r\n\r\n",1)[1]
        self.assertEqual(json.loads(raw)["id"],1)
    def test_debug_trace_hook_pauses_at_real_statements(self):
        seen=[];source='let x = 1\nset x += 2\nsay x'
        interpreter=Interpreter(output=lambda x:None,source=source,filename="debug.luma",trace_hook=lambda node,vm:seen.append((type(node).__name__,node.line)))
        interpreter.run(compile_source(source,"debug.luma"))
        self.assertEqual([x[1] for x in seen],[1,2,3])
    def test_vscode_extension_manifest_and_grammar_are_valid_json(self):
        import json
        root=Path(__file__).parent.parent/"editors/vscode"
        manifest=json.loads((root/"package.json").read_text())
        grammar=json.loads((root/"syntaxes/luma.tmLanguage.json").read_text())
        self.assertEqual(manifest["displayName"],"LUMA Language Support")
        self.assertIn("luma.runFile",[x["command"] for x in manifest["contributes"]["commands"]])
        self.assertEqual(grammar["scopeName"],"source.luma")
        keyword_pattern=grammar["repository"]["keywords"]["patterns"][0]["match"]
        operator_pattern=grammar["repository"]["operators"]["patterns"][0]["match"]
        for keyword in ("struct","enum","match","case","interface","implements","try","catch","finally","throw"):
            self.assertIn(keyword,keyword_pattern)
        self.assertIn("->",operator_pattern)
        self.assertIn("\\\\|",operator_pattern)
        self.assertIn("\\\\?",operator_pattern)
    def test_lsp_applies_multiple_incremental_changes_in_order(self):
        server=LanguageServer();uri="file:///incremental.luma";server.documents[uri]="say 1"
        server.request("textDocument/didChange",{"textDocument":{"uri":uri},"contentChanges":[
            {"range":{"start":{"line":0,"character":4},"end":{"line":0,"character":5}},"text":"2"},
            {"range":{"start":{"line":0,"character":4},"end":{"line":0,"character":5}},"text":"3"}
        ]},lambda x:None)
        self.assertEqual(server.documents[uri],"say 3")
    def test_interactive_debugger_breakpoint_pauses_real_execution(self):
        from contextlib import redirect_stdout
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"debug.luma"
            path.write_text("let value = 1\nset value += 1\nsay value")
            output=io.StringIO()
            with patch("builtins.input",side_effect=["break 2","continue","vars","continue"]),redirect_stdout(output):
                result=debug_main([str(path)])
            self.assertEqual(result,0)
            self.assertIn("Paused at",output.getvalue())
            self.assertIn("value",output.getvalue())
            self.assertIn("2",output.getvalue())
    def test_docs_generator_outputs_documented_symbols(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"main.luma").write_text('/// Greets by name.\nfunction greet(name)\n return name\nend')
            result=docs_main([str(root),"--output",str(root/"site")])
            page=(root/"site/index.html").read_text()
            self.assertIn("Greets by name.",page);self.assertIn("greet",page);self.assertEqual(result,0)

if __name__=="__main__":unittest.main()
