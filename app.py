import os
import glob
from datetime import datetime
import gradio as gr
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from groq import Groq
from duckduckgo_search import DDGS

# Connexion sécurisée via les variables d'environnement Render
API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
client = Groq(api_key=API_KEY)

# Configuration commerciale (5 essais gratuits + Grille tarifaire complète)
ESSAIS_GRATUITS = 5
INFOS_PAIEMENT = """
🔒 **Vos 5 questions d'essai gratuites sont terminées.**

Pour débloquer **AfricaGPT** en accès illimité, choisissez votre formule :

👤 **USAGE PERSONNEL (Individu — Offre de lancement) :**
* **Mensuel :** 2 $ / mois *(ou 5 500 FC)*
* **Annuel :** 20 $ / an *(ou 55 000 FC — 2 mois offerts)*

🤝 **ONG LOCALES & ASSOCIATIONS (ASBL) :**
* **Mensuel :** 8 $ / mois *(ou 22 000 FC)*
* **Annuel :** 80 $ / an *(ou 220 000 FC — 2 mois offerts)*

🏢 **SOCIÉTÉS / ENTREPRISES :**
* **Mensuel :** 15 $ / mois *(ou 42 000 FC)*
* **Annuel :** 150 $ / an *(ou 420 000 FC — 2 mois offerts)*

🌍 **AGENCES DES NATIONS UNIES (HCR, UNICEF...) & ONGI :**
* **Licence Multi-Utilisateurs / Déploiement sur mesure :** **Sur devis** *(facturation officielle, serveur dédié et personnalisation linguistique)*.

---
### 📲 Comment activer votre accès :
1. **Particuliers, ASBL & PME :** Envoyez le montant par **Orange Money** au **`+243 892 336 324`** *(Nom du titulaire : **KONGAWI PATRICK MICHAEL**)*, puis envoyez la capture du paiement sur **WhatsApp** au **`+243 892 336 324`** pour recevoir votre **Code VIP**.
2. **Institutions & Nations Unies :** Contactez-nous directement sur **WhatsApp** au **`+243 892 336 324`** pour recevoir une offre technique et financière (Proforma).
"""

# Détection automatique de votre image logo (.png)
fichiers_png = glob.glob("*.png")
FICHIER_LOGO = fichiers_png[0] if fichiers_png else None

def verifier_code(code_saisi):
    if not code_saisi or not code_saisi.strip():
        return False, "⚠️ Veuillez entrer un code."
    codes_valides_str = os.environ.get("CODES_VIP", "")
    codes_valides = [c.strip().upper() for c in codes_valides_str.split(",") if c.strip()]
    if code_saisi.strip().upper() in codes_valides:
        return True, "✅ **Code VIP validé ! Accès illimité débloqué.**"
    return False, "❌ **Code invalide.** Vérifiez votre code ou contactez-nous sur WhatsApp au +243 892 336 324."

def extraire_texte(contenu):
    if isinstance(contenu, str):
        return contenu
    if isinstance(contenu, list):
        return " ".join([item.get("text", "") for item in contenu if isinstance(item, dict)])
    return str(contenu)

def rechercher_actualites_web(requete):
    mots_cles_actu = ["actualité", "actualités", "info", "infos", "nouvelle", "nouvelles", "aujourd'hui", "lelo", "sango", "nsango", "news", "today", "score", "match", "prix", "taux"]
    if any(mot in requete.lower() for mot in mots_cles_actu):
        try:
            with DDGS() as ddgs:
                resultats = list(ddgs.text(f"{requete} RDC Afrique", max_results=3))
                if resultats:
                    synthese = "\n".join([f"- {r['title']}: {r['body']}" for r in resultats])
                    return f"\n\n[ACTUALITÉS DU WEB À TRADUIRE DANS LA LANGUE DE L'UTILISATEUR :\n{synthese}]"
        except Exception:
            pass
    return ""

def discuter(message, historique, compteur, est_vip):
    if historique is None:
        historique = []
    if not message or not message.strip():
        return "", historique, compteur, f"🎁 Essais gratuits restants : {max(0, ESSAIS_GRATUITS - compteur)}/{ESSAIS_GRATUITS}"

    if not est_vip and compteur >= ESSAIS_GRATUITS:
        historique.append({"role": "user", "content": message})
        historique.append({"role": "assistant", "content": INFOS_PAIEMENT})
        return "", historique, compteur, f"⚠️ Essais gratuits épuisés (0/{ESSAIS_GRATUITS} restants)."

    date_du_jour = datetime.now().strftime("%d/%m/%Y")
    contexte_web = rechercher_actualites_web(message)

    system_prompt = f"""
Tu es AFRICAGPT, une intelligence artificielle conçue pour servir les populations africaines et de la RDC. Date d'aujourd'hui : {date_du_jour}.

RÈGLE LINGUISTIQUE N°1 (ABSOLUE) :
- Détecte la langue exacte du message de l'utilisateur et réponds 100 % DANS CETTE MÊME LANGUE.
- Si l'utilisateur écrit en LINGALA (ex: Mbote, Ndenge nini, Pesa ngai ba sango ya lelo), réponds TOUJOURS et UNIQUEMENT en LINGALA naturel. Traduis toutes les informations en LINGALA sans aucun mot de français.
- Si l'utilisateur écrit en FRANÇAIS, SWAHILI, KIKONGO, TSHILUBA, ANGLAIS ou toute autre langue, réponds uniquement dans cette même langue.
"""

    messages_groq = [{"role": "system", "content": system_prompt}]
    for msg in historique[-6:]:
        role = msg.get("role", "user")
        texte = extraire_texte(msg.get("content", ""))
        if texte.strip():
            messages_groq.append({"role": role, "content": texte})
    
    messages_groq.append({
        "role": "user",
        "content": f"{message}{contexte_web}\n\n[Instruction : Réponds strictement dans la même langue que la question ci-dessus.]"
    })

    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages_groq,
            temperature=0.6,
            max_completion_tokens=1000
        )
        reponse = completion.choices[0].message.content
    except Exception as e:
        reponse = f"⚠️ Erreur technique ({type(e).__name__}) : Vérifiez votre connexion ou réessayez."

    historique.append({"role": "user", "content": message})
    historique.append({"role": "assistant", "content": reponse})
    
    nouveau_compteur = compteur + 1
    if est_vip:
        statut = "🌟 Mode VIP : Accès illimité"
    else:
        restant = max(0, ESSAIS_GRATUITS - nouveau_compteur)
        statut = f"🎁 Essais gratuits restants : {restant}/{ESSAIS_GRATUITS}"

    return "", historique, nouveau_compteur, statut

def effacer_discussion():
    return []

theme_africagpt = gr.themes.Soft(
    primary_hue="amber",
    secondary_hue="emerald",
    neutral_hue="slate"
)

head_pwa = """
<meta name="application-name" content="AfricaGPT">
<meta name="apple-mobile-web-app-title" content="AfricaGPT">
<meta name="theme-color" content="#0F172A">
<link rel="manifest" href="/manifest.json">
<link rel="apple-touch-icon" href="/app-logo.png">
<link rel="icon" type="image/png" href="/app-logo.png">
"""

with gr.Blocks(title="AfricaGPT", head=head_pwa) as demo:
    compteur_state = gr.State(0)
    vip_state = gr.State(False)

    with gr.Row():
        if FICHIER_LOGO:
            gr.Image(value=FICHIER_LOGO, width=70, height=70, show_label=False, container=False, interactive=False)
        gr.Markdown("# AfricaGPT\n*L'intelligence artificielle multilingue au service de l'Afrique et du monde*")
    
    statut_affichage = gr.Markdown(f"🎁 Essais gratuits restants : {ESSAIS_GRATUITS}/{ESSAIS_GRATUITS}")
    
    chatbot = gr.Chatbot(height=400, label="Discussion avec AfricaGPT")
    
    with gr.Row():
        msg_input = gr.Textbox(placeholder="Posez votre question dans n'importe quelle langue...", show_label=False, scale=4)
        btn_envoyer = gr.Button("Envoyer", variant="primary", scale=1)

    btn_effacer = gr.Button("🗑️ Effacer la conversation", size="sm")

    with gr.Accordion("🔑 Débloquer l'accès illimité (Code VIP)", open=False):
        with gr.Row():
            code_input = gr.Textbox(placeholder="Entrez votre code VIP reçu après paiement...", show_label=False, scale=3)
            btn_code = gr.Button("Activer", scale=1)
        msg_code = gr.Markdown("")

    btn_envoyer.click(discuter, [msg_input, chatbot, compteur_state, vip_state], [msg_input, chatbot, compteur_state, statut_affichage])
    msg_input.submit(discuter, [msg_input, chatbot, compteur_state, vip_state], [msg_input, chatbot, compteur_state, statut_affichage])
    btn_effacer.click(effacer_discussion, None, [chatbot])
    btn_code.click(verifier_code, [code_input], [vip_state, msg_code])

# Serveur FastAPI pour imposer votre logo et le nom AfricaGPT lors de l'installation mobile
app = FastAPI()

@app.get("/app-logo.png")
def get_logo():
    if FICHIER_LOGO and os.path.exists(FICHIER_LOGO):
        return FileResponse(FICHIER_LOGO, media_type="image/png")
    return JSONResponse({"error": "Logo introuvable"}, status_code=404)

@app.get("/manifest.json")
def get_manifest():
    return JSONResponse({
        "name": "AfricaGPT",
        "short_name": "AfricaGPT",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0F172A",
        "theme_color": "#0F172A",
        "icons": [
            {
                "src": "/app-logo.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ]
    })

app = gr.mount_gradio_app(app, demo, path="/", theme=theme_africagpt, favicon_path=FICHIER_LOGO)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)
