
import os
from dotenv import load_dotenv

load_dotenv()


def _obter_intervalo(variavel, padrao):
    try:
        intervalo = int(os.getenv(variavel, str(padrao)))
        if intervalo > 0:
            return intervalo
    except ValueError:
        pass

    print(f"AVISO: {variavel} inválido. Usando {padrao} segundos.")
    return padrao


def obter_intervalo():
    """Obtém o intervalo entre verificações, em segundos."""
    return _obter_intervalo("CHECK_INTERVAL", 30)


def obter_intervalo_resumo():
    """Obtém o intervalo entre resumos do Discord, em segundos."""
    return _obter_intervalo("SUMMARY_INTERVAL", 300)


def obter_webhook():
    return os.getenv("DISCORD_WEBHOOK_URL", "").strip()


def validar_webhook():
    """Verifica se o webhook do Discord está configurado."""

    webhook = obter_webhook()

    if not webhook:
        print("ERRO: Webhook do Discord não configurado.")
        return False

    prefixos_validos = (
        "https://discord.com/api/webhooks/",
        "https://discordapp.com/api/webhooks/"
    )

    if not webhook.startswith(prefixos_validos):
        print("ERRO: Formato da URL do webhook inválido.")
        return False

    return True
