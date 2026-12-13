(() => {
  const $ = (s, root=document) => root.querySelector(s);
  const $$ = (s, root=document) => [...root.querySelectorAll(s)];
  const state = { user:null,categories:[],category:"",sort:"latest",query:"",authMode:"login",pendingVerificationEmail:"",resetToken:"" };
  const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const api = async (path, options={}) => {
    let response;
    try {
      response = await fetch("/api/"+path,{...options,headers:{"content-type":"application/json",...(options.headers||{})},credentials:"same-origin"});
    } catch (error) {
      throw new Error("Could not reach the forum server. Check your connection and try again.");
    }
    const raw = await response.text();
    let data = null;
    try { data = raw ? JSON.parse(raw) : {}; } catch {}
    if (!data || typeof data !== "object" || Array.isArray(data)) {
      throw new Error("The forum server returned an invalid response (HTTP "+response.status+"). Please try again later.");
    }
    if(!response.ok) throw new Error(data.error || "The server returned HTTP "+response.status+".");
    return data;
  };
  const date = value => { const d=new Date(value+"Z"); return Number.isNaN(d.getTime())?"":d.toLocaleDateString(undefined,{day:"numeric",month:"short",year:"numeric"}); };
  function message(text){$("#forum-message").textContent=text||"";}
  function showModal(id){$("#"+id).hidden=false;document.body.classList.add("modal-open");}
  function hideModals(){ $$(".forum-modal").forEach(x=>x.hidden=true);document.body.classList.remove("modal-open"); }
  function auth(mode){
    state.authMode=mode;
    const register=mode==="register",forgot=mode==="forgot",reset=mode==="reset";
    $("#auth-title").textContent=register?"Create your account":forgot?"Reset your password":reset?"Choose a new password":"Welcome back";
    $("#register-fields").hidden=!register;$("#forgot-fields").hidden=!forgot;$("#reset-fields").hidden=!reset;
    $("#identifier-label").hidden=register||forgot||reset;$("#password-label").hidden=forgot||reset;
    $("#auth-form").hidden=false;$("#verification-notice").hidden=true;
    $("#auth-switch").hidden=register||forgot||reset;$("#forgot-switch").hidden=register||forgot||reset;
    $("#auth-submit").textContent=register?"Create account":forgot?"Send reset link":reset?"Save new password":"Log in";
    $("#auth-form").querySelector('[name="password"]').required=!forgot&&!reset;
    $("#auth-form").querySelector('[name="reset-email"]').required=forgot;
    $("#auth-form").querySelector('[name="new-password"]').required=reset;
    $("#auth-error").textContent="";
    if(register)$("#auth-switch").innerHTML='Already registered? <button type="button" data-auth="login">Log in</button>';
    else if(!forgot&&!reset)$("#auth-switch").innerHTML='New to LUMA? <button type="button" data-auth="register">Create an account</button>';
    showModal("auth-modal");
  }
  function renderAccount(){const area=$("#account-area");if(!state.user){area.innerHTML='<button class="forum-button forum-button-light" data-auth="login">Log in</button><button class="forum-button" data-auth="register">Sign up</button>';return;}area.innerHTML='<span class="account-name">'+escapeHtml(state.user.username)+'</span><button class="forum-button forum-button-light" id="logout">Log out</button>';}
  async function loadCategories(){const data=await api("categories");state.categories=data.categories;$("#category-list").innerHTML=state.categories.map(c=>'<button class="category-link" data-category="'+escapeHtml(c.slug)+'"><i style="background:'+escapeHtml(c.color)+'"></i>'+escapeHtml(c.name)+'</button>').join("");$("#topic-category").innerHTML=state.categories.map(c=>'<option value="'+escapeHtml(c.slug)+'">'+escapeHtml(c.name)+'</option>').join("");}
  function topicRow(t){return '<article class="topic-row"><div class="topic-avatar">'+escapeHtml(t.username.slice(0,1).toUpperCase())+'</div><div class="topic-main"><div class="topic-meta"><span class="topic-category">'+escapeHtml(t.category_name)+'</span>'+(t.pinned?'<span class="pinned-label">PINNED</span>':'')+'</div><button class="topic-title" data-topic="'+escapeHtml(t.id)+'">'+escapeHtml(t.title)+'</button><p class="topic-excerpt">'+escapeHtml((t.excerpt||"").replace(/\s+/g," ").slice(0,155))+'</p><div class="topic-byline">by <strong>'+escapeHtml(t.username)+'</strong> · '+date(t.updated_at)+'</div></div><div class="topic-stats"><span>♡ '+t.like_count+'</span><span>↩ '+t.reply_count+'</span></div></article>';}
  async function loadTopics(){message("");$("#topic-list").innerHTML='<div class="forum-empty">Loading discussions…</div>';const params=new URLSearchParams({sort:state.sort});if(state.category)params.set("category",state.category);if(state.query)params.set("q",state.query);try{const data=await api("topics?"+params);$("#topic-list").innerHTML=data.topics.length?data.topics.map(topicRow).join(""):'<div class="forum-empty"><strong>No discussions yet.</strong><p>Be the first to start a conversation in this category.</p></div>';$("#topic-count").textContent=data.topics.length+" topics";$("#all-count").textContent=data.topics.length;$("#list-title").textContent=state.category?(state.categories.find(c=>c.slug===state.category)?.name||"Discussions"):"All discussions";}catch(e){$("#topic-list").innerHTML='<div class="forum-empty">'+escapeHtml(e.message)+'</div>';}}
  async function openTopic(id){try{const d=await api("topics/"+encodeURIComponent(id));const t=d.topic;$("#topic-detail").innerHTML='<div class="topic-detail-category">'+escapeHtml(t.category_name)+'</div><h2 id="detail-title">'+escapeHtml(t.title)+'</h2><div class="detail-byline">Started by <strong>'+escapeHtml(t.username)+'</strong> · '+date(t.created_at)+'</div>'+d.posts.map((p,i)=>'<article class="post-card"><div class="post-author"><span class="topic-avatar">'+escapeHtml(p.username.slice(0,1).toUpperCase())+'</span><strong>'+escapeHtml(p.username)+'</strong><time>'+date(p.created_at)+'</time></div><div class="post-body">'+escapeHtml(p.body).replace(/\n/g,"<br>")+'</div></article>').join("")+'<div class="detail-actions"><button class="forum-button forum-button-light" id="like-topic">'+(d.liked?"♥ Liked":"♡ Like")+' · '+t.like_count+'</button><span>'+t.reply_count+' replies</span></div><form id="reply-form" class="reply-form"><label for="reply-body">Your reply</label><textarea id="reply-body" rows="4" maxlength="10000" placeholder="Write a helpful reply…" required></textarea><p class="form-error" id="reply-error"></p><button class="forum-button forum-button-primary" type="submit">Post reply</button></form>';showModal("detail-modal");$("#like-topic").addEventListener("click",async()=>{try{const result=await api("topics/"+id+"/like",{method:"POST",body:"{}"});$("#like-topic").textContent=(result.liked?"♥ Liked":"♡ Like")+" · "+(t.like_count+(result.liked?1:-1));loadTopics();}catch(e){if(e.message.includes("Sign in"))auth("login");else message(e.message);}});$("#reply-form").addEventListener("submit",async e=>{e.preventDefault();try{await api("topics/"+id+"/replies",{method:"POST",body:JSON.stringify({body:$("#reply-body").value})});hideModals();await openTopic(id);loadTopics();}catch(err){$("#reply-error").textContent=err.message;if(err.message.includes("Sign in"))auth("login");}});}catch(e){message(e.message);}}
  document.addEventListener("click",e=>{const authButton=e.target.closest("[data-auth]");if(authButton){auth(authButton.dataset.auth);return;}if(e.target.closest("[data-close]")){hideModals();return;}const category=e.target.closest("[data-category]");if(category){state.category=category.dataset.category;$$(".category-link").forEach(x=>x.classList.toggle("active",x===category));loadTopics();return;}const topic=e.target.closest("[data-topic]");if(topic){openTopic(topic.dataset.topic);return;}if(e.target.id==="new-topic"){if(!state.user){auth("login");return;}$("#topic-error").textContent="";showModal("topic-modal");return;}if(e.target.id==="logout"){api("auth/logout",{method:"POST",body:"{}"}).then(()=>{state.user=null;renderAccount();message("You have been logged out.");}).catch(err=>message(err.message));}});
  document.addEventListener("click",e=>{const tab=e.target.closest("[data-sort]");if(tab){state.sort=tab.dataset.sort;$$(".forum-tab").forEach(x=>x.classList.toggle("active",x===tab));loadTopics();}});
  $("#auth-form").addEventListener("submit",async e=>{
    e.preventDefault();const f=new FormData(e.currentTarget);
    try{
      if(state.authMode==="forgot"){
        const d=await api("auth/forgot-password",{method:"POST",body:JSON.stringify({email:f.get("reset-email")})});
        $("#auth-error").textContent=d.message;return;
      }
      if(state.authMode==="reset"){
        const d=await api("auth/reset-password",{method:"POST",body:JSON.stringify({token:state.resetToken,password:f.get("new-password")})});
        state.resetToken="";history.replaceState(null,"",location.pathname);
        $("#auth-form").hidden=true;$("#auth-title").textContent="Password updated";
        $("#auth-error").textContent=d.message;$("#auth-switch").hidden=false;
        $("#auth-switch").innerHTML='<button type="button" data-auth="login">Go to log in</button>';return;
      }
      const body=state.authMode==="register"?{username:f.get("username"),email:f.get("email"),password:f.get("password")}:{identifier:f.get("identifier"),password:f.get("password")};
      const d=await api("auth/"+state.authMode,{method:"POST",body:JSON.stringify(body)});
      if(state.authMode==="register"&&d.verificationRequired){
        state.pendingVerificationEmail=d.email;$("#verification-email").textContent=d.email;
        $("#auth-form").hidden=true;$("#verification-notice").hidden=false;$("#auth-title").textContent="Check your email";
        $("#auth-switch").hidden=true;$("#forgot-switch").hidden=true;return;
      }
      state.user=d.user;renderAccount();hideModals();message("Signed in as "+state.user.username+".");
    }catch(err){$("#auth-error").textContent=err.message;}
  });
  $("#forgot-password").addEventListener("click",()=>auth("forgot"));
  $("#resend-verification").addEventListener("click",async()=>{const error=$("#verification-error");error.textContent="";try{await api("auth/resend-verification",{method:"POST",body:JSON.stringify({email:state.pendingVerificationEmail})});error.textContent="If your account needs confirmation, a new email has been sent.";}catch(e){error.textContent=e.message;}});
  $("#topic-form").addEventListener("submit",async e=>{e.preventDefault();const form=e.currentTarget;const f=new FormData(form);try{const d=await api("topics",{method:"POST",body:JSON.stringify({category:f.get("category"),title:f.get("title"),body:f.get("body")})});form.reset();hideModals();state.category="";await loadTopics();openTopic(d.id);}catch(err){$("#topic-error").textContent=err.message;if(err.message.includes("Sign in"))auth("login");}});
  $("#forum-search").addEventListener("submit",e=>{e.preventDefault();state.query=$("#search-query").value.trim();loadTopics();});
  const toggle=$(".menu-toggle"),nav=$(".main-nav");if(toggle&&nav)toggle.addEventListener("click",()=>{const open=toggle.getAttribute("aria-expanded")!=="true";toggle.setAttribute("aria-expanded",String(open));nav.classList.toggle("nav-open",open);});
  $$(".forum-modal").forEach(modal=>modal.addEventListener("click",e=>{if(e.target.classList.contains("forum-modal-backdrop"))hideModals();}));
  Promise.all([loadCategories(),api("auth/me").then(d=>{state.user=d.user;renderAccount();})]).then(loadTopics).catch(e=>message(e.message));
  const resetToken=new URLSearchParams(location.search).get("reset");if(resetToken){state.resetToken=resetToken;auth("reset");}
  const verification=new URLSearchParams(location.search).get("verification");if(verification==="success")message("Email confirmed! You can now sign in.");else if(verification==="invalid")message("That confirmation link is invalid or has expired. Sign in and request a new email.");
})();