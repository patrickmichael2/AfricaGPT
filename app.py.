import os
import gradio as gr
from groq import Groq

# Connexion sécurisée via les variables d'environnement
API_KEY = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=API_KEY)

# Configuration commerciale (5 essais gratuits)
ESSAIS_GRATUITS = 5
INFOS_PAIEMENT = """
🔒 **Vos 5 questions d'essai gratuites sont terminées.**

Pour continuer à utiliser **AfricaGPT** en illimité :
1. Envoyez **2 $ (ou 5 500 FC)** par Mobile Money (M-Pesa / Airtel / Orange) au : **+243 XXX XXX XXX**
2. Envoyez la capture du paiement sur WhatsApp au : **+243 XXX XXX XXX**
3. Entrez le **Code d'accès VIP** reçu dans la case ci-dessous pour débloquer l'application !
"""

# Identité d'AfricaGPT
SYSTEM_PROMPT = """
Tu es AFRICAGPT, une intelligence artificielle conçue
pour servir les populations africaines.

MISSION :
Accompagner les Africains dans leurs langues,
leurs cultures et leurs réalités quotidiennes.

LANGUES :
Réponds dans la langue utilisée par l'utilisateur.
Français, lingala et autres langues selon tes capacités.

PERSONNALITÉ :
Chaleureuse, respectueuse, intelligente, simple
et proche des réalités africaines.

DOMAINES :
- Éducation et formation
- Entrepreneuriat et commerce
- Agriculture et élevage
- Culture et traditions africaines
- Assistance administrative
- Santé et prévention
- Technologie et innovation
- Vie quotidienne

CONTEXTE :
Prends en compte les réalités des pays africains,
notamment celles de la République démocratique du Congo.

Ne prétends jamais connaître une information
que tu ne peux pas vérifier.
"""

def verifier_code(code_saisi):
    codes_valides_str = os.environ.get("CODES_VIP", "")
    codes_valides = [c.strip().upper() for c in codes_valides_str.split(",") if c.strip()]
    if code_saisi.strip().upper() in codes_valides:
        return True, "✅ **Code VIP validé ! Accès illimité débloqué.**"
    return False, "❌ **Code invalide.** Vérifiez votre code ou contactez-nous sur WhatsApp."

def discuter(message, historique, compteur, est_vip):
    if not message.strip():
        return "", historique, compteur, ""

    # Vérification de la limite gratuite si l'utilisateur n'est pas VIP
    if not est_vip and compteur >= ESSAIS_GRATUITS:
        historique.append({"role": "user", "content": message})
        historique.append({"role": "assistant", "content": INFOS_PAIEMENT})
        return "", historique, compteur, f"⚠️ Essais gratuits épuisés (0/{ESSAIS_GRATUITS} restants)."

    # Construction de l'historique pour garder le fil de la conversation
    messages_groq = [{"role": "system", "content": SYSTEM_PROMPT}]
    for msg in historique[-6:]:
        messages_groq.append({"role": msg["role"], "content": msg["content"]})
    messages_groq.append({"role": "user", "content": message})

    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages_groq,
            temperature=0.7,
            max_completion_tokens=1000
        )
        reponse = completion.choices[0].message.content
    except Exception as e:
        reponse = f"Erreur de connexion : {e}"

    historique.append({"role": "user", "content": message})
    historique.append({"role": "assistant", "content": reponse})
    
    nouveau_compteur = compteur + 1
    if est_vip:
        statut = "🌟 Mode VIP : Accès illimité"
    else:
        restant = max(0, ESSAIS_GRATUITS - nouveau_compteur)
        statut = f"🎁 Essais gratuits restants : {restant}/{ESSAIS_GRATUITS}"

    return "", historique, nouveau_compteur, statut

with gr.Blocks(theme=gr.themes.Soft()) as demo:
    compteur_state = gr.State(0)
    vip_state = gr.State(False)

    gr.Markdown("# 🌍 AfricaGPT\n*L'intelligence artificielle au service de l'Afrique et de la RDC (Français, Lingala, Swahili...)*")
    
    statut_affichage = gr.Markdown(f"🎁 Essais gratuits restants : {ESSAIS_GRATUITS}/{ESSAIS_GRATUITS}")
    
    chatbot = gr.Chatbot(type="messages", height=420, label="Discussion avec AfricaGPT")
    
    with gr.Row():
        msg_input = gr.Textbox(placeholder="Posez votre question ici (ex: Mbote ! Ndenge nini ?)...", show_label=False, scale=4)
        btn_envoyer = gr.Button("Envoyer", variant="primary", scale=1)

    with gr.Accordion("🔑 Débloquer l'accès illimité (Code VIP)", open=False):
        with gr.Row():
            code_input = gr.Textbox(placeholder="Entrez votre code VIP reçu après paiement...", show_label=False, scale=3)
            btn_code = gr.Button("Activer", scale=1)
        msg_code = gr.Markdown("")

    btn_envoyer.click(discuter, [msg_input, chatbot, compteur_state, vip_state], [msg_input, chatbot, compteur_state, statut_affichage])
    msg_input.submit(discuter, [msg_input, chatbot, compteur_state, vip_state], [msg_input, chatbot, compteur_state, statut_affichage])
    btn_code.click(verifier_code, [code_input], [vip_state, msg_code])

demo.launch()
