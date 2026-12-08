# Plano de desenvolvimento do cliente GeoNode

A primeira entrega será um cliente Python para consultar datasets pela API REST v2 do GeoNode. A segunda integrará o cliente a um aplicativo Django para propor, revisar e publicar alterações de metadados, com controle de acesso por dataset e histórico de auditoria. Um app React Native para Android e iOS consumirá a API Django. O MVP usará o Django Admin para a revisão. [README.md](README.md)

## Etapas e critérios de aceite

| Etapa | Trabalho | Critério de aceite |
|---|---|---|
| **1. Validar a instância-alvo** | Identificar a versão do GeoNode, preparar datasets de teste e confirmar em homologação os métodos de autenticação, o formato da paginação, os campos editáveis e as permissões efetivas. Usar o guia de instalação e os exemplos como ponto de partida. | Uma conta de teste consegue autenticar, listar datasets e consultar seus detalhes. O contrato de leitura e escrita fica registrado para a versão alvo. |
| **2. Entregar o cliente Python de leitura** | Reaproveitar as operações HTTP de `GeoNodeAIManager` e separar a conexão com GeoNode da inicialização dos SDKs de IA. Implementar configuração por ambiente, timeout, paginação e tratamento de erros de autenticação, autorização, recurso ausente e indisponibilidade. | Listagem e consulta funcionam sem chave de IA. Os testes cobrem múltiplas páginas, catálogo vazio, timeout e respostas de erro. |
| **3. Integrar Django e permissões** | Adaptar os modelos, serializers e ViewSets do exemplo para Django REST Framework e PostgreSQL. Autorizar por usuário, grupo, ação e dataset. Usar o Django Admin para a fila de revisão e o histórico. | Dois usuários com acessos diferentes veem apenas os datasets autorizados, tanto na listagem quanto no acesso direto por ID. A matriz de permissões tem testes por perfil. |
| **4. Implementar revisão, publicação e auditoria** | Registrar versões atual e proposta dos metadados, autor, decisão e comentários. Aplicar a mudança no GeoNode após aprovação. Separar a decisão do curador do resultado da publicação, detectar alterações concorrentes e registrar cada tentativa. | A proposta rejeitada preserva os dados publicados. A aprovada só aparece como publicada após confirmação do GeoNode. Uma falha ou resposta ambígua pode ser reconciliada antes de repetir a escrita. |
| **5. Adicionar enriquecimento com IA** | Integrar inicialmente um provedor configurável entre Claude e OpenAI. Gerar sugestões de resumo, palavras-chave, categoria e pontuação de qualidade. Validar o formato da resposta e mapear categorias à taxonomia da instância antes de submeter a proposta. | O editor compara o original e a sugestão, pode ajustá-la e enviá-la para revisão. Respostas inválidas ou indisponibilidade do provedor preservam os metadados e permitem a edição manual. |
| **6. Entregar o app móvel** | Implementar login, catálogo e detalhe assim que o contrato de leitura estiver disponível. Integrar edição e acompanhamento após a liberação das rotas de propostas. | Um editor autenticado consulta um dataset, envia uma proposta e acompanha a publicação pelo app. |
| **7. Homologar e preparar a operação** | Validar o fluxo completo com contas dos quatro perfis. Configurar segredos, migrações, backup, retenção e acesso aos registros de auditoria. Monitorar falhas de publicação e de IA. | A equipe percorre um ciclo completo de proposta, aprovação e publicação em homologação e demonstra recuperação após uma falha de escrita. |

## Permissões propostas para o MVP

| Perfil | Ações |
|---|---|
| **Viewer** | Listar e consultar datasets autorizados. |
| **Editor** | Consultar, gerar sugestões de IA e submeter propostas nos datasets que pode editar. |
| **Curator** | Revisar, aprovar ou rejeitar propostas nos datasets sob sua responsabilidade. |
| **Admin** | Administrar papéis e configurações e consultar a auditoria. |

O Django verifica a identidade e a autorização do usuário em cada operação. A credencial usada na conexão com o GeoNode deve ter o menor conjunto de permissões compatível com a instalação. Propostas, decisões e auditoria ficam no PostgreSQL para preservar o histórico quando houver revisões simultâneas.

## Pontos do código que entram no planejamento

- **Consulta vinculada à IA.** O construtor de `GeoNodeAIManager` exige uma chave de IA antes de criar a sessão HTTP. Separar essas dependências é a primeira tarefa da implementação. [Inicialização do gerenciador](geonode_ia_integration.py#L105)
- **Resultado da publicação.** O fluxo de aprovação chama a atualização remota e retorna sucesso sem verificar o resultado recebido. O teste de regressão deve confirmar que uma falha no GeoNode deixa a publicação pendente de resolução e mantém o resultado consultável. [Fluxo de aprovação](geonode_ia_integration.py#L652)
- **Autorização por dataset.** A ação de aprovação no exemplo Django verifica os grupos globais de curadores e administradores. A implementação precisa conferir também a permissão sobre o dataset em questão. [Exemplo Django](django_integration_exemplo.py#L350)
- **Documentação disponível.** O README referencia `SUMARIO_EXECUTIVO.md` e `ARQUITETURA_E_FLUXOS.md`, que não estão no diretório atual. O plano usa o README e os arquivos Python disponíveis. [README.md](README.md)

## Marcos de entrega

- **Primeiras 1–2 semanas.** Validação da instância e cliente de leitura.
- **Marco de 2–4 semanas.** Integração Django, fluxo de revisão em homologação e início do app com login e catálogo. A entrega móvel completa depende das rotas de propostas e publicação.
- **Horizonte de 1–3 meses.** Produção, monitoramento e treinamento.

Os marcos seguem as referências do README. O prazo depende da versão do GeoNode, do acesso à homologação e do contrato de escrita confirmado na primeira etapa.

## Arquitetura do backend e do app

O app acessará somente a API Django REST Framework (DRF). O GeoNode será a fonte dos metadados publicados. O PostgreSQL armazenará usuários e grupos do aplicativo, propostas, tentativas de publicação, eventos de auditoria e logs de uso. As credenciais do GeoNode e da IA ficarão no backend.

```text
backend/
  manage.py
  config/                    # Configuração Django e rotas principais
  datasets/
    views/                   # Catálogo e detalhe via DRF
    serializers/             # Validação e representação HTTP
    integrations/geonode.py  # Autenticação, paginação e leitura/escrita
    permissions.py           # Regras de acesso por dataset
    urls.py
  metadata/
    models/                  # Propostas, tentativas e auditoria
    views/                   # Consultas, submissão e decisões
    serializers/
    services/                # Revisão, publicação, reconciliação e sugestões
    integrations/            # Adaptadores de IA
    admin.py
    migrations/
    urls.py
  usage/
    models/                  # Eventos de uso persistidos no PostgreSQL
    services/                # Registro de operações e resultados
    migrations/
  templates/admin/           # HTML das personalizações administrativas
  tests/
  pyproject.toml
  uv.lock
mobile/
  src/
    app/                     # Rotas e layouts do Expo Router
    features/                # Telas, formulários e hooks por funcionalidade
    components/              # Componentes compartilhados
    api/                     # Cliente HTTP e tipos do contrato
  package.json
  package-lock.json
```

As views recebem a requisição, verificam permissões, validam os dados pelos serializers e chamam os serviços. Os models e as migrações definem a persistência e suas restrições. As ações do Django Admin chamam os mesmos serviços que a API, com as mesmas regras de autorização. Os templates Django renderizam o painel. O app renderiza suas telas com componentes React Native. [Rotas do Expo Router](https://docs.expo.dev/router/basics/core-concepts/)

### Sessão e permissões

O painel usará a autenticação do Django. Para o app, adotar inicialmente tokens de acesso de curta duração e refresh rotativo revogável. Se a organização exigir um provedor de identidade, validar OIDC com Authorization Code e PKCE antes de fechar o contrato de sessão. Manter o token de acesso em memória, o refresh no Expo SecureStore e limpar a sessão e o cache ao sair ou trocar de conta. [Expo SecureStore](https://docs.expo.dev/versions/latest/sdk/securestore/)

Validar em homologação como consultar as permissões efetivas do usuário no GeoNode. Preferir identidade delegada quando disponível. Com conta de serviço, cruzar as permissões do GeoNode com a política do aplicativo e negar acesso quando a autorização efetiva for desconhecida. Filtrar resultados e contagens antes de responder e verificar a autorização em cada consulta ou alteração por ID.

### Revisão e publicação

Persistir separadamente a decisão (`pending`, `approved`, `rejected`) e a publicação (`queued`, `applying`, `published`, `failed`, `uncertain`, `conflict`). Gravar a aprovação e o trabalho de publicação na mesma transação. Um processo em segundo plano executará a escrita fora da transação e impedirá duas publicações simultâneas do app para o mesmo dataset.

Guardar a versão de origem e comparar com o GeoNode antes da escrita. Usar uma precondição HTTP se a instância oferecer suporte. Caso contrário, validar em homologação o risco de uma alteração externa entre a leitura e a escrita. Após timeout ou interrupção, consultar o estado remoto antes de reenviar. Registrar ator, dataset, proposta, ação, resultado e horário em cada evento de auditoria.

## Logs de uso no PostgreSQL

Registrar um evento por operação de negócio concluída ou recusada na API ou no Django Admin, inclusive quando a ação resultar em lista vazia, falha de validação, acesso negado ou erro de integração. Classificar a operação pela ação executada, inclusive em rotas personalizadas.

| Evento | Operações registradas |
|---|---|
| `list` | Listagem, busca e paginação. Cada página solicitada gera um evento. |
| `create` | Criação de um recurso, como a submissão de uma proposta. |
| `update` | Alteração de um recurso, incluindo decisões de revisão e a aplicação de metadados no GeoNode. |
| `delete` | Exclusão de um recurso, incluindo exclusão lógica onde essa ação estiver disponível. |

Cada evento conterá horário em UTC, ID do usuário quando identificado, origem (API, Django Admin ou tarefa em segundo plano), ação, tipo e ID do recurso quando aplicável, resultado, código HTTP quando houver e identificador de correlação. Uma tentativa de publicação em segundo plano terá seu próprio evento, ligado à requisição que a originou. O registro de uso responde quem executou qual ação e com qual resultado. O histórico de auditoria da proposta mantém os detalhes da decisão e das mudanças de metadados.

Centralizar a gravação em um serviço chamado pela API, pelo Django Admin e pelas tarefas em segundo plano. Gravar mutações locais bem-sucedidas e seus eventos na mesma transação. Registrar falhas após o rollback, em transação separada, e só registrar uma atualização remota como bem-sucedida após confirmação do GeoNode. Uma nova requisição com a mesma chave de idempotência registra o uso como repetição, sem repetir a alteração nem registrar outra criação bem-sucedida. Monitorar falhas de persistência dos logs.

Restringir a consulta dos logs a administradores autorizados. Indexar por horário e pelas combinações de usuário ou ação com horário. Definir a retenção em homologação e remover registros vencidos por rotina controlada. Excluir senhas, tokens, textos de busca e corpos de requisição dos eventos.

## Contrato inicial da API

Publicar um esquema OpenAPI com exemplos, permissões e erros. Gerar os tipos TypeScript do app a partir do esquema. Usar datas em UTC e respostas de erro com os campos `code`, `message` e, quando aplicável, `fields`.

| Rota sob `/api/v1` | Comportamento |
|---|---|
| `POST /auth/login/`, `POST /auth/refresh/`, `POST /auth/logout/` | Iniciar, renovar e encerrar a sessão conforme a estratégia de identidade validada. |
| `GET /me/` | Retornar a identidade e os papéis gerais. |
| `GET /datasets/` | Buscar e paginar os datasets autorizados. |
| `GET /datasets/{id}/` | Retornar metadados, versão de origem e ações disponíveis. |
| `POST /datasets/{id}/suggestions/` | Gerar uma sugestão de IA para um editor autorizado. |
| `GET /proposals/`, `GET /proposals/{id}/` | Consultar propostas autorizadas e seus estados. |
| `POST /datasets/{id}/proposals/` | Submeter alterações com versão de origem e chave de idempotência. |
| `POST /proposals/{id}/approve/`, `POST /proposals/{id}/reject/` | Registrar a decisão de um curador autorizado. A aprovação agenda a publicação. |

Prever `400` para dados inválidos, `401` para sessão inválida, `403` para ação proibida em recurso visível, `404` para recurso ausente ou invisível, `409` para conflito de versão ou estado e `503` para indisponibilidade de uma integração.

## App React Native

Usar Expo com TypeScript, Expo Router para navegação e TanStack Query para dados do servidor. Centralizar a URL por ambiente, a renovação de sessão e o tratamento de erros no cliente HTTP. O MVP incluirá as seguintes telas.

| Tela | Fluxo |
|---|---|
| Login | Iniciar ou restaurar a sessão e explicar como tentar novamente se houver erro. |
| Catálogo | Buscar e paginar a lista. Apresentar estados de carregamento, lista vazia e indisponibilidade. |
| Detalhe do dataset | Exibir metadados e as ações que a API autorizou naquele dataset. |
| Nova proposta | Comparar dados publicados e editados, solicitar sugestão de IA e enviar para revisão. Preservar a edição na tela se a conexão cair. |
| Minhas propostas e detalhe | Acompanhar a decisão, os comentários e a publicação. Atualizar o estado ao voltar para a tela ou por ação manual, mostrando a situação consultada; aguardar a decisão do curador sem alterar a proposta. |

O editor propõe pelo app e o curador revisa no Django Admin. A fila de revisão móvel poderá consumir as mesmas rotas em uma entrega posterior.

## Ambiente virtual e gestão de dependências

Na implementação, fixar uma versão de Python compatível com Django e declarar as dependências em `backend/pyproject.toml`. Incluir Django, DRF, o driver PostgreSQL e o cliente HTTP. Migrar do `requirements.txt` apenas as dependências usadas. Usar `uv add` para dependências de execução e `uv add --dev` para ferramentas de desenvolvimento. Versionar `uv.lock` e a versão do Python. [Sincronização de projetos com uv](https://docs.astral.sh/uv/concepts/projects/sync/)

Após criar o projeto e configurar o PostgreSQL, executar em `backend/`:

```bash
uv lock
uv sync --locked
uv run --locked python manage.py migrate
uv run --locked pytest
```

O primeiro comando gera o lock inicial. O segundo cria `backend/.venv` e instala as dependências travadas. Em novos checkouts e no CI, começar por `uv sync --locked`. Ignorar a `.venv` no controle de versão.

Para o app, fixar uma versão de Node compatível com o SDK Expo selecionado, versionar `package-lock.json`, instalar com `npm ci` e iniciar com `npx expo start` em `mobile/`. Documentar as variáveis de configuração em arquivos de exemplo sem segredos. Usar bancos separados para desenvolvimento, testes e homologação.

## Verificação antes da entrega

- **Backend.** Testar o cliente GeoNode com respostas controladas e o fluxo Django com PostgreSQL, incluindo permissões por dataset, decisões simultâneas, idempotência e recuperação de publicação.
- **Logs de uso.** Verificar no PostgreSQL registros de `list`, `create`, `update` e `delete` nos pontos de entrada que oferecem essas ações. Cobrir lista vazia, acesso negado, rollback, repetição idempotente e correlação entre aprovação e publicação.
- **Contrato.** Conferir o esquema OpenAPI e a geração de tipos no CI. Validar paginação, erros e transições de estado consumidos pelo app.
- **App.** Executar em Android e iOS com sessão expirada, perda de conexão, permissões distintas, leitor de tela e fonte ampliada.
- **Homologação.** Um editor submete pelo app, um curador aprova no administrativo, o backend confirma a escrita no GeoNode e o editor vê o resultado. Repetir com rejeição e com resultado de escrita inicialmente incerto.
