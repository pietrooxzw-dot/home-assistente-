# Home Intelligence

Central de controle doméstico com IA, focada em comandar dispositivos compatíveis por linguagem natural. A lista de compras é uma função secundária.

## Estado atual

- API FastAPI com painel web responsivo.
- Chat em português com envio por botão ou Enter.
- Histórico de conversas separado, com lista no painel e opção de reabrir conversas antigas.
- A memória central da casa é compartilhada entre todas as conversas.
- O usuário pode guardar fatos com `Lembre que ...`, listar com `O que você lembra?` e apagar com `Esqueça que ...`.
- A IA recebe as 12 mensagens mais recentes da conversa aberta e as informações da memória central.
- Integração Groq pela API compatível com OpenAI; modelo padrão `openai/gpt-oss-20b`.
- Lista de compras integrada ao chat e ao painel, com armazenamento SQLite.
- A aplicação ainda **não controla dispositivos reais pelo chat**.

## Variáveis de ambiente

Configure no serviço de hospedagem:

- `GROQ_API_KEY`: chave privada da API Groq.
- `APP_ACCESS_PASSWORD`: senha privada para acessar conversas e memória. Não compartilhe essa senha nem a envie pelo chat.
- `DATABASE_PATH`: caminho do banco SQLite. Em um disco persistente do Render montado em `/var/data`, use `/var/data/home_intelligence.db`.
- `HOME_ASSISTANT_URL`: endereço privado/seguro da API do Home Assistant (quando a conexão remota estiver pronta).
- `HOME_ASSISTANT_TOKEN`: token de acesso do Home Assistant. Mantenha-o somente como segredo do servidor.
- `HOME_ASSISTANT_TIMEOUT`: tempo limite das chamadas ao Home Assistant, em segundos (padrão: 5).

A API de conversas e memória exige a senha configurada em `APP_ACCESS_PASSWORD`. O painel solicita a senha e a mantém apenas na sessão atual do navegador.

## Persistência no Render

O SQLite guarda conversas e memória no servidor. O sistema de arquivos padrão de serviços hospedados pode ser efêmero: os dados podem sumir em reinicializações ou novos deploys. Para manter os dados, adicione um Persistent Disk ao serviço Render, monte-o em `/var/data` e configure `DATABASE_PATH=/var/data/home_intelligence.db`. A disponibilidade de disco persistente depende do plano do serviço. Não considere a memória permanente até configurar e testar esse armazenamento.

## Executar localmente

1. Instale: `pip install -r requirements.txt`.
2. Configure `GROQ_API_KEY` e `APP_ACCESS_PASSWORD` no ambiente ou em `.env`.
3. Inicie: `uvicorn main:app --reload`.
4. Abra `http://127.0.0.1:8000`.

O banco padrão local é `data/home_intelligence.db`. O arquivo de dados e `.env` não devem ser enviados ao Git.

## Privacidade e segurança

O projeto ainda está em desenvolvimento. Use uma senha forte e exclusiva. Não guarde senhas de outros serviços, chaves de API, códigos de acesso ou dados pessoais sensíveis na memória da casa. A senha de acesso protege os endpoints do painel, mas ainda não substitui uma solução completa de contas individuais, limitação de tentativas e controles avançados.

A Home Intelligence não deve ouvir continuamente nem enviar áudio para a nuvem sem ativação explícita. Ações físicas só serão adicionadas depois de autorização, validação, confirmação quando necessária e registro de comandos. Instalações elétricas devem ser realizadas por um adulto qualificado.


## Integração residencial (preparação)

A ponte Home Assistant está preparada, mas permanece desativada até que `HOME_ASSISTANT_URL` e `HOME_ASSISTANT_TOKEN` sejam configurados como variáveis privadas no servidor. Nunca coloque o token no frontend, no repositório ou no chat. Os endpoints protegidos `/api/home/status` e `/api/home/devices` informam a conexão e listam somente luzes, ventiladores e media players compatíveis. A ponte aceita internamente apenas serviços `turn_on` e `turn_off` para esses domínios; ainda não existe execução de comandos físicos pelo chat. A conexão remota entre Render e a rede doméstica precisa ser configurada por um canal seguro antes de habilitar ações.
