
import time
import schedule

from monitor import classificar_resultado, verificar_site
from discord_alert import enviar_alerta, enviar_recuperacao
from config import obter_intervalo, validar_webhook
from historico import salvar_historico

BRANCO = "\033[37m"
VERDE = "\033[32m"
VERMELHO = "\033[31m"
AMARELO = "\033[33m"
AZUL = "\033[94m"
RESET = "\033[0m"

CATEGORIAS_RESUMO = {
    "online": ("Sites online", VERDE),
    "indisponiveis": ("Serviços indisponíveis", VERMELHO),
    "restricoes": ("Restrições de acesso", AMARELO),
    "erros": ("Demais erros", AMARELO),
}

sites = [
    "https://www.google.com",
    "https://www.github.com",
    "https://httpbin.org/status/503"
]

# Obtém o intervalo validado pelo config.py
intervalo = obter_intervalo()

# Guarda o último estado conhecido de cada site
estados_anteriores = {}


def exibir_resumo(resultados_por_site):
    grupos = {categoria: [] for categoria in CATEGORIAS_RESUMO}
    tempos_resposta = []

    for resultado in resultados_por_site.values():
        categoria = classificar_resultado(resultado)
        grupos[categoria].append(resultado)
        tempo_resposta = resultado["tempo_resposta_ms"]
        if tempo_resposta is not None:
            tempos_resposta.append(tempo_resposta)

    print(f"\n{BRANCO}Resumo da verificação{RESET}")
    print(f"{BRANCO}Total de sites monitorados: {len(resultados_por_site)}{RESET}")
    for categoria, (titulo, cor) in CATEGORIAS_RESUMO.items():
        if grupos[categoria] or categoria == "online":
            print(f"{cor}{titulo}: {len(grupos[categoria])}{RESET}")

    texto_media = "sem tempos registrados"
    if tempos_resposta:
        media = sum(tempos_resposta) / len(tempos_resposta)
        texto_media = f"{media:.2f} ms"
    print(f"{AZUL}Tempo médio de resposta: {texto_media}{RESET}")

    for categoria, (titulo, cor) in CATEGORIAS_RESUMO.items():
        if not grupos[categoria]:
            continue

        print(f"\n{cor}{titulo}{RESET}")
        for resultado in grupos[categoria]:
            codigo = resultado["status_code"]
            codigo_http = f"HTTP {codigo}" if codigo is not None else "Sem código HTTP"
            print(
                f"{cor}  - {resultado['url']} | {codigo_http} | {resultado['descricao']}{RESET}"
            )


def executar_monitoramento():
    print("\n================================")
    print("  INICIANDO VERIFICAÇÃO")
    print("================================")

    resultados_por_site = {}

    for site in sites:
        resultado = verificar_site(site)
        resultados_por_site[site] = resultado
        # Registra a verificação em JSON
        salvar_historico(resultado)

        online = resultado["online"]
        status_code = resultado["status_code"]
        tempo_resposta = resultado["tempo_resposta_ms"]
        estado_anterior = estados_anteriores.get(site)

        print(f"\nSite: {site}")
        print(f"Status da verificação: {'ONLINE' if online else 'FALHA'}")
        print(f"Descrição: {resultado['descricao']}")
        print(f"Código HTTP: {status_code if status_code is not None else 'sem resposta'}")
        if tempo_resposta is not None:
            print(f"Tempo: {tempo_resposta} ms")
        else:
            print("Tempo: não registrado")

        if status_code in (401, 403, 404):
            print("O servidor respondeu e pode continuar disponível para outras requisições.")

        if "erro" in resultado:
            print(f"Erro: {resultado['erro']}")

        if estado_anterior is None:
            # Primeira verificação
            if not online:
                enviar_alerta(resultado)

        elif estado_anterior and not online:
            # A verificação anterior teve sucesso e a atual falhou
            print("Nova falha detectada!")
            enviar_alerta(resultado)

        elif not estado_anterior and online:
            # A verificação voltou a ter sucesso
            print("A URL voltou a responder com sucesso!")
            enviar_recuperacao(resultado)

        # Atualiza o estado conhecido
        estados_anteriores[site] = online

    print("\nVerificação finalizada!")
    exibir_resumo(resultados_por_site)


def main():
    print("================================")
    print("  MONITORAMENTO AUTOMÁTICO")
    print("          DE REDES")
    print("================================")

    print(f"Intervalo configurado: {intervalo} segundos")

    # Verifica a configuração do Discord
    if not validar_webhook():
        print("Monitoramento cancelado: configure o webhook.")
        return

    # Primeira verificação imediata
    executar_monitoramento()

    # Agenda verificações periódicas
    schedule.every(intervalo).seconds.do(executar_monitoramento)

    print("\nMonitoramento ativo. Pressione Ctrl+C para parar.")

    try:
        while True:
            schedule.run_pending()
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nMonitoramento encerrado pelo usuário.")


if __name__ == "__main__":
    main()
