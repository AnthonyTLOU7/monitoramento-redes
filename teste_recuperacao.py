from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

import requests

import main
from discord_alert import AZUL, LARANJA, VERDE, VERMELHO, enviar_resumo


class TesteRecuperacao(unittest.TestCase):
    def test_uma_notificacao_por_transicao_e_duracao_da_falha(self):
        url = "https://servidor-exemplo.local"
        verificacoes = [
            (200, "Online", "12:00:00"),
            (503, "Serviço indisponível", "12:00:30"),
            (503, "Serviço indisponível", "12:01:00"),
            (200, "Online", "12:01:30"),
            (403, "Acesso proibido", "12:02:00"),
            (404, "Página não encontrada", "12:02:30"),
            (200, "Online", "12:03:00"),
        ]
        resultados = [
            {
                "url": url,
                "status_code": codigo,
                "descricao": descricao,
                "data_hora": f"01/01/2026 {hora}",
                "tempo_resposta_ms": 150.0,
                "online": 200 <= codigo < 400,
            }
            for codigo, descricao, hora in verificacoes
        ]
        resposta_discord = requests.Response()
        resposta_discord.status_code = 200

        with (
            patch.object(main, "sites", [url]),
            patch.object(main, "estados_anteriores", {}),
            patch.object(main, "falhas_em_andamento", {}),
            patch.object(main, "verificar_site", side_effect=resultados),
            patch.object(main, "salvar_historico") as salvar,
            patch("main.time.monotonic", side_effect=range(0, 210, 30)),
            patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": "https://discord.com/api/webhooks/test/test"}),
            patch("discord_alert.requests.post", return_value=resposta_discord) as post,
            redirect_stdout(StringIO()) as saida,
        ):
            for _ in resultados:
                resumo = main.executar_monitoramento()
            self.assertTrue(enviar_resumo(resumo))
            self.assertEqual(salvar.call_count, len(resultados))
            self.assertEqual(main.falhas_em_andamento, {})

        embeds = [chamada.kwargs["json"]["embeds"][0] for chamada in post.call_args_list]
        self.assertEqual([embed["color"] for embed in embeds], [VERMELHO, VERDE, LARANJA, VERDE, AZUL])
        campos = [{campo["name"]: campo["value"] for campo in embed["fields"]} for embed in embeds]
        self.assertEqual(campos[0]["Endereço"], url)
        self.assertEqual(campos[0]["Código HTTP"], "HTTP 503")
        self.assertEqual(campos[0]["Descrição"], "Serviço indisponível")
        self.assertEqual(campos[0]["Tempo de resposta"], "150.0 ms")
        self.assertEqual(campos[0]["Data e hora"], "01/01/2026 12:00:30")
        self.assertEqual(campos[1]["Início da falha detectada"], "01/01/2026 12:00:30")
        self.assertEqual(campos[1]["Duração da falha detectada"], "00:01:00")
        self.assertEqual(campos[2]["Código HTTP"], "HTTP 403")
        self.assertEqual(campos[3]["Início da falha detectada"], "01/01/2026 12:02:00")
        self.assertEqual(campos[3]["Duração da falha detectada"], "00:01:00")
        self.assertEqual(campos[4]["Total monitorado"], "1")
        self.assertIn(url, embeds[4]["description"])
        self.assertIn("\033[32mSites online: 1\033[0m", saida.getvalue())


if __name__ == "__main__":
    unittest.main()
