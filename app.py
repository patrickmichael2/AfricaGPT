import os, glob
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel
from groq import Groq
from duckduckgo_search import DDGS
import uvicorn

app = FastAPI()
client = Groq(api_key=os.environ.get("GROQ_API_KEY", "").strip())
ESSAIS = 5
pngs = glob.glob("*.png")
LOGO = open(pngs[0], "rb").read() if pngs else b""

class ChatReq(BaseModel):
    message: str
    historique: list = []
    compteur: int = 0
    est_vip: bool = False
    code_vip: str = ""

class CodeReq(BaseModel):
    code: str

def check_vip(code: str):
    c = (code or "").strip().upper()
    if not c: return False, None, "Entrez un code."
    today = datetime.now().date()
    for item in os.environ.get("CODES_VIP", "").split(","):
        item = item.strip()
        if not item: continue
        if ":" in item:
            k, d = item.split(":", 1)
            if c == k.strip().upper():
                try:
                    exp = datetime.strptime(d.strip(), "%Y-%m-%d").date()
                    if today <= exp: return True, d.strip(), f"VIP actif jusqu'au {exp.strftime('%d/%m/%Y')}"
                    return False, d.strip(), f"Expire le {exp.strftime('%d/%m/%Y')}"
                except Exception: return True, None, "VIP actif"
        elif c == item.upper(): return True, None, "VIP actif"
    return False, None, "Code invalide. WhatsApp: +243 892 336 324"

@app.get("/logo.png")
def logo(): return Response(content=LOGO, media_type="image/png") if LOGO else JSONResponse({}, 404)

@app.post("/api/verifier-code")
def v_code(req: CodeReq):
    ok, exp, msg = check_vip(req.code)
    return {"valide": ok, "expiration": exp, "message": msg}

@app.post("/api/chat")
def chat(req: ChatReq):
    vip = check_vip(req.code_vip)[0] if (req.est_vip and req.code_vip) else False
    if not vip and req.compteur >= ESSAIS: return {"bloque": True, "vip_expire": req.est_vip}
    web = ""
    if any(w in req.message.lower() for w in ["actu", "info", "lelo", "sango", "news", "aujourd"]):
        try:
            with DDGS() as d:
                r = list(d.text(req.message + " RDC Afrique", max_results=3))
                if r: web = "\n[WEB:\n" + "\n".join([x["body"] for x in r]) + "]"
        except Exception: pass
    sys = f"Tu es AFRICAGPT. Date: {datetime.now().strftime('%d/%m/%Y')}. REGLE ABSOLUE: Reponds 100% dans la exacte meme langue que le message (Sango, Lingala, Swahili, Kikongo, Tshiluba, Francais, Anglais...). Traduis les infos web dans cette langue."
    msgs = [{"role": "system", "content": sys}] + req.historique[-6:] + [{"role": "user", "content": req.message + web}]
    try:
        res = client.chat.completions.create(model="openai/gpt-oss-20b", messages=msgs, temperature=0.5, max_completion_tokens=1024)
        return {"bloque": False, "reponse": res.choices[0].message.content}
    except Exception as e:
        return {"bloque": False, "reponse": f"Erreur: {type(e).__name__}"}

@app.get("/", response_class=HTMLResponse)
def home():
    return open("page.html", encoding="utf-8").read()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
