
import time
from datetime import datetime

import schedule

from monitor import classificar_resultado, verificar_site
from discord_alert import enviar_alerta, enviar_recuperacao, enviar_resumo
from config import obter_intervalo, obter_intervalo_resumo, validar_webhook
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
intervalo_resumo = obter_intervalo_resumo()

# Guarda o último estado conhecido de cada site
estados_anteriores = {}
falhas_em_andamento = {}


def montar_resumo(resultados_por_site):
    grupos = {titulo: [] for titulo, _ in CATEGORIAS_RESUMO.values()}
    tempos_resposta = []

    for resultado in resultados_por_site.values():
        categoria = classificar_resultado(resultado)
        titulo, _ = CATEGORIAS_RESUMO[categoria]
        grupos[titulo].append(resultado)
        tempo_resposta = resultado["tempo_resposta_ms"]
        if tempo_resposta is not None:
            tempos_resposta.append(tempo_resposta)

    texto_media = "sem tempos registrados"
    if tempos_resposta:
        media = sum(tempos_resposta) / len(tempos_resposta)
        texto_media = f"{media:.2f} ms"
    return {
        "total": len(resultados_por_site),
        "grupos": grupos,
        "tempo_medio": texto_media,
        "data_hora": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
    }


def exibir_resumo(resumo):
    grupos = resumo["grupos"]
    print(f"\n{BRANCO}Resumo da verificação{RESET}")
    print(f"{BRANCO}Total de sites monitorados: {resumo['total']}{RESET}")
    for categoria, (titulo, cor) in CATEGORIAS_RESUMO.items():
        if grupos[titulo] or categoria == "online":
            print(f"{cor}{titulo}: {len(grupos[titulo])}{RESET}")

    print(f"{AZUL}Tempo médio de resposta: {resumo['tempo_medio']}{RESET}")

    for titulo, cor in CATEGORIAS_RESUMO.values():
        if not grupos[titulo]:
            continue

        print(f"\n{cor}{titulo}{RESET}")
        for resultado in grupos[titulo]:
            codigo = resultado["status_code"]
            codigo_http = f"HTTP {codigo}" if codigo is not None else "Sem código HTTP"
            print(
                f"{cor}  - {resultado['url']} | {codigo_http} | {resultado['descricao']}{RESET}"
            )


def executar_monitoramento(notificar=True):
    print("\n================================")
    print("  INICIANDO VERIFICAÇÃO")
    print("================================")

    resultados_por_site = {}

    for site in sites:
        resultado = verificar_site(site)
        instante = time.monotonic()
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

        if not online and estado_anterior is not False:
            falhas_em_andamento[site] = (resultado["data_hora"], instante)
            if estado_anterior:
                print("Nova falha detectada!")
            if notificar:
                enviar_alerta(resultado)

        elif online and estado_anterior is False:
            inicio_falha, instante_inicio = falhas_em_andamento.pop(site)
            print("A URL voltou a responder com sucesso!")
            if notificar:
                enviar_recuperacao(resultado, inicio_falha, instante - instante_inicio)

        # Atualiza o estado conhecido
        estados_anteriores[site] = online

    print("\nVerificação finalizada!")
    resumo = montar_resumo(resultados_por_site)
    exibir_resumo(resumo)
    return resumo


def main():
    print("================================")
    print("  MONITORAMENTO AUTOMÁTICO")
    print("          DE REDES")
    print("================================")

    print(f"Intervalo configurado: {intervalo} segundos")

    discord_ativo = validar_webhook()
    if discord_ativo:
        print(f"Intervalo do resumo no Discord: {intervalo_resumo} segundos")
    else:
        print("Monitoramento ativo com notificações do Discord desativadas.")

    # Primeira verificação imediata
    ultimo_resumo = executar_monitoramento(discord_ativo)
    if discord_ativo:
        enviar_resumo(ultimo_resumo)

    def verificar_e_atualizar_resumo():
        nonlocal ultimo_resumo
        ultimo_resumo = executar_monitoramento(discord_ativo)

    agendador = schedule.Scheduler()
    agendador.every(intervalo).seconds.do(verificar_e_atualizar_resumo)
    if discord_ativo:
        agendador.every(intervalo_resumo).seconds.do(lambda: enviar_resumo(ultimo_resumo))

    print("\nMonitoramento ativo. Pressione Ctrl+C para parar.")

    try:
        while True:
            agendador.run_pending()
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nMonitoramento encerrado pelo usuário.")


if __name__ == "__main__":
    main()
