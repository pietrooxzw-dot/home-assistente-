# Home Intelligence

Assistente doméstica em desenvolvimento, com foco em conversar em português e, futuramente, integrar dispositivos compatíveis da casa com segurança.

## Estado atual

**Etapa 4 — integração inicial com Groq**

- API criada com FastAPI.
- Painel web responsivo servido pela própria API.
- Chat em português com envio por botão ou Enter.
- Identificador de conversa mantido no navegador para continuar a sessão.
- Histórico persistido localmente em SQLite.
- A IA recebe até as 12 mensagens mais recentes da sessão como contexto.
- Integração preparada para Groq usando a API compatível com OpenAI.
- Modelo padrão: `openai/gpt-oss-20b`.
- Microfone e controle de dispositivos ainda não estão ativos.
- Chaves de API lidas de variáveis de ambiente; nenhum segredo fica no código.
- A aplicação ainda **não controla dispositivos reais**.

## Executar localmente

1. Instale as dependências: `pip install -r requirements.txt`.
2. Configure `GROQ_API_KEY` no ambiente ou em um arquivo `.env` local.
3. Inicie: `uvicorn main:app --reload`.
4. Abra `http://127.0.0.1:8000`.
5. Execute os testes com `pytest`.

O banco SQLite será criado em `data/home_intelligence.db`. Esse arquivo é ignorado pelo Git e permanece no ambiente em que a aplicação roda.

Não envie sua chave de API em conversas, prints ou commits. O arquivo `.env` está no `.gitignore`.

## Segurança e privacidade

A Home Intelligence não deve ouvir continuamente nem enviar áudio para a nuvem sem ativação explícita. Ações físicas só serão adicionadas depois de uma camada de autorização, validação, confirmação quando necessária e registro de comandos. Instalações elétricas devem ser realizadas por um adulto qualificado.

## Memória de longo prazo (primeira versão)

- A pessoa pode guardar fatos explicitamente pelo chat: `Lembre que ...`.
- Pode listar o que foi guardado com `O que você lembra?`.
- Pode apagar um fato exato com `Esqueça que ...`.
- Os fatos são separados por identificador de conversa/navegador e só são enviados ao modelo como contexto dessa conversa.
- Esta versão usa SQLite. Em hospedagem com sistema de arquivos efêmero, os dados podem ser perdidos em reinicializações ou novos deploys; configure armazenamento persistente antes de usar para dados importantes.
- Não guarde senhas, chaves, códigos de acesso ou informações pessoais sensíveis.
