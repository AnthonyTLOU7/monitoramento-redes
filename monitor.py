
import requests
from datetime import datetime


DESCRICOES_HTTP = {
    403: "Acesso proibido",
    404: "Página não encontrada",
    500: "Erro interno do servidor",
    503: "Serviço indisponível",
}


def verificar_site(url):
    """Verifica a disponibilidade e o tempo de resposta de um site."""

    data_hora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    try:
        resposta = requests.get(url, timeout=5)

        status_code = resposta.status_code
        tempo_resposta = round(resposta.elapsed.total_seconds() * 1000, 2)

        online = 200 <= status_code < 400
        descricao = "Online" if online else DESCRICOES_HTTP.get(status_code, "Erro HTTP")

        resultado = {
            "url": url,
            "data_hora": data_hora,
            "status_code": status_code,
            "tempo_resposta_ms": tempo_resposta,
            "online": online,
            "descricao": descricao
        }

    except requests.exceptions.RequestException as erro:
        if isinstance(erro, requests.exceptions.Timeout):
            descricao = "Tempo limite excedido (timeout)"
        elif isinstance(erro, requests.exceptions.ConnectionError):
            descricao = "Falha de conexão"
        else:
            descricao = "Falha na requisição"

        resultado = {
            "url": url,
            "data_hora": data_hora,
            "status_code": None,
            "tempo_resposta_ms": None,
            "online": False,
            "descricao": descricao,
            "erro": str(erro)
        }

    return resultado
