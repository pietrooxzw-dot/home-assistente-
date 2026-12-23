# Home Intelligence

Assistente doméstica em desenvolvimento, com foco em conversar em português e, futuramente, integrar dispositivos compatíveis da casa com segurança.

## Estado atual

**Etapa 1 — base inicial da API**

- API criada com FastAPI.
- Endpoint de saúde em `/health`.
- Endpoint de conversa em `POST /api/chat`.
- Integração inicial com um provedor de IA via API.
- Chave de API lida de variável de ambiente; nenhum segredo fica no código.
- Nesta etapa, a aplicação **não controla dispositivos reais**.

## Estrutura inicial

```text
home-assistente-/
├── app/
│   ├── ai/
│   │   └── engine.py
│   └── core/
│       └── config.py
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

Não envie sua chave de API em conversas, prints ou commits. O arquivo `.env` está no `.gitignore`.

## Próximas etapas

1. Testes automatizados e validação da API.
2. Memória de conversas com armazenamento local.
3. Interface web simples para conversar.
4. Entrada e saída de voz em português.
5. Integração gradual com Home Assistant e dispositivos compatíveis, sempre com permissões, confirmação para ações sensíveis e registro de comandos.

## Segurança

A Home Intelligence não deve ouvir continuamente nem enviar áudio para a nuvem sem ativação explícita. Ações físicas só serão adicionadas depois de uma camada de autorização, validação, confirmação quando necessária e verificação do estado do dispositivo. Instalações elétricas devem ser realizadas por um adulto qualificado.
