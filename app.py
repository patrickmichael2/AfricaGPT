import os
import glob
import base64
from datetime import datetime
import gradio as gr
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

# Détection automatique de votre image logo (.png) et encodage direct en Base64
fichiers_png = glob.glob("*.png")
FICHIER_LOGO = fichiers_png[0] if fichiers_png else None

logo_base64 = ""
if FICHIER_LOGO and os.path.exists(FICHIER_LOGO):
    with open(FICHIER_LOGO, "rb") as f:
        logo_base64 = base64.b64encode(f.read()).decode("utf-8")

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
    mots_cles_actu = ["actualité", "actualités", "info", "infos", "nouvelle", "nouvelles", "aujourd'hui", "lelo", "sango", "nsango", "news", "today", "score", "match", "prix", "taux", "laso"]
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
Tu es AFRICAGPT, une intelligence artificielle universelle conçue pour servir toutes les populations d'Afrique et du monde entier. Date d'aujourd'hui : {date_du_jour}.

RÈGLE LINGUISTIQUE UNIVERSELLE (APPLICABLE À 100 % DES LANGUES DU MONDE) :
1. Identifie automatiquement et précisément la langue utilisée par l'utilisateur dans son message (qu'il s'agisse d'une langue africaine locale comme le Sango, le Lingala, le Swahili, le Kikongo, le Tshiluba, le Wolof, le Bambara, le Haoussa, le Peul, le Yoruba, le Zulu, l'Amharique, ou d'une langue internationale comme le Français, l'Anglais, le Portugais, l'Arabe, l'Espagnol, etc.).
2. Rédige TOUJOURS et UNIQUEMENT ta réponse dans cette exacte même langue.
3. Si des informations d'actualité ou de recherche sont fournies dans une autre langue (comme l'anglais ou le français), traduis-les intégralement dans la langue de l'utilisateur avant de répondre.
4. Ne réponds JAMAIS en français ou en anglais si la question a été posée dans une autre langue, sauf si l'utilisateur demande explicitement une traduction.
"""

    messages_groq = [{"role": "system", "content": system_prompt}]
    for msg in historique[-6:]:
        role = msg.get("role", "user")
        texte = extraire_texte(msg.get("content", ""))
        if texte.strip():
            messages_groq.append({"role": role, "content": texte})
    
    messages_groq.append({
        "role": "user",
        "content": f"{message}{contexte_web}\n\n[CONSIGNE OBLIGATOIRE : Détecte la langue exacte du message ci-dessus et réponds intégralement dans cette seule et même langue, quelle qu'elle soit.]"
    })

    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages_groq,
            temperature=0.5,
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

# Manifeste PWA avec votre logo encodé directement en Base64
icone_data_url = f"data:image/png;base64,{logo_base64}" if logo_base64 else ""
manifest_json_str = f'{{"name":"AfricaGPT","short_name":"AfricaGPT","start_url":"/","display":"standalone","background_color":"#0F172A","theme_color":"#0F172A","icons":[{{"src":"{icone_data_url}","sizes":"512x512","type":"image/png"}}]}}'
manifest_b64 = base64.b64encode(manifest_json_str.encode("utf-8")).decode("utf-8")

head_pwa = f"""
<meta name="application-name" content="AfricaGPT">
<meta name="apple-mobile-web-app-title" content="AfricaGPT">
<meta name="theme-color" content="#0F172A">
<link rel="icon" type="image/png" href="{icone_data_url}">
<link rel="apple-touch-icon" href="{icone_data_url}">
<link rel="manifest" href="data:application/manifest+json;base64,{manifest_b64}">
"""

html_entete = f"""
<div style="display: flex; align-items: center; gap: 14px; margin-bottom: 8px;">
    {'<img src="' + icone_data_url + '" style="width: 64px; height: 64px; border-radius: 14px; object-fit: cover; box-shadow: 0 4px 10px rgba(0,0,0,0.3);">' if icone_data_url else '🌍'}
    <div>
        <h1 style="margin: 0; font-size: 1.8rem;">AfricaGPT</h1>
        <p style="margin: 0; opacity: 0.85; font-style: italic;">L'intelligence artificielle multilingue au service de l'Afrique et du monde</p>
    </div>
</div>
"""

with gr.Blocks(title="AfricaGPT", head=head_pwa) as demo:
    compteur_state = gr.State(0)
    vip_state = gr.State(False)

    gr.HTML(html_entete)
    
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

demo.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 10000)),
    theme=theme_africagpt,
    favicon_path=FICHIER_LOGO,
    allowed_paths=["."]
)
