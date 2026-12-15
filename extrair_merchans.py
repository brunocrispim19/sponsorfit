from youtube_transcript_api import YouTubeTranscriptApi

# 1. Troque pelo ID de uma LIVE / JOGO COMPLETO da CazéTV (aba "Ao vivo" no YouTube)
# Exemplo: em https://www.youtube.com/watch?v=ABC123xyz, cole apenas "ABC123xyz"
VIDEO_ID = "3O89hoRYSUs"

# 2. Marcas e gatilhos comuns nas transmissões da CazéTV
MARCAS_GATILHO = [
    "ifood", "mercado livre", "coca", "itaú", "itau", "vivo",
    "brahma", "ambev", "chevrolet", "decolar", "betnacional",
    "bet365", "superbet", "pagbank", "claro", "amstel", "mcdonald",
    "qr code", "cupom", "aponta a câmera", "aponte a câmera",
    "oferecimento", "patrocínio", "baixe o app", "baixa o app", "desconto"
]

try:
    api = YouTubeTranscriptApi()
    transcricao = list(api.fetch(VIDEO_ID, languages=["pt", "pt-BR"]))
except Exception as erro:
    print(f"Não foi possível baixar a transcrição desse vídeo: {erro}")
    print("Dica: verifique se colou apenas o ID (sem o link inteiro) e se o vídeo tem legendas em português.")
    raise SystemExit(1)

print(f"Total de trechos encontrados no vídeo: {len(transcricao)}\n")

achados = 0
ultimo_tempo = -999
linhas_saida = []

for i, trecho in enumerate(transcricao):
    texto_lower = trecho.text.lower()
    gatilho_encontrado = next((m for m in MARCAS_GATILHO if m in texto_lower), None)

    if gatilho_encontrado:
        # Evita repetir o mesmo merchan dentro de 60 segundos
        if trecho.start - ultimo_tempo < 60:
            continue

        ultimo_tempo = trecho.start
        achados += 1

        # Pega uma janela de contexto (~35-50s ao redor da menção)
        inicio = max(0, i - 3)
        fim = min(len(transcricao), i + 10)
        fala_completa = " ".join(t.text for t in transcricao[inicio:fim])

        minutos = int(trecho.start // 60)
        segundos = int(trecho.start % 60)

        bloco = (
            f"=== MERCHAN #{achados} | Tempo: {minutos:02d}:{segundos:02d} | Gatilho: {gatilho_encontrado} ===\n"
            f"{fala_completa}\n"
        )
        print(bloco)
        linhas_saida.append(bloco)

        if achados >= 12:
            break

if linhas_saida:
    with open("merchans_extraidos.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(linhas_saida))
    print(f"Pronto! {achados} merchans salvos em 'merchans_extraidos.txt'.")
else:
    print("Nenhum merchan encontrado com esses gatilhos. Tente outro vídeo de jogo completo (aba 'Ao vivo').")