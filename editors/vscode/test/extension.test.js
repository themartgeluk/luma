"use strict";

const assert = require("node:assert/strict");
const Module = require("node:module");
const path = require("node:path");
const test = require("node:test");

test("Run File and Debug File preserve Windows paths without shell interpolation", async () => {
  const commands = new Map();
  const terminals = [];
  const file = "C:\\Users\\Name & Co\\Project's Files\\main.luma";
  const executable = "C:\\Program Files\\LUMA\\luma.exe";
  const cwd = "C:\\Users\\Name & Co\\Project's Files";
  const vscode = {
    window: {
      activeTextEditor: { document: { uri: { fsPath: file } } },
      createOutputChannel: () => ({ appendLine() {}, dispose() {} }),
      showErrorMessage: async () => undefined,
      showInformationMessage: async () => undefined,
      createTerminal(options) {
        terminals.push(options);
        return { show() {} };
      },
    },
    workspace: {
      workspaceFolders: [{ uri: { fsPath: cwd } }],
      getConfiguration: () => ({
        get: (key, fallback) => key === "executable" ? executable : fallback,
      }),
    },
    commands: {
      registerCommand(name, callback) {
        commands.set(name, callback);
        return { dispose() {} };
      },
      executeCommand: async () => undefined,
    },
  };
  const childProcess = {
    execFile(_executable, _args, optionsOrCallback, maybeCallback) {
      const callback = typeof optionsOrCallback === "function" ? optionsOrCallback : maybeCallback;
      callback(null, "LUMA 1.2.0", "");
    },
  };
  class LanguageClient {
    async start() {}
    async stop() {}
    async restart() {}
  }

  const originalLoad = Module._load;
  const extensionPath = path.resolve(__dirname, "..", "extension.js");
  delete require.cache[extensionPath];
  Module._load = function (request, parent, isMain) {
    if (request === "vscode") return vscode;
    if (request === "child_process") return childProcess;
    if (request === "vscode-languageclient/node") return { LanguageClient };
    return originalLoad.call(this, request, parent, isMain);
  };

  try {
    const extension = require(extensionPath);
    await extension.activate({ subscriptions: [] });
    commands.get("luma.runFile")();
    commands.get("luma.debugFile")();

    assert.equal(terminals.length, 2);
    assert.deepEqual(terminals[0], {
      name: "LUMA",
      shellPath: executable,
      shellArgs: ["run", file],
      cwd,
    });
    assert.deepEqual(terminals[1], {
      name: "LUMA Debugger",
      shellPath: executable,
      shellArgs: ["debug", file],
      cwd,
    });
  } finally {
    Module._load = originalLoad;
    delete require.cache[extensionPath];
  }
});
