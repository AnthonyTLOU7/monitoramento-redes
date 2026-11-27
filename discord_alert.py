import requests

from config import obter_webhook
from monitor import classificar_resultado

VERMELHO = 0xE74C3C
LARANJA = 0xE67E22
VERDE = 0x2ECC71
AZUL = 0x3498DB


def _campo(nome, valor, inline=False):
    return {"name": nome, "value": str(valor)[:1024] or "Não informado", "inline": inline}


def _campos_verificacao(resultado):
    codigo = resultado["status_code"]
    tempo = resultado["tempo_resposta_ms"]
    return [
        _campo("Endereço", resultado["url"]),
        _campo("Código HTTP", f"HTTP {codigo}" if codigo is not None else "Sem resposta", True),
        _campo("Descrição", resultado["descricao"]),
        _campo("Tempo de resposta", f"{tempo} ms" if tempo is not None else "Não registrado", True),
        _campo("Data e hora", resultado["data_hora"]),
    ]


def _enviar_embed(titulo, descricao, cor, campos):
    webhook_url = obter_webhook()
    if not webhook_url:
        print("ERRO: Webhook do Discord não configurado.")
        return False

    mensagem = {
        "embeds": [{
            "title": titulo,
            "description": descricao,
            "color": cor,
            "fields": campos,
            "footer": {"text": "Monitoramento Automático de Redes"},
        }],
        "allowed_mentions": {"parse": []},
    }

    try:
        resposta = requests.post(
            webhook_url,
            params={"wait": "true"},
            json=mensagem,
            timeout=10,
        )
        resposta.raise_for_status()
    except requests.exceptions.RequestException as erro:
        status = f" (HTTP {erro.response.status_code})" if erro.response is not None else ""
        print(f"Erro ao enviar ao Discord ({titulo}): {type(erro).__name__}{status}")
        return False

    print(f"Notificação enviada ao Discord ({titulo}).")
    return True


def enviar_alerta(resultado):
    """Envia um alerta de primeira falha da URL monitorada."""
    codigo = resultado["status_code"]
    categoria = classificar_resultado(resultado)
    if categoria == "restricoes":
        titulo = "🔒 Restrição de acesso"
        descricao = "O servidor respondeu e restringiu o acesso à URL monitorada."
        cor = LARANJA
    elif codigo is not None and 400 <= codigo < 500:
        titulo = "⚠️ Erro HTTP na URL monitorada"
        descricao = "O servidor respondeu com um erro HTTP 4xx para esta URL."
        cor = LARANJA
    elif categoria == "indisponiveis":
        titulo = "🚨 Indisponibilidade detectada"
        descricao = (
            "A verificação terminou sem uma resposta HTTP."
            if codigo is None
            else "A URL monitorada respondeu com um erro do servidor."
        )
        cor = VERMELHO
    else:
        titulo = "🚨 Falha na verificação"
        descricao = "A primeira falha da URL monitorada foi detectada."
        cor = VERMELHO

    return _enviar_embed(titulo, descricao, cor, _campos_verificacao(resultado))


def enviar_recuperacao(resultado, inicio_falha=None, duracao_segundos=None):
    """Envia a recuperação e a duração da falha, quando registrada."""
    campos = _campos_verificacao(resultado)
    if inicio_falha is not None and duracao_segundos is not None:
        horas, resto = divmod(int(duracao_segundos), 3600)
        minutos, segundos = divmod(resto, 60)
        campos.extend([
            _campo("Início da falha detectada", inicio_falha),
            _campo("Duração da falha detectada", f"{horas:02d}:{minutos:02d}:{segundos:02d}"),
        ])

    return _enviar_embed(
        "✅ URL recuperada",
        "A URL monitorada voltou a responder com sucesso.",
        VERDE,
        campos,
    )


def enviar_resumo(resumo):
    """Envia os totais e resultados do último ciclo concluído."""
    grupos = resumo["grupos"]
    campos = [_campo("Total monitorado", resumo["total"], True)]
    for titulo, resultados in grupos.items():
        campos.append(_campo(titulo, len(resultados), True))
    campos.extend([
        _campo("Tempo médio de resposta", resumo["tempo_medio"], True),
        _campo("Data e hora do ciclo", resumo["data_hora"]),
    ])

    linhas = [
        " | ".join(campo["value"] for campo in _campos_verificacao(resultado))
        for resultados in grupos.values()
        for resultado in resultados
    ]
    detalhes = "\n".join(linhas) or "Nenhuma URL monitorada no último ciclo."
    if len(detalhes) > 3800:
        detalhes = detalhes[:3800].rsplit("\n", 1)[0]
        detalhes += "\n… A lista foi abreviada. Os totais incluem todas as URLs."

    return _enviar_embed("📊 Resumo geral do monitoramento", detalhes, AZUL, campos)
