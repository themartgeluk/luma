const json = (data, status = 200, extra = {}) => new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra } });
const fail = (message, status = 400) => json({ error: message }, status);
const enc = new TextEncoder();
const b64 = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
const fromB64 = (value) => { const raw = value.replace(/-/g, "+").replace(/_/g, "/"); return Uint8Array.from(atob(raw + "=".repeat((4 - raw.length % 4) % 4)), c => c.charCodeAt(0)); };
const hex = (bytes) => [...new Uint8Array(bytes)].map(x => x.toString(16).padStart(2, "0")).join("");
const hash = async (value) => hex(await crypto.subtle.digest("SHA-256", enc.encode(value)));
const derive = async (password, salt) => {
  const key = await crypto.subtle.importKey("raw", enc.encode(password), "PBKDF2", false, ["deriveBits"]);
  return b64(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations: 100000 }, key, 256));
};
const cookie = (value, maxAge) => `luma_session=${value}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${maxAge}`;
const getCookie = (request, name) => (request.headers.get("Cookie") || "").split(";").map(x => x.trim()).find(x => x.startsWith(name + "="))?.slice(name.length + 1);
const userShape = row => row ? ({ id: row.id, username: row.username, joinedAt: row.created_at, bio: row.bio || "" }) : null;
const safeText = (value, max) => typeof value === "string" ? value.trim().slice(0, max) : "";
const originAllowed = request => {
  const origin = request.headers.get("Origin");
  if (!origin) return true;
  const url = new URL(request.url);
  return origin === url.origin;
};
const requireUser = async (request, env) => {
  const token = getCookie(request, "luma_session");
  if (!token) return null;
  const tokenHash = await hash(token);
  const row = await env.FORUM_DB.prepare("SELECT u.id,u.username,u.created_at,u.bio FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at > datetime('now')").bind(tokenHash).first();
  return row || null;
};
const createSession = async (user, env) => {
  const token = b64(crypto.getRandomValues(new Uint8Array(32)));
  await env.FORUM_DB.prepare("DELETE FROM sessions WHERE expires_at <= datetime('now')").run();
  await env.FORUM_DB.prepare("INSERT INTO sessions (token_hash,user_id,expires_at) VALUES (?,?,datetime('now','+30 days'))").bind(await hash(token), user.id).run();
  return token;
};
const parseBody = async request => { try { return await request.json(); } catch { return null; } };
const sendVerificationEmail = async (email, username, token, request, env) => {
  if (!env.RESEND_API_KEY || !env.RESEND_FROM_EMAIL) throw new Error("Email delivery is not configured yet.");
  const verifyUrl = new URL("/api/auth/verify?token=" + encodeURIComponent(token), request.url).toString();
  const safeUsername = username.replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const response = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { "Authorization": "Bearer " + env.RESEND_API_KEY, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: env.RESEND_FROM_EMAIL,
      to: [email],
      subject: "Confirm your LUMA Forum email",
      html: "<div style='font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#263a46'><h1 style='color:#1e415e'>Welcome to LUMA Forum</h1><p>Hi " + safeUsername + ",</p><p>Please confirm your email address to activate your LUMA Forum account.</p><p><a href='" + verifyUrl + "' style='display:inline-block;background:#ffd343;color:#172f42;padding:12px 18px;text-decoration:none;font-weight:bold'>Confirm email address</a></p><p>This link expires in 24 hours and can only be used once.</p><p>If you did not create this account, you can ignore this email.</p></div>",
      text: "Hi " + username + ",\n\nConfirm your LUMA Forum email address: " + verifyUrl + "\n\nThis link expires in 24 hours and can only be used once. If you did not create this account, ignore this email."
    })
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error("Resend email request failed (" + response.status + "): " + detail.slice(0, 300));
  }
};
const issueVerification = async (user, request, env) => {
  await env.FORUM_DB.prepare("DELETE FROM email_verification_tokens WHERE user_id=?").bind(user.id).run();
  const token = b64(crypto.getRandomValues(new Uint8Array(32)));
  await env.FORUM_DB.prepare("INSERT INTO email_verification_tokens (token_hash,user_id,expires_at) VALUES (?,?,datetime('now','+24 hours'))").bind(await hash(token),user.id).run();
  await sendVerificationEmail(user.email,user.username,token,request,env);
};
const sendPasswordResetEmail = async (email, username, token, request, env) => {
  if (!env.RESEND_API_KEY || !env.RESEND_FROM_EMAIL) throw new Error("Email delivery is not configured yet.");
  const resetUrl = new URL("/forum.html?reset=" + encodeURIComponent(token), request.url).toString();
  const safeUsername = username.replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const response = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { "Authorization": "Bearer " + env.RESEND_API_KEY, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: env.RESEND_FROM_EMAIL, to: [email], subject: "Reset your LUMA Forum password",
      html: "<div style='font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#263a46'><h1 style='color:#1e415e'>Reset your password</h1><p>Hi " + safeUsername + ",</p><p>We received a request to reset your LUMA Forum password.</p><p><a href='" + resetUrl + "' style='display:inline-block;background:#ffd343;color:#172f42;padding:12px 18px;text-decoration:none;font-weight:bold'>Choose a new password</a></p><p>This link expires in one hour and can only be used once. If you did not request this, you can ignore this email.</p></div>",
      text: "Hi " + username + ",\n\nReset your LUMA Forum password: " + resetUrl + "\n\nThis link expires in one hour and can only be used once. If you did not request this, ignore this email."
    })
  });
  if (!response.ok) throw new Error("Resend email request failed (" + response.status + ").");
};
const categories = async env => (await env.FORUM_DB.prepare("SELECT id,slug,name,description,color FROM categories ORDER BY sort_order,id").all()).results || [];
async function handleRequest({ request, env }) {
  if (!env.FORUM_DB) return fail("Forum database is not configured.", 503);
  if (!originAllowed(request)) return fail("Request origin not allowed.", 403);
  const url = new URL(request.url);
  const parts = url.pathname.replace(/^\/api\/?/, "").split("/").filter(Boolean).map(decodeURIComponent);
  const method = request.method.toUpperCase();

  if (method === "GET" && parts[0] === "health") return json({ ok: true });
  if (method === "GET" && parts[0] === "categories") return json({ categories: await categories(env) });

  if (parts[0] === "auth" && parts[1] === "me" && method === "GET") {
    const user = await requireUser(request, env);
    return json({ user: userShape(user) });
  }
  if (parts[0] === "auth" && parts[1] === "register" && method === "POST") {
    const body = await parseBody(request);
    if (!body) return fail("Invalid request body.");
    const username = safeText(body.username, 24);
    const email = safeText(body.email, 254).toLowerCase();
    const password = typeof body.password === "string" ? body.password : "";
    if (!/^[a-zA-Z0-9_]{3,24}$/.test(username)) return fail("Username must be 3–24 characters (letters, numbers or underscores).");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return fail("Enter a valid email address.");
    if (password.length < 10 || password.length > 128) return fail("Password must be between 10 and 128 characters.");
    const existing = await env.FORUM_DB.prepare("SELECT id FROM users WHERE lower(username)=lower(?) OR email=?").bind(username,email).first();
    if (existing) return fail("That username or email is already registered.",409);
    const salt = crypto.getRandomValues(new Uint8Array(16));
    const passwordHash = await derive(password,salt);
    const id = crypto.randomUUID();
    try {
      await env.FORUM_DB.prepare("INSERT INTO users (id,username,email,password_hash,password_salt,email_verified) VALUES (?,?,?,?,?,0)").bind(id,username,email,passwordHash,b64(salt)).run();
    } catch { return fail("That username or email is already registered.",409); }
    const user = await env.FORUM_DB.prepare("SELECT id,username,email,created_at,bio FROM users WHERE id=?").bind(id).first();
    try {
      await issueVerification(user,request,env);
    } catch (error) {
      return fail("Your account was created, but the confirmation email could not be sent. Check the email settings and request another confirmation email. " + error.message, 503);
    }
    return json({ verificationRequired:true, email:user.email },201);
  }
  if (parts[0] === "auth" && parts[1] === "login" && method === "POST") {
    const body = await parseBody(request);
    if (!body) return fail("Invalid request body.");
    const identifier = safeText(body.identifier,254);
    const password = typeof body.password === "string" ? body.password : "";
    const user = await env.FORUM_DB.prepare("SELECT id,username,email,password_hash,password_salt,email_verified,created_at,bio FROM users WHERE lower(username)=lower(?) OR email=?").bind(identifier,identifier.toLowerCase()).first();
    if (!user || password.length > 128 || await derive(password,fromB64(user.password_salt)) !== user.password_hash) return fail("Incorrect username/email or password.",401);
    if (!user.email_verified) return fail("Please confirm your email address before signing in. Use the resend confirmation option if needed.",403);
    const token = await createSession(user,env);
    return json({ user:userShape(user) },200,{ "set-cookie":cookie(token,30*86400) });
  }
  if (parts[0] === "auth" && parts[1] === "verify" && method === "GET") {
    const token = safeText(url.searchParams.get("token"),100);
    if (!token) return Response.redirect(new URL("/forum.html?verification=invalid",request.url),303);
    const tokenHash = await hash(token);
    const row = await env.FORUM_DB.prepare("SELECT user_id FROM email_verification_tokens WHERE token_hash=? AND expires_at > datetime('now')").bind(tokenHash).first();
    if (!row) return Response.redirect(new URL("/forum.html?verification=invalid",request.url),303);
    await env.FORUM_DB.batch([
      env.FORUM_DB.prepare("UPDATE users SET email_verified=1 WHERE id=?").bind(row.user_id),
      env.FORUM_DB.prepare("DELETE FROM email_verification_tokens WHERE user_id=?").bind(row.user_id)
    ]);
    return Response.redirect(new URL("/forum.html?verification=success",request.url),303);
  }
  if (parts[0] === "auth" && parts[1] === "resend-verification" && method === "POST") {
    const body = await parseBody(request);
    const email = safeText(body?.email,254).toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return fail("Enter a valid email address.");
    const user = await env.FORUM_DB.prepare("SELECT id,username,email,email_verified FROM users WHERE email=?").bind(email).first();
    if (user && !user.email_verified) {
      try { await issueVerification(user,request,env); }
      catch { return fail("The confirmation email could not be sent. Please try again later.",503); }
    }
    return json({ ok:true,message:"If that account needs confirmation, a new email has been sent." });
  }
  if (parts[0] === "auth" && parts[1] === "forgot-password" && method === "POST") {
    const body = await parseBody(request);
    const email = safeText(body?.email,254).toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return fail("Enter a valid email address.");
    const user = await env.FORUM_DB.prepare("SELECT id,username,email,email_verified FROM users WHERE email=?").bind(email).first();
    if (user && user.email_verified) {
      await env.FORUM_DB.prepare("DELETE FROM password_reset_tokens WHERE user_id=?").bind(user.id).run();
      const token = b64(crypto.getRandomValues(new Uint8Array(32)));
      await env.FORUM_DB.prepare("INSERT INTO password_reset_tokens (token_hash,user_id,expires_at) VALUES (?,?,datetime('now','+1 hour'))").bind(await hash(token),user.id).run();
      try { await sendPasswordResetEmail(user.email,user.username,token,request,env); }
      catch {
        await env.FORUM_DB.prepare("DELETE FROM password_reset_tokens WHERE user_id=?").bind(user.id).run();
        return fail("The reset email could not be sent right now. Please try again later.",503);
      }
    }
    return json({ ok:true,message:"If an active account exists for that email, a password reset link has been sent." });
  }
  if (parts[0] === "auth" && parts[1] === "reset-password" && method === "POST") {
    const body = await parseBody(request);
    const token = safeText(body?.token,100);
    const password = typeof body?.password === "string" ? body.password : "";
    if (!token) return fail("This password reset link is invalid or has expired.");
    if (password.length < 10 || password.length > 128) return fail("Password must be between 10 and 128 characters.");
    const tokenHash = await hash(token);
    const reset = await env.FORUM_DB.prepare("SELECT user_id FROM password_reset_tokens WHERE token_hash=? AND expires_at > datetime('now')").bind(tokenHash).first();
    if (!reset) return fail("This password reset link is invalid or has expired.");
    const salt = crypto.getRandomValues(new Uint8Array(16));
    const passwordHash = await derive(password,salt);
    await env.FORUM_DB.batch([
      env.FORUM_DB.prepare("UPDATE users SET password_hash=?,password_salt=? WHERE id=?").bind(passwordHash,b64(salt),reset.user_id),
      env.FORUM_DB.prepare("DELETE FROM password_reset_tokens WHERE user_id=?").bind(reset.user_id),
      env.FORUM_DB.prepare("DELETE FROM sessions WHERE user_id=?").bind(reset.user_id)
    ]);
    return json({ ok:true,message:"Your password has been reset. Please sign in with your new password." });
  }
  if (parts[0] === "auth" && parts[1] === "logout" && method === "POST") {
    const token = getCookie(request,"luma_session");
    if (token) await env.FORUM_DB.prepare("DELETE FROM sessions WHERE token_hash=?").bind(await hash(token)).run();
    return json({ ok:true },200,{ "set-cookie":cookie("",0) });
  }

  if (method === "GET" && parts[0] === "topics" && parts.length === 1) {
    const category = safeText(url.searchParams.get("category"),50);
    const query = safeText(url.searchParams.get("q"),80);
    const sort = url.searchParams.get("sort") === "top" ? "top" : "latest";
    const order = sort === "top" ? "t.like_count DESC,t.updated_at DESC" : "t.pinned DESC,t.updated_at DESC";
    let sql = `SELECT t.id,t.title,t.created_at,t.updated_at,t.like_count,t.reply_count,t.pinned,u.username,c.name AS category_name,c.slug AS category_slug,(SELECT p.body FROM posts p WHERE p.topic_id=t.id ORDER BY p.created_at LIMIT 1) AS excerpt FROM topics t JOIN users u ON u.id=t.user_id JOIN categories c ON c.id=t.category_id WHERE 1=1`;
    const params = [];
    if (category) { sql += " AND c.slug=?"; params.push(category); }
    if (query) { sql += " AND (t.title LIKE ? OR EXISTS(SELECT 1 FROM posts p WHERE p.topic_id=t.id AND p.body LIKE ?))"; params.push("%"+query+"%","%"+query+"%"); }
    sql += ` ORDER BY ${order} LIMIT 60`;
    const rows = await env.FORUM_DB.prepare(sql).bind(...params).all();
    return json({ topics:rows.results || [] });
  }
  if (method === "GET" && parts[0] === "topics" && parts.length === 2) {
    const id = parts[1];
    const topic = await env.FORUM_DB.prepare("SELECT t.id,t.title,t.created_at,t.updated_at,t.like_count,t.reply_count,t.pinned,u.username,u.id AS author_id,c.name AS category_name,c.slug AS category_slug FROM topics t JOIN users u ON u.id=t.user_id JOIN categories c ON c.id=t.category_id WHERE t.id=?").bind(id).first();
    if (!topic) return fail("Topic not found.",404);
    const posts = await env.FORUM_DB.prepare("SELECT p.id,p.body,p.created_at,u.username,u.id AS author_id FROM posts p JOIN users u ON u.id=p.user_id WHERE p.topic_id=? ORDER BY p.created_at ASC").bind(id).all();
    const user = await requireUser(request,env);
    let liked = false;
    if (user) liked = !!(await env.FORUM_DB.prepare("SELECT 1 FROM topic_likes WHERE topic_id=? AND user_id=?").bind(id,user.id).first());
    return json({ topic,posts:posts.results || [],liked,user:userShape(user) });
  }
  if (method === "POST" && parts[0] === "topics" && parts.length === 1) {
    const user = await requireUser(request,env);
    if (!user) return fail("Sign in to start a discussion.",401);
    const body = await parseBody(request);
    const title = safeText(body?.title,120);
    const content = safeText(body?.body,10000);
    const categorySlug = safeText(body?.category,50);
    if (title.length < 6) return fail("Topic title must be at least 6 characters.");
    if (content.length < 10) return fail("Your first post must be at least 10 characters.");
    const category = await env.FORUM_DB.prepare("SELECT id FROM categories WHERE slug=?").bind(categorySlug).first();
    if (!category) return fail("Choose a valid category.");
    const id = crypto.randomUUID();
    await env.FORUM_DB.batch([
      env.FORUM_DB.prepare("INSERT INTO topics (id,category_id,user_id,title) VALUES (?,?,?,?)").bind(id,category.id,user.id,title),
      env.FORUM_DB.prepare("INSERT INTO posts (id,topic_id,user_id,body) VALUES (?,?,?,?)").bind(crypto.randomUUID(),id,user.id,content)
    ]);
    return json({ id },201);
  }
  if (method === "POST" && parts[0] === "topics" && parts.length === 3 && parts[2] === "replies") {
    const user = await requireUser(request,env);
    if (!user) return fail("Sign in to reply.",401);
    const body = await parseBody(request);
    const content = safeText(body?.body,10000);
    if (content.length < 2) return fail("Reply is too short.");
    const topic = await env.FORUM_DB.prepare("SELECT id FROM topics WHERE id=?").bind(parts[1]).first();
    if (!topic) return fail("Topic not found.",404);
    await env.FORUM_DB.batch([
      env.FORUM_DB.prepare("INSERT INTO posts (id,topic_id,user_id,body) VALUES (?,?,?,?)").bind(crypto.randomUUID(),parts[1],user.id,content),
      env.FORUM_DB.prepare("UPDATE topics SET reply_count=reply_count+1,updated_at=CURRENT_TIMESTAMP WHERE id=?").bind(parts[1])
    ]);
    return json({ ok:true },201);
  }
  if (method === "POST" && parts[0] === "topics" && parts.length === 3 && parts[2] === "like") {
    const user = await requireUser(request,env);
    if (!user) return fail("Sign in to like topics.",401);
    const id = parts[1];
    const exists = await env.FORUM_DB.prepare("SELECT 1 FROM topics WHERE id=?").bind(id).first();
    if (!exists) return fail("Topic not found.",404);
    const liked = await env.FORUM_DB.prepare("SELECT 1 FROM topic_likes WHERE topic_id=? AND user_id=?").bind(id,user.id).first();
    if (liked) {
      await env.FORUM_DB.batch([env.FORUM_DB.prepare("DELETE FROM topic_likes WHERE topic_id=? AND user_id=?").bind(id,user.id),env.FORUM_DB.prepare("UPDATE topics SET like_count=MAX(0,like_count-1) WHERE id=?").bind(id)]);
      return json({ liked:false });
    }
    await env.FORUM_DB.batch([env.FORUM_DB.prepare("INSERT INTO topic_likes (topic_id,user_id) VALUES (?,?)").bind(id,user.id),env.FORUM_DB.prepare("UPDATE topics SET like_count=like_count+1 WHERE id=?").bind(id)]);
    return json({ liked:true });
  }
  return fail("Not found.",404);
}


// Convert unexpected runtime failures into a JSON response the forum client can explain.
export async function onRequest({ request, env }) {
  try {
    return await handleRequest({ request, env });
  } catch (error) {
    console.error("LUMA Forum API request failed:", error);
    const detail = error instanceof Error ? error.message : String(error);
    const safeDetail = detail.replace(/[\\r\\n\\t]+/g, " ").slice(0, 240);
    return fail("Internal forum error: " + (safeDetail || "Unknown runtime error") + " (HTTP 500)", 500);
  }
}
