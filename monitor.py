
import requests
from datetime import datetime
from http import HTTPStatus


DESCRICOES_HTTP = {
    400: "Requisição inválida",
    401: "Autenticação necessária",
    403: "Acesso proibido",
    404: "Página não encontrada",
    405: "Método não permitido",
    408: "Tempo limite da requisição",
    429: "Muitas requisições",
    500: "Erro interno do servidor",
    502: "Gateway inválido",
    503: "Serviço indisponível",
    504: "Tempo limite do gateway",
}

FALHA_CONEXAO = "Falha de conexão"
TEMPO_LIMITE = "Tempo limite excedido (timeout)"


def descrever_erro_http(codigo):
    if codigo in DESCRICOES_HTTP:
        return DESCRICOES_HTTP[codigo]
    if 400 <= codigo < 500:
        try:
            return f"Erro HTTP do cliente ({HTTPStatus(codigo).phrase})"
        except ValueError:
            return "Erro HTTP do cliente"
    if 500 <= codigo < 600:
        return "Erro HTTP do servidor"
    return "Erro HTTP"


def classificar_resultado(resultado):
    """Determina a categoria exibida no resumo do terminal."""
    codigo = resultado["status_code"]
    if resultado["online"]:
        return "online"
    if codigo in (401, 403):
        return "restricoes"
    if codigo is None:
        if resultado["descricao"] in (FALHA_CONEXAO, TEMPO_LIMITE):
            return "indisponiveis"
    elif 500 <= codigo < 600:
        return "indisponiveis"
    return "erros"


def verificar_site(url):
    """Verifica a disponibilidade e o tempo de resposta de um site."""

    data_hora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    try:
        resposta = requests.get(url, timeout=5)

        status_code = resposta.status_code
        tempo_resposta = round(resposta.elapsed.total_seconds() * 1000, 2)

        online = 200 <= status_code < 400
        descricao = "Online" if online else descrever_erro_http(status_code)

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
            descricao = TEMPO_LIMITE
        elif isinstance(erro, requests.exceptions.ConnectionError):
            descricao = FALHA_CONEXAO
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
