"""Optional llama.cpp loopback transport; no remote endpoints or credentials."""
from __future__ import annotations
import json,urllib.request,urllib.error
from .model_advisor import NoRedirect

PORT=8765
BASE=f"http://127.0.0.1:{PORT}"

def fetch_local(path,payload=None):
    # Only two named local endpoints. No proxy, redirects or arbitrary destination.
    if path not in ("/v1/chat/completions","/v1/models","/health"):
        raise ValueError("not an allowed local endpoint")
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    body=None if payload is None else json.dumps(payload,ensure_ascii=False).encode()
    req=urllib.request.Request(BASE+path,data=body,headers={"Content-Type":"application/json"},method="GET" if body is None else "POST")
    with opener.open(req,timeout=70) as response:
        raw=response.read(256001)
        if len(raw)>256000:raise ValueError("model response too large")
        return json.loads(raw)

def llama_cpp_transport(payload,request=fetch_local):
    """Translate the existing Ollama-shaped advisory contract into llama.cpp chat completion."""
    body={"model":payload["model"],"messages":payload["messages"],"stream":False,
        "response_format":{"type":"json_schema","schema":payload["format"]},
        "temperature":0,"max_tokens":payload["options"]["num_predict"],"seed":42}
    result=request("/v1/chat/completions",body)
    choice=result["choices"][0];usage=result.get("usage") or {}
    return {"message":choice["message"],"prompt_eval_count":usage.get("prompt_tokens"),"eval_count":usage.get("completion_tokens"),
            "finish_reason":choice.get("finish_reason"),"runtime_model":result.get("model")}
