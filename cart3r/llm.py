import requests
class HybridBrain:
    """LLM commentary is advisory; never authorizes or submits orders."""
    def __init__(self,s): self.s=s
    def _call(self,base,key,model,prompt,ollama=False):
        if not base or not model:return None
        url=base.rstrip("/")+("/api/chat" if ollama else "/chat/completions")
        headers={"Content-Type":"application/json"}
        if key: headers["Authorization"]="Bearer "+key
        payload={"model":model,"messages":[{"role":"system","content":"Cautious trading research assistant. Explain uncertainty. Never instruct execution or override risk controls."},{"role":"user","content":prompt}],"stream":False}
        try:
            r=requests.post(url,headers=headers,json=payload,timeout=self.s.llm_timeout);r.raise_for_status(); data=r.json()
            return data.get("message",{}).get("content") if ollama else data["choices"][0]["message"]["content"]
        except (requests.RequestException,KeyError,ValueError,TypeError): return None
    def commentary(self,sig):
        p=f"Review as research only: {sig.symbol} {sig.action}, score {sig.score}, entry {sig.entry}, SL {sig.stop_loss}, TP {sig.take_profit}, evidence {sig.reasons}. State uncertainty and risks."
        answer=self._call(self.s.ollama_url,"",self.s.ollama_model,p,True)
        provider="local"
        if not answer:
            answer=self._call(self.s.cloud_url,self.s.cloud_key,self.s.cloud_model,p);provider="cloud"
        return {"provider":provider if answer else "rules-only","commentary":answer or "No LLM configured/available."}
