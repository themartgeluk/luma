(() => {
  "use strict";
  const repo = "themartgeluk/luma";
  const branch = "phase-29-download-website";
  const raw = path => `https://raw.githubusercontent.com/${repo}/${branch}/${path}`;
  const groups = [
    ["Language reference", [
      ["docs/language-reference/index.md","Language reference overview"],
      ["docs/language-reference/lexical-structure.md","Lexical structure"],
      ["docs/language-reference/expressions.md","Expressions and operators"],
      ["docs/language-reference/declarations-and-types.md","Declarations and types"],
      ["docs/language-reference/statements.md","Statements and control flow"],
      ["docs/language-reference/functions.md","Functions"],
      ["docs/language-reference/collections.md","Collections and objects"],
      ["docs/language-reference/custom-types.md","Structs, enums and interfaces"],
      ["docs/language-reference/modules.md","Modules and imports"],
      ["docs/language-reference/errors.md","Errors and exceptions"],
      ["docs/language-reference/builtins.md","Global built-ins"],
      ["docs/language-reference/standard-library.md","Standard library reference"],
      ["docs/language-reference/stdlib-math.md","std.math"],
      ["docs/language-reference/stdlib-strings.md","std.strings"],
      ["docs/language-reference/stdlib-json.md","std.json"],
      ["docs/language-reference/stdlib-files.md","std.files"],
      ["docs/language-reference/stdlib-dates.md","std.dates"],
      ["docs/language-reference/stdlib-random.md","std.random"],
      ["docs/language-reference/stdlib-system.md","std.system"],
      ["docs/language-reference/stdlib-collections.md","std.collections and std.lists"],
      ["docs/language-reference/stdlib-ai.md","std.ai"],
      ["docs/language-reference/stdlib-data.md","std.data"],
      ["docs/language-reference/stdlib-ml.md","std.ml"],
      ["docs/language-reference/stdlib-vectors.md","std.vectors"],
      ["docs/language-reference/compatibility.md","Feature compatibility"]
    ]],
    ["Start here", [
      ["README.md","LUMA overview"],["docs/install/installation.md","Installation"],["docs/install/supported-platforms.md","Supported platforms"],["docs/install/windows.md","Windows"],["docs/install/macos.md","macOS"],["docs/install/macos-pkg.md","macOS package"],["docs/install/linux.md","Linux"],["docs/install/troubleshooting.md","Installation troubleshooting"],["docs/install/updating.md","Updating LUMA"],["docs/install/uninstalling.md","Uninstalling LUMA"],["docs/install/distribution-architecture.md","Distribution architecture"]
    ]],
    ["Website and community", [
      ["docs/website/overview.md","Website architecture"],["docs/website/downloads.md","Downloads and releases"],["docs/website/forum.md","Community forum"],["docs/website/accounts-and-security.md","Accounts and security"],["docs/website/api-reference.md","Forum API reference"],["docs/website/database-schema.md","Forum database"],["docs/website/deployment.md","Deployment and configuration"],["docs/website/troubleshooting.md","Website troubleshooting"]
    ]],
    ["Language guide", [
      ["docs/language-overview.md","Language overview"],["docs/syntax.md","Syntax"],["docs/types.md","Types"],["docs/control-flow.md","Control flow"],["docs/functions.md","Functions"],["docs/structs-and-enums.md","Structs and enums"],["docs/pattern-matching.md","Pattern matching"],["docs/functional-programming.md","Functional programming"],["docs/advanced-language.md","Advanced language features"],["docs/error-handling.md","Error handling"],["docs/errors.md","Error reference"],["docs/diagnostics.md","Diagnostics"],["docs/imports.md","Imports"],["docs/modules.md","Modules"],["docs/standard-library.md","Standard library"],["docs/interfaces.md","Interfaces"],["docs/filesystem.md","Filesystem"]
    ]],
    ["Command-line tools", [
      ["docs/tooling/overview.md","Developer tools and REPL"],["docs/tooling/formatter.md","Formatter"],["docs/tooling/linter.md","Linter"],["docs/tooling/language-server.md","Language Server Protocol"],["docs/tooling/debugger.md","Debugger"],["docs/tooling/documentation.md","API documentation generator"],["docs/tooling/vscode.md","VS Code integration"],["docs/project-structure.md","Project structure"],["docs/dependency-management.md","Dependency management"],["docs/package-manager.md","LPM package manager"],["docs/package-format.md","Package format"]
    ]],
    ["Studio and desktop UI", [
      ["studio/README.md","LUMA Studio"],["docs/ui/introduction.md","UI introduction"],["docs/ui/architecture.md","UI architecture"],["docs/ui/components.md","Components"],["docs/ui/layouts.md","Layouts"],["docs/ui/state.md","Reactive state"],["docs/ui/syntax.md","UI syntax"],["docs/ui/desktop.md","Desktop applications"],["docs/ui/mobile.md","Mobile status and limits"],["docs/ui/installation.md","UI installation"],["docs/ui/packaging.md","UI packaging"],["docs/ui/examples.md","UI examples"]
    ]],
    ["Web and backend", [
      ["docs/web/overview.md","LUMA Web overview"],["docs/web/page-document-options.md","Page document options and inline styles"],["docs/web/design-tokens-and-themes.md","Design tokens and themes"],["docs/web/reusable-components.md","Reusable components"],["docs/web/browser-runtime.md","Browser runtime"],["docs/web/getting-started.md","Web getting started"],["docs/web/routing.md","Routing"],["docs/web/templates.md","Templates"],["docs/web/components.md","Web components"],["docs/web/styling.md","Styling"],["docs/web/backend.md","Backend and APIs"],["docs/web/database.md","Database"],["docs/web/deployment.md","Deployment"],["docs/server/overview.md","LUMA Server"]
    ]],
    ["AI, data and machine learning", [
      ["docs/ai/overview.md","LUMA AI overview"],["docs/ai/providers.md","AI providers"],["docs/ai/security.md","AI security"],["docs/ai/data-science.md","Data science"],["docs/ai/machine-learning.md","Machine learning"],["docs/ai/vectors.md","Vector search"]
    ]],
    ["Games and graphics", [
      ["docs/game/introduction.md","LUMA Engine"],["docs/game/syntax.md","Game syntax"],["docs/game/objects-scenes.md","Objects and scenes"],["docs/game/rendering.md","Rendering"],["docs/game/input-audio.md","Input and audio"],["docs/game/cli-platforms.md","Game platform support"]
    ]],
    ["Compiler and runtime internals", [
      ["docs/architecture.md","Architecture"],["docs/compiler/architecture.md","Compiler architecture"],["docs/compiler/intermediate-representation.md","Intermediate representation"],["docs/compiler/optimization.md","Optimization"],["docs/compiler/targets.md","Compiler targets"],["docs/compiler/native-backend.md","Native backend"],["docs/compiler/memory-management.md","Memory management"],["docs/async-design.md","Async design"],["docs/native-function-vm-design.md","Native function VM design"],["docs/native-collections-vm-design.md","Native collections VM design"],["docs/function-values-and-closures-vm-design.md","Function values and closures"],["docs/native-runtime-unification-phase23.md","Native runtime design"]
    ]],
    ["Packages, plugins and registry", [
      ["docs/plugin-ecosystem.md","Plugin ecosystem status"],["docs/plugin-manifest.md","Plugin manifest"],["docs/native-plugin-api.md","Native plugin API"],["docs/registry.md","Package registry"],["docs/phase18-plugin-readiness.md","Plugin readiness notes"]
    ]],
    ["Security, quality and project policy", [
      ["docs/security.md","Security guide"],["docs/security-model.md","Security model"],["docs/reliability.md","Reliability"],["docs/quality-engineering.md","Quality engineering"],["docs/release-policy.md","Release policy"],["docs/install/troubleshooting.md","Troubleshooting"],["docs/phase25-language-feature-reconciliation.md","Language feature reconciliation"],["docs/engineering-audit-phase17.md","Engineering audit"],["docs/compiler/benchmarks.md","Compiler benchmarks"]
    ]]
  ];
  const all = groups.flatMap(([group,items]) => items.map(([path,label]) => ({group,path,label})));
  const nav = document.getElementById("docs-nav");
  const content = document.getElementById("docs-content");
  const search = document.getElementById("docs-search");
  const searchCount = document.getElementById("search-count");
  const params = new URLSearchParams(location.search);
  let current = "";
  let cache = new Map();

  function esc(value) { return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
  function slug(value) { return value.toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,""); }
  function staticDocUrl(path) { return `reference/${path.replace(/\.md$/i, ".html")}`; }
  function renderNav(filter="") {
    const term=filter.trim().toLowerCase();
    const visible=all.filter(x => !term || (x.label+" "+x.path+" "+x.group).toLowerCase().includes(term));
    nav.innerHTML=groups.map(([group]) => {
      const items=visible.filter(x=>x.group===group);
      if(!items.length)return "";
      return `<section class="docs-nav-group"><h2>${esc(group)}</h2><ul>${items.map(x=>`<li><a href="${esc(staticDocUrl(x.path))}" data-doc="${esc(x.path)}" class="${x.path===current?"current":""}">${esc(x.label)}</a></li>`).join("")}</ul></section>`;
    }).join("") || '<p class="docs-no-results">No matching pages. Try another search.</p>';
    searchCount.textContent=term?`${visible.length} page${visible.length===1?"":"s"}`:"";
  }
  function inline(text) {
    let s=esc(text);
    s=s.replace(/\x60([^\x60]+)\x60/g,"<code>$1</code>");
    s=s.replace(/!\[([^\]]*)\]\(([^)]+)\)/g,'<span class="docs-image-note">Image: $1</span>');
    s=s.replace(/\[([^\]]+)\]\(([^)]+)\)/g,(m,label,target)=>{
      const clean=target.replace(/&amp;/g,"&");
      if(/^https?:\/\//i.test(clean)) return `<a href="${esc(clean)}" target="_blank" rel="noopener noreferrer">${label} ↗</a>`;
      if(clean.startsWith("#")) return `<a href="${esc(clean)}">${label}</a>`;
      if(clean.endsWith(".md")) {
        const path=resolveMarkdownPath(current,clean);
        if(all.some(x=>x.path===path)) return `<a href="${esc(staticDocUrl(path))}">${label}</a>`;
        return `<a href="https://github.com/${repo}/blob/${branch}/${esc(path)}" target="_blank" rel="noopener noreferrer">${label} ↗</a>`;
      }
      return `<a href="https://github.com/${repo}/blob/${branch}/docs/${esc(clean.replace(/^\.\//,""))}" target="_blank" rel="noopener noreferrer">${label} ↗</a>`;
    });
    s=s.replace(/\*\*([^*]+)\*\*/g,"<strong>$1</strong>");
    s=s.replace(/(^|[^*])\*([^*]+)\*(?!\*)/g,"$1<em>$2</em>");
    return s;
  }
  function resolveMarkdownPath(from,target) {
    const stack=from.split("/"); stack.pop();
    for(const part of target.split("/")) {
      if(!part||part===".")continue;
      if(part==="..")stack.pop(); else stack.push(part);
    }
    return stack.join("/");
  }
  function renderMarkdown(md) {
    const lines=md.replace(/\r/g,"").split("\n");
    const out=[]; let i=0;
    while(i<lines.length) {
      const line=lines[i];
      if(!line.trim()){i++;continue;}
      if(/^\x60{3,}|^~{3,}/.test(line)) {
        const marker=line.trim().slice(0,3); const lang=line.trim().slice(3).trim();
        i++;const code=[];while(i<lines.length&&!lines[i].trim().startsWith(marker)){code.push(lines[i++]);}i++;
        out.push(`<div class="docs-code"><div class="docs-code-head">${esc(lang||"Code")}<button type="button" class="copy-code">Copy</button></div><pre><code>${esc(code.join("\n"))}</code></pre></div>`);continue;
      }
      if(/^#{1,6}\s/.test(line)) {
        const n=line.match(/^#+/)[0].length;const value=line.replace(/^#{1,6}\s+/,"").replace(/\s+#+\s*$/,"");const id=slug(value);
        out.push(`<h${n} id="${id}">${inline(value)}<a class="heading-anchor" href="#${id}" aria-label="Link to this section">¶</a></h${n}>`);i++;continue;
      }
      if(/^\s*[-*+]\s+/.test(line)||/^\s*\d+\.\s+/.test(line)) {
        const ordered=/^\s*\d+\.\s+/.test(line);const tag=ordered?"ol":"ul";const items=[];
        while(i<lines.length&&(/^\s*[-*+]\s+/.test(lines[i])||/^\s*\d+\.\s+/.test(lines[i]))) {items.push("<li>"+inline(lines[i].replace(/^\s*(?:[-*+]\s+|\d+\.\s+)/,""))+"</li>");i++;}
        out.push(`<${tag}>${items.join("")}</${tag}>`);continue;
      }
      if(/^\s*>/.test(line)) {const q=[];while(i<lines.length&&/^\s*>/.test(lines[i]))q.push(lines[i++].replace(/^\s*>\s?/,""));out.push(`<blockquote>${q.map(x=>`<p>${inline(x)}</p>`).join("")}</blockquote>`);continue;}
      if(line.trim().startsWith("|")&&i+1<lines.length&&/^\s*\|?\s*:?-{3,}/.test(lines[i+1])) {
        const parseRow=s=>s.trim().replace(/^\||\|$/g,"").split("|").map(x=>x.trim());
        const headers=parseRow(line);i+=2;const rows=[];
        while(i<lines.length&&lines[i].trim().startsWith("|")){rows.push(parseRow(lines[i++]));}
        out.push(`<div class="docs-table-wrap"><table><thead><tr>${headers.map(x=>`<th>${inline(x)}</th>`).join("")}</tr></thead><tbody>${rows.map(row=>`<tr>${headers.map((_,j)=>`<td>${inline(row[j]||"")}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);continue;
      }
      if(/^---+$/.test(line.trim())){out.push("<hr>");i++;continue;}
      if(/^</.test(line.trim())) {out.push(`<pre class="docs-raw">${esc(line)}</pre>`);i++;continue;}
      const p=[line.trim()];i++;
      while(i<lines.length&&lines[i].trim()&&!/^#{1,6}\s/.test(lines[i])&&!/^\x60{3,}/.test(lines[i])&&!/^\s*[-*+]\s+/.test(lines[i])&&!/^\s*\d+\.\s+/.test(lines[i])&&!/^\s*>/.test(lines[i])&&!/^---+$/.test(lines[i].trim()))p.push(lines[i++].trim());
      out.push("<p>"+inline(p.join(" "))+"</p>");
    }
    return out.join("\n");
  }
  function showWelcome() {
    content.innerHTML=`<div class="docs-welcome"><p class="kicker">LUMA documentation · 1.3.0</p><h1>Welcome to LUMA.</h1><p class="docs-lead">Everything you need to install LUMA, learn the language, build applications, use the toolchain and understand the runtime.</p><div class="docs-start-grid">
      <a href="reference/docs/install/installation.html"><strong>Install LUMA</strong><span>Choose your operating system and get set up.</span></a>
      <a href="reference/docs/language-overview.html"><strong>Learn the language</strong><span>Start with syntax, types, functions and control flow.</span></a>
      <a href="reference/docs/tooling/overview.html"><strong>Use the tools</strong><span>Explore the REPL, formatter, linter, debugger and LSP.</span></a>
      <a href="reference/studio/README.html"><strong>LUMA Studio</strong><span>Set up the desktop IDE and learn its current features.</span></a>
      <a href="reference/docs/ui/introduction.html"><strong>Build desktop UI</strong><span>Create native desktop interfaces with LUMA UI.</span></a>
      <a href="reference/docs/ai/overview.html"><strong>Explore LUMA AI</strong><span>Chat, embeddings, data tools and CPU machine learning.</span></a>
    </div><h2>Browse by subject</h2><p>The navigation on the left contains the complete documentation catalogue from the LUMA repository. Use search to filter pages by title, topic or path.</p><div class="docs-callout"><strong>Documentation accuracy</strong><p>Some pages are design notes, historical phase records or describe planned capabilities. Each page is shown from the repository as written; check its status and limitations before relying on a feature. The Studio, UI, compiler and platform guides document known boundaries as well as implemented functionality.</p></div></div>`;
  }
  async function loadDoc(path) {
    const item=all.find(x=>x.path===path);
    if(!item){showWelcome();return;}
    current=path;renderNav(search.value);
    content.innerHTML='<p class="docs-loading">Loading this page…</p>';
    try {
      let md=cache.get(path);
      if(!md){const response=await fetch(raw(path),{headers:{Accept:"text/plain"}});if(!response.ok)throw new Error(`The source returned HTTP ${response.status}.`);md=await response.text();cache.set(path,md);}
      const title=item.label;
      content.innerHTML=`<div class="docs-breadcrumb"><a href="docs.html">Documentation</a><span>/</span><span>${esc(item.group)}</span></div><div class="docs-document-title"><p class="kicker">${esc(item.group)}</p><h1>${esc(title)}</h1><a class="source-link" href="https://github.com/${repo}/blob/${branch}/${path}" target="_blank" rel="noreferrer">View source ↗</a></div><div class="markdown-body">${renderMarkdown(md)}</div>`;
      document.title=`${title} — LUMA Documentation`;
      document.getElementById("docs-source-note").textContent=`Source: ${path}`;
      history.replaceState(null,"",`docs.html?doc=${encodeURIComponent(path)}`);
      document.querySelectorAll(".copy-code").forEach(button=>button.addEventListener("click",async()=>{
        const code=button.closest(".docs-code").querySelector("pre code").textContent;
        try{await navigator.clipboard.writeText(code);button.textContent="Copied";}catch{button.textContent="Select and copy";}setTimeout(()=>button.textContent="Copy",1600);
      }));
      content.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener("click",e=>{const target=content.querySelector(a.getAttribute("href"));if(target){e.preventDefault();target.scrollIntoView();}}));
    } catch(error) {
      content.innerHTML=`<div class="docs-error"><h1>Could not load this page</h1><p>${esc(error.message)}</p><p>The page is stored in the LUMA GitHub repository. Check your connection or open the source directly.</p><a href="https://github.com/${repo}/blob/${branch}/${path}" target="_blank" rel="noreferrer">Open source on GitHub ↗</a></div>`;
    }
    document.querySelector(".docs-sidebar").classList.remove("is-open");
    const toggle=document.getElementById("docs-sidebar-toggle");if(toggle)toggle.setAttribute("aria-expanded","false");
  }
  nav.addEventListener("click",event=>{const link=event.target.closest("[data-doc]");if(link){event.preventDefault();loadDoc(link.dataset.doc);}});
  search.addEventListener("input",()=>renderNav(search.value));
  document.getElementById("docs-search-form").addEventListener("submit",event=>event.preventDefault());
  const toggle=document.getElementById("docs-sidebar-toggle");
  toggle.addEventListener("click",()=>{const open=!document.querySelector(".docs-sidebar").classList.contains("is-open");document.querySelector(".docs-sidebar").classList.toggle("is-open",open);toggle.setAttribute("aria-expanded",String(open));});
  document.querySelectorAll(".menu-toggle").forEach(button=>button.addEventListener("click",()=>{const navEl=document.querySelector(".main-nav");const open=button.getAttribute("aria-expanded")!=="true";button.setAttribute("aria-expanded",String(open));navEl.classList.toggle("nav-open",open);}));
  renderNav();
  const initial=params.get("doc");
  if(initial&&all.some(x=>x.path===initial))loadDoc(initial);else showWelcome();
})();