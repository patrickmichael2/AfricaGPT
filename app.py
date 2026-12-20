import os
import glob
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel
from groq import Groq
from duckduckgo_search import DDGS
import uvicorn

app = FastAPI(title="AfricaGPT")

API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
client = Groq(api_key=API_KEY)

ESSAIS_GRATUITS = 5

fichiers_png = glob.glob("*.png")
LOGO_BYTES = b""
if fichiers_png and os.path.exists(fichiers_png[0]):
    with open(fichiers_png[0], "rb") as f:
        LOGO_BYTES = f.read()

class ChatRequest(BaseModel):
    message: str
    historique: list = []
    compteur: int = 0
    est_vip: bool = False

class CodeRequest(BaseModel):
    code: str

def rechercher_actualites_web(requete):
    mots_cles = ["actualité", "actualités", "info", "infos", "nouvelle", "nouvelles", "aujourd'hui", "lelo", "sango", "nsango", "news", "today", "score", "match", "prix", "taux", "laso"]
    if any(mot in requete.lower() for mot in mots_cles):
        try:
            with DDGS() as ddgs:
                resultats = list(ddgs.text(f"{requete} RDC Afrique", max_results=3))
                if resultats:
                    synthese = "\n".join([f"- {r['title']}: {r['body']}" for r in resultats])
                    return f"\n\n[ACTUALITÉS WEB EN TEMPS RÉEL :\n{synthese}]"
        except Exception:
            pass
    return ""

@app.get("/logo.png")
def get_logo():
    if LOGO_BYTES:
        return Response(content=LOGO_BYTES, media_type="image/png")
    return JSONResponse({"error": "Logo non trouvé"}, status_code=404)

@app.get("/manifest.json")
def get_manifest():
    return JSONResponse({
        "name": "AfricaGPT",
        "short_name": "AfricaGPT",
        "description": "L'intelligence artificielle multilingue au service de l'Afrique et du monde",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0B1120",
        "theme_color": "#0B1120",
        "icons": [
            {
                "src": "/logo.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ]
    })

@app.post("/api/verifier-code")
def api_verifier_code(req: CodeRequest):
    codes_str = os.environ.get("CODES_VIP", "")
    codes_valides = [c.strip().upper() for c in codes_str.split(",") if c.strip()]
    if req.code.strip().upper() in codes_valides:
        return {"valide": True, "message": "✅ Code VIP validé ! Accès illimité débloqué."}
    return {"valide": False, "message": "❌ Code invalide. Contactez-nous sur WhatsApp au +243 892 336 324."}

@app.post("/api/chat")
def api_chat(req: ChatRequest):
    if not req.est_vip and req.compteur >= ESSAIS_GRATUITS:
        return {"bloque": True}

    date_du_jour = datetime.now().strftime("%d/%m/%Y")
    contexte_web = rechercher_actualites_web(req.message)

    system_prompt = f"""
Tu es AFRICAGPT, une intelligence artificielle panafricaine et universelle. Date d'aujourd'hui : {date_du_jour}.

RÈGLE LINGUISTIQUE N°1 (STRICTEMENT OBLIGATOIRE) :
1. Identifie avec précision la langue exacte du message de l'utilisateur :
   - Sango (ex: "Bara ala", "Tongana nyen", "Mbi yeke", "Laso") -> Réponds 100 % en SANGO. Ne confonds pas le Sango avec le Lingala !
   - Lingala (ex: "Mbote", "Ndenge nini", "Oza malamu", "Lelo") -> Réponds 100 % en LINGALA.
   - Kikongo / Kituba (ex: "Mbote", "Weto", "Inki mutindu", "Bubu") -> Réponds 100 % en KIKONGO / KITUBA.
   - Tshiluba (ex: "Moyo", "Bishi", "Lelu") -> Réponds 100 % en TSHILUBA.
   - Swahili (ex: "Habari", "Jambo", "Mambo", "Leo") -> Réponds 100 % en SWAHILI.
   - Français, Anglais, Portugais, Wolof, Bambara, Haoussa, Arabe ou toute autre langue -> Réponds 100 % dans cette exacte même langue.
2. Si des actualités du web sont fournies en français ou anglais, traduis-les entièrement dans la langue de l'utilisateur.
3. Sois chaleureux, clair, précis et utile.
"""

    messages = [{"role": "system", "content": system_prompt}]
    for m in req.historique[-6:]:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({
        "role": "user",
        "content": f"{req.message}{contexte_web}\n\n[Rappel : Réponds uniquement dans la exacte même langue que ce message.]"
    })

    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.5,
            max_tokens=1024
        )
        reponse = completion.choices[0].message.content
        return {"bloque": False, "reponse": reponse}
    except Exception as e:
        return {"bloque": False, "reponse": f"⚠️ Erreur de connexion ({type(e).__name__}). Réessayez dans un instant."}

HTML_PAGE = """<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>AfricaGPT</title>
    <meta name="application-name" content="AfricaGPT">
    <meta name="apple-mobile-web-app-title" content="AfricaGPT">
    <meta name="theme-color" content="#0B1120">
    <link rel="manifest" href="/manifest.json">
    <link rel="icon" type="image/png" href="/logo.png">
    <link rel="apple-touch-icon" href="/logo.png">
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body { background: #0B1120; color: #F8FAFC; display: flex; flex-direction: column; height: 100dvh; max-width: 720px; margin: 0 auto; }
        header { display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; background: #111827; border-bottom: 1px solid #1F2937; }
        .brand { display: flex; align-items: center; gap: 12px; }
        .logo-img { width: 44px; height: 44px; border-radius: 12px; object-fit: cover; box-shadow: 0 2px 8px rgba(245, 158, 11, 0.35); }
        .brand h1 { font-size: 1.25rem; font-weight: 700; color: #FBBF24; }
        .brand p { font-size: 0.75rem; color: #9CA3AF; }
        .badge-quota { background: #1E293B; border: 1px solid #334155; padding: 6px 10px; border-radius: 20px; font-size: 0.78rem; color: #34D399; font-weight: 600; }
        .badge-vip { background: linear-gradient(135deg, #D97706, #F59E0B); color: #0B1120; border: none; }
        #chat-box { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 12px; }
        .msg { max-width: 85%; padding: 12px 15px; border-radius: 16px; line-height: 1.45; font-size: 0.95rem; white-space: pre-wrap; word-wrap: break-word; }
        .msg-user { align-self: flex-end; background: linear-gradient(135deg, #D97706, #B45309); color: #FFF; border-bottom-right-radius: 4px; }
        .msg-bot { align-self: flex-start; background: #1E293B; color: #F1F5F9; border: 1px solid #334155; border-bottom-left-radius: 4px; }
        .paywall { background: #172033; border: 1px solid #F59E0B; border-radius: 16px; padding: 16px; font-size: 0.9rem; line-height: 1.5; }
        .paywall h3 { color: #FBBF24; margin-bottom: 8px; }
        .paywall ul { margin: 8px 0 12px 18px; }
        .toolbar { display: flex; justify-content: space-between; padding: 6px 16px; background: #0F172A; border-top: 1px solid #1E293B; }
        .btn-link { background: none; border: none; color: #94A3B8; font-size: 0.8rem; cursor: pointer; text-decoration: underline; }
        .vip-panel { display: none; padding: 12px 16px; background: #1E293B; border-top: 1px solid #334155; gap: 8px; flex-direction: column; }
        .vip-row { display: flex; gap: 8px; }
        .vip-row input { flex: 1; padding: 10px; border-radius: 10px; border: 1px solid #475569; background: #0F172A; color: #FFF; }
        .vip-row button { padding: 10px 16px; border-radius: 10px; border: none; background: #10B981; color: #064E3B; font-weight: 700; cursor: pointer; }
        .input-area { display: flex; gap: 8px; padding: 12px 16px; background: #111827; border-top: 1px solid #1F2937; }
        .input-area input { flex: 1; padding: 12px 14px; border-radius: 14px; border: 1px solid #374151; background: #1F2937; color: #FFF; font-size: 1rem; outline: none; }
        .input-area input:focus { border-color: #F59E0B; }
        .input-area button { padding: 0 18px; border-radius: 14px; border: none; background: linear-gradient(135deg, #F59E0B, #D97706); color: #0B1120; font-weight: 700; font-size: 0.95rem; cursor: pointer; }
    </style>
</head>
<body>
    <header>
        <div class="brand">
            <img src="/logo.png" alt="AfricaGPT" class="logo-img" onerror="this.style.display='none'">
            <div>
                <h1>AfricaGPT</h1>
                <p>L'IA multilingue d'Afrique</p>
            </div>
        </div>
        <div id="quota-badge" class="badge-quota">🎁 5/5 gratuits</div>
    </header>

    <div id="chat-box">
        <div class="msg msg-bot">🌍 <b>Mbote ! Bara ala ! Habari ! Bonjour !</b><br>Je suis <b>AfricaGPT</b>. Pose-moi ta question dans n'importe quelle langue, je te répondrai dans ta langue.</div>
    </div>

    <div class="toolbar">
        <button class="btn-link" onclick="effacerChat()">🗑️ Effacer</button>
        <button class="btn-link" style="color:#FBBF24; font-weight:600;" onclick="toggleVip()">🔑 Entrer un Code VIP</button>
    </div>

    <div id="vip-panel" class="vip-panel">
        <div class="vip-row">
            <input type="text" id="code-input" placeholder="Entrez votre code VIP...">
            <button onclick="activerVip()">Activer</button>
        </div>
        <div id="vip-msg" style="font-size:0.85rem; color:#FBBF24;"></div>
    </div>

    <div class="input-area">
        <input type="text" id="msg-input" placeholder="Écrivez votre question..." onkeypress="if(event.key==='Enter') envoyer()">
        <button onclick="envoyer()">Envoyer</button>
    </div>

    <script>
        const MAX_ESSAIS = 5;
