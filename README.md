
# Monitoramento Automático de Sites e Servidores

## 1. Descrição do projeto

Sistema desenvolvido em Python para monitorar automaticamente
a disponibilidade de sites e servidores por meio de requisições HTTP.

O programa identifica falhas, envia alertas para um canal do Discord,
detecta a recuperação dos serviços e registra as verificações
em um arquivo JSON.

Projeto desenvolvido para a disciplina de Automação e
Programabilidade em Redes.

## 2. Problema e objetivo

A indisponibilidade de sites e servidores pode passar despercebida
quando não existe um processo de monitoramento contínuo.

O objetivo deste projeto é automatizar essa verificação,
reduzindo a necessidade de consultas manuais e permitindo
uma resposta mais rápida a falhas.

## 3. Funcionalidades

- Monitoramento de múltiplos sites por HTTP/HTTPS.
- Classificação dos resultados HTTP com uma descrição no terminal.
- Medição do tempo de resposta em milissegundos.
- Detecção de serviços online e offline.
- Resumo por ciclo com cores, contagem e lista de sites por categoria e tempo médio de resposta.
- Alertas do Discord em vermelho para indisponibilidade e em laranja para erros HTTP 4xx.
- Notificação de recuperação em verde, com a duração da falha detectada.
- Resumo geral em azul no Discord, enviado após o primeiro ciclo e em intervalos configuráveis.
- Prevenção de alertas repetidos enquanto a falha persiste.
- Agendamento automático de verificações.
- Armazenamento do histórico em JSON.
- Tratamento de erros de conexão e timeout.
- Configuração de credenciais por variáveis de ambiente.

### Resultados no terminal

O resumo usa cores ANSI no terminal integrado do VS Code no Windows.

| Informação ou categoria | Cor | O que aparece |
| --- | --- | --- |
| Informações gerais | Branco | Título e total de sites monitorados |
| Sites online | Verde | HTTP 200 a 399 |
| Serviços indisponíveis | Vermelho | HTTP 5xx, falhas de conexão e timeouts da requisição |
| Restrições de acesso | Amarelo | HTTP 401 (Autenticação necessária) e 403 (Acesso proibido) |
| Demais erros | Amarelo | HTTP 404 (Página não encontrada), outros HTTP 4xx e falhas fora das demais categorias |
| Tempo médio de resposta | Azul | Média dos tempos registrados em milissegundos |

Nos casos de HTTP 401, 403 e 404, o servidor respondeu e pode continuar
disponível para outras requisições. No resumo, a categoria descreve o
resultado da URL consultada.

Os contadores de falhas aparecem quando há resultados na categoria.
Abaixo dos contadores e da média, cada grupo lista os endereços, os códigos
HTTP e as descrições. Códigos 4xx menos comuns exibem a descrição padrão
do HTTP quando disponível. Falhas sem resposta aparecem com `Sem código HTTP`.
Se uma URL estiver repetida, o resumo usa apenas seu último resultado no
ciclo, inclusive no cálculo da média. A média também inclui tempos de
respostas HTTP de erro e informa quando não há medições.

## 4. Tecnologias utilizadas

- Python
- Requests
- Schedule
- Python-dotenv
- Discord Webhooks
- HTTP/HTTPS
- JSON


## 5. Arquitetura

Fluxo de funcionamento:

```text
Agendador (Schedule)
        |
        v
Programa principal (main.py)
        |
        v
Monitor HTTP (monitor.py)
        |
        v
Sites e servidores
        |
        v
Resultado da verificação
        |
        +----> Histórico JSON
        |
        +----> Detecção de mudança de estado
                    |
                    v
              Discord Webhook
```


O sistema utiliza requisições HTTP para consultar os sites
e uma integração HTTP POST para enviar notificações ao Discord.


## 6. Estrutura do projeto

O projeto está organizado da seguinte forma:

```text
monitoramento-redes/
│
├── main.py
├── monitor.py
├── discord_alert.py
├── config.py
├── historico.py
├── teste_recuperacao.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
└── data/
    └── historico.json (gerado localmente)
```

### Descrição dos arquivos

- **main.py:** controla a execução e o agendamento do monitoramento.
- **monitor.py:** realiza as requisições HTTP e verifica a disponibilidade dos sites.
- **discord_alert.py:** envia os embeds de falha, recuperação e resumo ao Discord.
- **config.py:** carrega e valida as configurações do sistema.
- **historico.py:** registra os resultados das verificações em JSON.
- **teste_recuperacao.py:** simula uma sequência de falhas e recuperação para validar os embeds.
- **requirements.txt:** lista as dependências do projeto.
- **.env.example:** apresenta as variáveis de ambiente necessárias.
- **.gitignore:** impede o versionamento de arquivos privados e temporários.
- **README.md:** contém a documentação do projeto.
- **data/historico.json:** armazena localmente o histórico das verificações.


## 7. Instalação e configuração

### Requisitos

- Python 3.10 ou superior
- Conexão com a internet
- Webhook de um canal do Discord para receber notificações

### Instalação

Clone o repositório:

```bash
git clone https://github.com/AnthonyTLOU7/monitoramento-redes.git
cd monitoramento-redes
```

Crie o ambiente virtual:

```bash
python -m venv .venv
```

Ative o ambiente virtual no Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Crie um arquivo `.env` com base no `.env.example`:

```dotenv
DISCORD_WEBHOOK_URL=COLE_SEU_WEBHOOK_AQUI
CHECK_INTERVAL=30
SUMMARY_INTERVAL=300
```

Execute o programa:

```bash
python main.py
```

Para interromper, pressione Ctrl+C.

Os intervalos são em segundos. Com os valores padrão, o monitor confere as
URLs a cada 30 segundos e envia o resumo geral ao Discord a cada 5 minutos.
Com o webhook ausente ou inválido, o terminal e o histórico continuam ativos.

## 8. Funcionamento dos alertas

O programa verifica o estado dos sites periodicamente. Para as notificações
do Discord, respostas HTTP 200 a 399 contam como sucesso da verificação.

- **Vermelho** para indisponibilidade detectada, erros HTTP 5xx, falhas de conexão e timeouts.
- **Laranja** para HTTP 401 e 403 e para os demais HTTP 4xx, como 404. Nesses casos o servidor respondeu.
- **Verde** quando a URL volta a responder com sucesso.

O monitor envia um alerta na primeira falha de cada sequência e uma
notificação na recuperação. Cada embed informa endereço, código HTTP,
descrição, tempo de resposta e data e hora. A recuperação inclui o início
da falha e o tempo entre a primeira falha detectada e o primeiro sucesso.
Para um erro HTTP 4xx, esse intervalo mede a falha da verificação daquela URL.

O estado e o início das falhas são mantidos em memória durante a execução.
Se o webhook falhar, o programa registra o erro no terminal e continua
as verificações.

### Resumo geral no Discord

O resumo em azul é enviado após o primeiro ciclo e depois conforme
o valor de `SUMMARY_INTERVAL`. Cada envio usa o último ciclo concluído
e inclui a data e a hora, a contagem por categoria, a média de resposta
e os detalhes das URLs. Em listas longas, a exibição dos detalhes é abreviada
e as contagens continuam incluindo todas as URLs. [Limites dos embeds do Discord](https://docs.discord.com/developers/resources/message#embed-limits)

## 9. Histórico em JSON

Cada verificação gera um registro com:

- URL monitorada.
- Data e hora.
- Código HTTP.
- Tempo de resposta.
- Estado online ou offline.
- Descrição da verificação nos novos registros.
- Detalhes do erro de requisição, quando houver.

O histórico é armazenado localmente em `data/historico.json`.

## 10. Testes realizados

- Monitoramento de sites com HTTP 200.
- Identificação de resposta HTTP 503.
- Envio de alertas reais ao Discord.
- Prevenção de alertas duplicados.
- Teste automatizado de falha e recuperação com `python teste_recuperacao.py`.
  O teste valida a duração, as cores dos embeds e a prevenção de alertas repetidos
  com o envio ao Discord simulado.
- Registro automático das verificações em JSON.

## 11. Segurança

A URL do webhook é armazenada no arquivo `.env`.

O arquivo `.gitignore` impede o envio do `.env`,
do ambiente virtual e do histórico local ao GitHub.

O arquivo `.env.example` documenta as variáveis necessárias,
sem divulgar credenciais reais.

## 12. Limitações e melhorias futuras

- Criar uma interface web para acompanhar os servidores.
- Permitir configurar os sites por arquivo externo.
- Implementar relatórios e gráficos.
- Armazenar o histórico em banco de dados.
- Adicionar notificações por e-mail.
- Permitir configurar limites de tempo de resposta.
- Melhorar o desempenho para monitorar muitos servidores.

## 13. Demonstração

A demonstração apresenta:

1. Inicialização do monitoramento.
2. Verificação dos sites configurados.
3. Identificação de falha HTTP 503.
4. Recebimento de alerta no Discord.
5. Registro das verificações em JSON.
6. Teste simulado de queda e recuperação.

### Imagem 1: Monitoramento automático

![Terminal com Google e GitHub online, HTTPBin offline e envio do alerta confirmado](docs/imagens/01-monitoramento-terminal.png)

O terminal mostra as verificações do Google, do GitHub e do HTTPBin. Google e GitHub retornaram HTTP 200, enquanto o HTTPBin retornou HTTP 503. A saída confirma o envio do alerta ao Discord.

### Imagem 2: Alerta no Discord

![Alerta no Discord com código HTTP 503 e tempo de resposta do HTTPBin](docs/imagens/02-alerta-discord.png)

Notificação real enviada pelo sistema ao Discord após detectar uma resposta HTTP 503 do HTTPBin.

### Imagem 3: Histórico JSON

![Registros JSON das verificações do Google, do GitHub e do HTTPBin](docs/imagens/03-historico-json.png)

O histórico em JSON registra a URL, a data e hora, o código HTTP, o tempo de resposta e a disponibilidade de cada site.

### Imagem 4: Queda e recuperação

![Duas notificações no Discord, uma de indisponibilidade e outra de recuperação](docs/imagens/04-recuperacao-discord.png)

Os estados HTTP 503 (indisponível) e HTTP 200 (recuperado) foram simulados. As duas notificações foram realmente enviadas ao Discord durante o teste.
