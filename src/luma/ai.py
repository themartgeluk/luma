from __future__ import annotations
import base64, json, mimetypes, os, time, urllib.error, urllib.request
from pathlib import Path
from .runtime import NativeFunction, BoundMethod

class AIError(RuntimeError):pass

def _load_env(root):
    path=Path(root)/".env"
    if not path.is_file():return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line=raw.strip()
        if not line or line.startswith("#") or "=" not in line:continue
        key,value=line.split("=",1);key=key.strip();value=value.strip()
        if not key.replace("_","a").isalnum() or key[0].isdigit():continue
        if len(value)>1 and value[0]==value[-1] and value[0] in ("'",'"'):value=value[1:-1]
        os.environ.setdefault(key,value)

class Assistant:
    def __init__(self,config,interpreter,root):
        if not isinstance(config,dict):raise ValueError("assistant(config) expects an object")
        self.interpreter=interpreter;self.root=Path(root).resolve();_load_env(self.root)
        self.model=str(config.get("model") or os.getenv("LUMA_AI_MODEL") or "")
        if self.model.startswith("your-") and os.getenv("LUMA_AI_MODEL"):self.model=os.getenv("LUMA_AI_MODEL")
        if not self.model:raise ValueError("Set model in assistant config or LUMA_AI_MODEL")
        self.base_url=str(config.get("base_url") or os.getenv("LUMA_AI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.api_key_env=str(config.get("api_key_env") or "OPENAI_API_KEY")
        self.api_key=os.getenv(self.api_key_env,"")
        self.instructions=str(config.get("instructions") or "")
        self.timeout=float(config.get("timeout",30));self.retries=int(config.get("retries",1))
        if not 1<=self.timeout<=300:raise ValueError("timeout must be between 1 and 300 seconds")
        if not 0<=self.retries<=5:raise ValueError("retries must be between 0 and 5")
        self.temperature=float(config.get("temperature",0.7));self.max_tokens=int(config.get("max_tokens",1024))
        self.history=[];self.last_usage={}
    def _request(self,endpoint,payload,stream=False):
        headers={"Content-Type":"application/json","Accept":"text/event-stream" if stream else "application/json"}
        if self.api_key:headers["Authorization"]="Bearer "+self.api_key
        body=json.dumps(payload).encode();last=None
        for attempt in range(self.retries+1):
            req=urllib.request.Request(self.base_url+"/"+endpoint.lstrip("/"),data=body,headers=headers,method="POST")
            try:
                response=urllib.request.urlopen(req,timeout=self.timeout)
                if stream:return response
                with response:raw=response.read(8*1024*1024+1)
                if len(raw)>8*1024*1024:raise AIError("AI response exceeded 8 MiB limit")
                try:return json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError,json.JSONDecodeError) as exc:raise AIError("Provider returned invalid JSON") from exc
            except urllib.error.HTTPError as exc:
                exc.read(2048)
                if exc.code not in (408,429,500,502,503,504) or attempt>=self.retries:raise AIError(f"AI provider HTTP {exc.code}") from None
                last=exc
            except (urllib.error.URLError,TimeoutError,OSError) as exc:
                last=exc
                if attempt>=self.retries:raise AIError(f"AI provider connection failed: {exc}") from None
            time.sleep(min(0.25*(2**attempt),1.5))
        raise AIError(f"AI provider request failed: {last}")
    def _messages(self,prompt):
        messages=[]
        if self.instructions:messages.append({"role":"system","content":self.instructions})
        messages.extend(self.history);messages.append({"role":"user","content":str(prompt)})
        return messages
    def ask(self,prompt):
        data=self._request("chat/completions",{"model":self.model,"messages":self._messages(prompt),"temperature":self.temperature,"max_tokens":self.max_tokens})
        try:answer=data["choices"][0]["message"]["content"]
        except (KeyError,IndexError,TypeError):raise AIError("Provider response did not contain a chat message")
        self.history.extend([{"role":"user","content":str(prompt)},{"role":"assistant","content":answer}]);self.last_usage=data.get("usage",{})
        return answer
    def ask_safe(self,prompt):
        try:return {"ok":True,"text":self.ask(prompt),"usage":dict(self.last_usage)}
        except Exception as exc:return {"ok":False,"error":str(exc)}
    def ask_safe(self,prompt):
        try:return {"ok":True,"text":self.ask(prompt),"usage":dict(self.last_usage)}
        except Exception as exc:return {"ok":False,"error":str(exc)}
    def ask_json(self,prompt):
        data=self._request("chat/completions",{"model":self.model,"messages":self._messages(prompt),"temperature":self.temperature,"max_tokens":self.max_tokens,"response_format":{"type":"json_object"}})
        try:answer=data["choices"][0]["message"]["content"];parsed=json.loads(answer)
        except (KeyError,IndexError,TypeError,json.JSONDecodeError) as exc:raise AIError("Provider did not return valid JSON output") from exc
        self.history.extend([{"role":"user","content":str(prompt)},{"role":"assistant","content":answer}]);self.last_usage=data.get("usage",{})
        return parsed
    def stream(self,prompt,callback):
        response=self._request("chat/completions",{"model":self.model,"messages":self._messages(prompt),"temperature":self.temperature,"max_tokens":self.max_tokens,"stream":True},True);chunks=[]
        with response:
            for raw in response:
                line=raw.decode("utf-8","replace").strip()
                if not line.startswith("data:"):continue
                payload=line[5:].strip()
                if payload=="[DONE]":break
                try:data=json.loads(payload)
                except json.JSONDecodeError:continue
                choices=data.get("choices",[])
                if choices:
                    piece=choices[0].get("delta",{}).get("content")
                    if piece:chunks.append(piece);self.interpreter.invoke_luma(callback,[piece])
        answer="".join(chunks);self.history.extend([{"role":"user","content":str(prompt)},{"role":"assistant","content":answer}]);return answer
    def embed(self,text):
        items=[text] if isinstance(text,str) else list(text)
        if not items or not all(isinstance(x,str) for x in items):raise ValueError("embed expects a string or list of strings")
        data=self._request("embeddings",{"model":self.model,"input":items})
        try:vectors=[row["embedding"] for row in sorted(data["data"],key=lambda x:x["index"])]
        except (KeyError,TypeError):raise AIError("Provider response did not contain embeddings")
        return vectors[0] if isinstance(text,str) else vectors
    def vision(self,prompt,path):
        p=(self.root/str(path)).resolve()
        try:p.relative_to(self.root)
        except ValueError:raise PermissionError("Image path escapes the project directory")
        if not p.is_file():raise ValueError("Image file does not exist")
        if p.stat().st_size>8*1024*1024:raise ValueError("Image exceeds 8 MiB limit")
        mime=mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if mime not in ("image/png","image/jpeg","image/webp","image/gif"):raise ValueError("Unsupported image format")
        encoded=base64.b64encode(p.read_bytes()).decode("ascii");messages=[]
        if self.instructions:messages.append({"role":"system","content":self.instructions})
        messages.extend(self.history);messages.append({"role":"user","content":[{"type":"text","text":str(prompt)},{"type":"image_url","image_url":{"url":f"data:{mime};base64,{encoded}"}}]})
        data=self._request("chat/completions",{"model":self.model,"messages":messages,"max_tokens":self.max_tokens})
        try:return data["choices"][0]["message"]["content"]
        except (KeyError,IndexError,TypeError):raise AIError("Provider response did not contain a vision result")
    def clear(self):self.history.clear()
    def luma_property(self,name):
        methods={"ask":(lambda s,p:s.ask(p),1,1),"ask_safe":(lambda s,p:s.ask_safe(p),1,1),"ask_json":(lambda s,p:s.ask_json(p),1,1),"ask_safe":(lambda s,p:s.ask_safe(p),1,1),"stream":(lambda s,p,c:s.stream(p,c),2,2),"embed":(lambda s,x:s.embed(x),1,1),"vision":(lambda s,p,f:s.vision(p,f),2,2),"clear":(lambda s:s.clear(),0,0)}
        if name in methods:
            fn,lo,hi=methods[name];return BoundMethod(name,self,fn,lo,hi)
        if name=="messages":return list(self.history)
        if name=="usage":return dict(self.last_usage)
        if name=="model":return self.model
        raise AttributeError(name)
def build_ai(interpreter,root):
    def assistant(config):return Assistant(config,interpreter,root)
    def similarity(a,b):
        if len(a)!=len(b) or not a:raise ValueError("Vectors must have equal non-zero dimensions")
        dot=sum(float(x)*float(y) for x,y in zip(a,b));na=sum(float(x)**2 for x in a)**0.5;nb=sum(float(y)**2 for y in b)**0.5
        return dot/(na*nb) if na and nb else 0.0
    return {"assistant":NativeFunction("ai.assistant",assistant,1,1),"similarity":NativeFunction("ai.similarity",similarity,2,2)}
