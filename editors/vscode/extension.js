const vscode = require("vscode");
const cp = require("child_process");
const path = require("path");
const { LanguageClient } = require("vscode-languageclient/node");
let client;
let output;
function executable(){return vscode.workspace.getConfiguration("luma").get("executable","luma");}
function run(command,args,cwd){
  return new Promise((resolve,reject)=>cp.execFile(executable(),[command,...args],{cwd,maxBuffer:4*1024*1024},(err,stdout,stderr)=>{
    if(err){reject(new Error((stderr||err.message||"LUMA command failed").trim()));return;}
    resolve({stdout,stderr});
  }));
}
async function activate(context){
  output=vscode.window.createOutputChannel("LUMA");context.subscriptions.push(output);
  const check=await new Promise(resolve=>cp.execFile(executable(),["--version"],(err,stdout,stderr)=>resolve({err,stdout,stderr})));
  if(check.err){const choice=await vscode.window.showErrorMessage("LUMA was not found. Install LUMA with 'pip install -e .' or configure luma.executable.", "Open Settings");if(choice)vscode.commands.executeCommand("workbench.action.openSettings","luma.executable");return;}
  output.appendLine((check.stdout||check.stderr).trim());
  const serverOptions={command:executable(),args:["lsp"],options:{cwd:vscode.workspace.workspaceFolders?.[0]?.uri.fsPath}};
  const clientOptions={documentSelector:[{scheme:"file",language:"luma"}],outputChannel:output};
  if(vscode.workspace.getConfiguration("luma").get("enableLanguageServer",true)){
    client=new LanguageClient("luma","LUMA Language Server",serverOptions,clientOptions);
    context.subscriptions.push({dispose:()=>client?.stop()});client.start();
  }
  context.subscriptions.push(
    vscode.commands.registerCommand("luma.runFile",async()=>{const f=vscode.window.activeTextEditor?.document.uri.fsPath;if(!f)return;const terminal=vscode.window.createTerminal("LUMA");terminal.show();terminal.sendText(executable()+" run "+JSON.stringify(f));}),
    vscode.commands.registerCommand("luma.format",()=>vscode.commands.executeCommand("editor.action.formatDocument")),
    vscode.commands.registerCommand("luma.checkProject",async()=>{try{const r=await run("lint",["."],vscode.workspace.workspaceFolders?.[0]?.uri.fsPath);output.appendLine(r.stdout||"LUMA: no issues found.");vscode.window.showInformationMessage("LUMA project check completed.");}catch(e){output.appendLine(String(e));vscode.window.showErrorMessage("LUMA project check found errors. See the LUMA output channel.");}}),
    vscode.commands.registerCommand("luma.restartServer",async()=>{if(client){await client.restart();vscode.window.showInformationMessage("LUMA Language Server restarted.");}}),
    vscode.commands.registerCommand("luma.debugFile",()=>{const f=vscode.window.activeTextEditor?.document.uri.fsPath;if(!f)return;const terminal=vscode.window.createTerminal("LUMA Debugger");terminal.show();terminal.sendText(executable()+" debug "+JSON.stringify(f));})
  );
}
async function deactivate(){if(client)await client.stop();}
module.exports={activate,deactivate};
