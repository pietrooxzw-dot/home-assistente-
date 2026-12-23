# Home Intelligence

Assistente doméstica em desenvolvimento, com foco em conversar em português e, futuramente, integrar dispositivos compatíveis da casa com segurança.

## Estado atual

**Etapa 2 — memória de conversas**

- API criada com FastAPI.
- Endpoint de saúde em `/health`.
- Endpoint de conversa em `POST /api/chat`.
- Sessões identificadas por `conversation_id`.
- Histórico persistido localmente em SQLite.
- A IA recebe até as 12 mensagens mais recentes da sessão como contexto.
- Testes iniciais para isolamento e ordem do histórico.
- Chaves de API lidas de variáveis de ambiente; nenhum segredo fica no código.
- Nesta etapa, a aplicação **não controla dispositivos reais**.

## Estrutura inicial

```text
home-assistente-/
├── app/
│   ├── ai/
│   │   └── engine.py
│   ├── core/
│   │   └── config.py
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

1. Crie um ambiente virtual.
2. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

3. Copie `.env.example` para `.env` e configure `OPENAI_API_KEY` localmente.
4. Inicie a API:

   ```bash
   uvicorn main:app --reload
   ```

5. Abra `http://127.0.0.1:8000/docs` para testar a API.
6. Execute os testes com `pytest`.

O banco SQLite será criado em `data/home_intelligence.db`. Esse arquivo é ignorado pelo Git e permanece no ambiente em que a aplicação roda.

Não envie sua chave de API em conversas, prints ou commits. O arquivo `.env` está no `.gitignore`.

## Como funciona a memória

Na primeira chamada de `POST /api/chat`, a API cria um identificador de conversa e o devolve como `conversation_id`. Nas mensagens seguintes, envie esse mesmo identificador para recuperar o contexto da conversa. Se não enviar, uma nova sessão será criada.

Exemplo de requisição:

```json
{
  "message": "Oi, Home Intelligence",
  "conversation_id": null
}
```

A resposta inclui o identificador que deve ser reutilizado nas próximas mensagens.

## Próximas etapas

1. Executar e validar a API em um ambiente real.
2. Criar uma interface web simples para conversar.
3. Entrada e saída de voz em português.
4. Integração gradual com Home Assistant e dispositivos compatíveis, sempre com permissões, confirmação para ações sensíveis e registro de comandos.

## Segurança

A memória é local ao ambiente em que a aplicação está instalada. Não coloque o arquivo SQLite no GitHub nem compartilhe conversas sem necessidade. A Home Intelligence não deve ouvir continuamente nem enviar áudio para a nuvem sem ativação explícita. Ações físicas só serão adicionadas depois de uma camada de autorização, validação, confirmação quando necessária e verificação do estado do dispositivo. Instalações elétricas devem ser realizadas por um adulto qualificado.
