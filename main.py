
import time
import schedule

from monitor import verificar_site
from discord_alert import enviar_alerta, enviar_recuperacao
from config import obter_intervalo, validar_webhook
from historico import salvar_historico

sites = [
    "https://www.google.com",
    "https://www.github.com",
    "https://httpbin.org/status/503"
]

# Obtém o intervalo validado pelo config.py
intervalo = obter_intervalo()

# Guarda o último estado conhecido de cada site
estados_anteriores = {}


def executar_monitoramento():
    print("\n================================")
    print("  INICIANDO VERIFICAÇÃO")
    print("================================")

    total_sites = len(sites)
    total_online = 0
    tempos_resposta = []

    for site in sites:
        resultado = verificar_site(site)
        # Registra a verificação em JSON
        salvar_historico(resultado)

        online = resultado["online"]
        status_code = resultado["status_code"]
        tempo_resposta = resultado["tempo_resposta_ms"]
        estado_anterior = estados_anteriores.get(site)

        if online:
            total_online += 1
        if tempo_resposta is not None:
            tempos_resposta.append(tempo_resposta)

        print(f"\nSite: {site}")
        print(f"Status da verificação: {'ONLINE' if online else 'OFFLINE'}")
        print(f"Descrição: {resultado['descricao']}")
        print(f"Código HTTP: {status_code if status_code is not None else 'sem resposta'}")
        if tempo_resposta is not None:
            print(f"Tempo: {tempo_resposta} ms")
        else:
            print("Tempo: não registrado")

        if status_code in (403, 404):
            print("O servidor respondeu e pode continuar disponível para outras requisições.")

        if "erro" in resultado:
            print(f"Erro: {resultado['erro']}")

        if estado_anterior is None:
            # Primeira verificação
            if not online:
                enviar_alerta(resultado)

        elif estado_anterior and not online:
            # O servidor estava online e ficou offline
            print("Nova falha detectada!")
            enviar_alerta(resultado)

        elif not estado_anterior and online:
            # O servidor estava offline e voltou a funcionar
            print("Servidor recuperado!")
            enviar_recuperacao(resultado)

        # Atualiza o estado conhecido
        estados_anteriores[site] = online

    print("\nVerificação finalizada!")
    print("\nResumo da verificação")
    print(f"Total de sites monitorados: {total_sites}")
    print(f"Sites online: {total_online}")
    print(f"Sites offline: {total_sites - total_online}")
    if tempos_resposta:
        media = sum(tempos_resposta) / len(tempos_resposta)
        print(f"Tempo médio de resposta: {media:.2f} ms")
    else:
        print("Tempo médio de resposta: sem tempos registrados")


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
