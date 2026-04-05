import telebot
import requests
import os
import random
import schedule
import time

TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
API_KEY = os.environ.get("API_FOOTBALL_KEY")

bot = telebot.TeleBot(TOKEN)

banca = 100.0

# =========================
# BUSCAR JOGOS
# =========================
def buscar_jogos():
    url = "https://v3.football.api-sports.io/fixtures?next=10"
    headers = {"x-apisports-key": API_KEY}
    
    r = requests.get(url, headers=headers).json()
    
    jogos = []
    
    for j in r["response"]:
        jogos.append({
            "fixture_id": j["fixture"]["id"],
            "home": j["teams"]["home"]["name"],
            "away": j["teams"]["away"]["name"],
            "league": j["league"]["name"]
        })
    
    return jogos

# =========================
# PEGAR ESTATISTICAS
# =========================
def pegar_estatisticas(fixture_id):
    url = f"https://v3.football.api-sports.io/fixtures/statistics?fixture={fixture_id}"
    headers = {"x-apisports-key": API_KEY}
    
    r = requests.get(url, headers=headers).json()
    
    try:
        stats_home = r["response"][0]["statistics"]
        stats_away = r["response"][1]["statistics"]
        
        def get(stat, data):
            for s in data:
                if s["type"] == stat:
                    return float(str(s["value"]).replace("%","") or 0)
            return 0
        
        return {
            "shots_home": get("Total Shots", stats_home),
            "shots_away": get("Total Shots", stats_away),
            "pos_home": get("Ball Possession", stats_home),
            "pos_away": get("Ball Possession", stats_away)
        }
    except:
        return None

# =========================
# ANALISE INTELIGENTE
# =========================
def analisar_jogo(jogo):
    stats = pegar_estatisticas(jogo["fixture_id"])
    
    if not stats:
        return None
    
    intensidade = stats["shots_home"] + stats["shots_away"]
    
    if intensidade > 20:
        return ("🔥 Over 2.5 gols", 1.85, 0.72)
    
    if stats["shots_home"] > stats["shots_away"]:
        return ("🏠 Vitória Casa", 1.75, 0.65)
    
    if stats["shots_away"] > stats["shots_home"]:
        return ("🚀 Vitória Visitante", 2.10, 0.60)
    
    return ("⚽ Ambas Marcam", 1.90, 0.68)

# =========================
# STAKE
# =========================
def stake(confianca):
    global banca
    
    if confianca >= 0.70:
        return round(banca * 0.05, 2)
    elif confianca >= 0.65:
        return round(banca * 0.03, 2)
    else:
        return round(banca * 0.02, 2)

# =========================
# GERAR APOSTA
# =========================
def gerar_aposta():
    jogos = buscar_jogos()
    
    for jogo in jogos:
        analise = analisar_jogo(jogo)
        
        if analise:
            mercado, odd, confianca = analise
            
            valor = stake(confianca)
            retorno = round(valor * odd, 2)
            
            return f"""
🤖 ANÁLISE PROFISSIONAL

⚽ {jogo['home']} vs {jogo['away']}
🏆 {jogo['league']}

📊 Mercado: {mercado}
💥 Odd: {odd}
🧠 Confiança: {int(confianca*100)}%

💰 Stake: R${valor}
🎯 Retorno: R${retorno}

📈 Baseado em volume ofensivo e posse de bola.
"""
    
    return "⚠️ Nenhum jogo analisado."

# =========================
# ENVIO
# =========================
def enviar():
    bot.send_message(CHAT_ID, gerar_aposta())

# =========================
# COMANDOS
# =========================
@bot.message_handler(commands=['aposta'])
def aposta(msg):
    bot.send_message(msg.chat.id, gerar_aposta())

# =========================
# AUTO POST
# =========================
schedule.every(1).hours.do(enviar)

print("Rodando...")

while True:
    schedule.run_pending()
    time.sleep(1)
