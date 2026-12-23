# Home Intelligence

Assistente doméstica em desenvolvimento, com foco em conversar em português e, futuramente, integrar dispositivos compatíveis da casa com segurança.

## Estado atual

**Etapa 3 — painel web inicial**

- API criada com FastAPI.
- Painel web responsivo servido pela própria API.
- Chat em português com envio por botão ou Enter.
- Identificador de conversa mantido no navegador para continuar a sessão.
- Histórico persistido localmente em SQLite.
- A IA recebe até as 12 mensagens mais recentes da sessão como contexto.
- Interface preparada visualmente para futuras funções; microfone e controle de dispositivos ainda não estão ativos.
- Chaves de API lidas de variáveis de ambiente; nenhum segredo fica no código.
- A aplicação ainda **não controla dispositivos reais**.

## Estrutura

```text
home-assistente-/
├── app/
│   ├── ai/
│   │   └── engine.py
│   ├── core/
│   │   └── config.py
│   ├── dashboard/
│   │   ├── app.js
│   │   ├── index.html
│   │   └── styles.css
│   └── memory/
│       └── store.py
├── data/
│   └── .gitkeep
├── tests/
│   └── test_memory.py
├── .env.example
├── .gitignore
├── main.py
└── requirements.txt
```

## Requisitos

- Python 3.10 ou superior.
- Uma chave de API do provedor de IA para habilitar respostas inteligentes.

## Executar localmente

1. Crie e ative um ambiente virtual.
2. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

3. Copie `.env.example` para `.env` e configure `OPENAI_API_KEY` localmente.
4. Inicie a aplicação:

   ```bash
   uvicorn main:app --reload
   ```

5. Abra `http://127.0.0.1:8000` para acessar o painel.
6. Abra `http://127.0.0.1:8000/docs` para consultar a API.
7. Execute os testes com `pytest`.

O banco SQLite será criado em `data/home_intelligence.db`. Esse arquivo é ignorado pelo Git e permanece no ambiente em que a aplicação roda.

Não envie sua chave de API em conversas, prints ou commits. O arquivo `.env` está no `.gitignore`.

## Memória de conversas

Na primeira chamada de `POST /api/chat`, a API cria um identificador de conversa e o devolve como `conversation_id`. Nas mensagens seguintes, envie esse mesmo identificador para recuperar o contexto. O painel mantém o identificador no armazenamento local do navegador. O botão "Nova conversa" inicia uma sessão separada.

A memória SQLite fica no ambiente que executa a aplicação, não no navegador e não no GitHub.

## Próximas etapas

1. Executar e validar o projeto em um ambiente real.
2. Melhorar histórico e gerenciamento de conversas.
3. Adicionar voz em português com ativação explícita do microfone.
4. Integrar gradualmente Home Assistant e dispositivos compatíveis, com permissões, confirmações para ações sensíveis e registro de comandos.

## Segurança e privacidade

A Home Intelligence não deve ouvir continuamente nem enviar áudio para a nuvem sem ativação explícita. Ações físicas só serão adicionadas depois de uma camada de autorização, validação, confirmação quando necessária e verificação do estado do dispositivo. Instalações elétricas devem ser realizadas por um adulto qualificado.
