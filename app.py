import os
import glob
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse, Response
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
   - Sango (ex: "Bara ala", "Bara ma", "Tongana nyen", "Mbi yeke", "Laso") -> Réponds 100 % en SANGO. Ne confonds pas le Sango avec le Lingala !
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
            model="openai/gpt-oss-20b",
            messages=messages,
            temperature=0.5,
            max_completion_tokens=1024
        )
        reponse = completion.choices[0].message.content
        return {"bloque": False, "reponse": reponse}
    except Exception as e:
        return {"bloque": False, "reponse": f"⚠️ Erreur de connexion ({type(e).__name__}). Réessayez dans un instant."}

@app.get("/")
def index():
    return FileResponse("index.html")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)
