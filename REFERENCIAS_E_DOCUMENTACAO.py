"""
GeoNode IA Integration - Referências Completas e Documentação
==============================================================

Este arquivo contém todas as referências, documentação externa e links
utilizados no projeto, bem como explicações sobre cada tecnologia.

Data: 2025-05-02
Versão: 1.0
"""

# ============================================================================
# 1. GEONODE - DOCUMENTAÇÃO OFICIAL
# ============================================================================

"""
GEONODE - Plataforma de Compartilhamento de Dados Geoespaciais
===============================================================

📖 Documentação Principal
    https://docs.geonode.org/
    
    - Guia de Instalação: https://docs.geonode.org/en/master/basic/
    - User Guide: https://docs.geonode.org/en/master/usage/
    - Developer Guide: https://docs.geonode.org/en/master/devel/

📡 API REST v2
    https://docs.geonode.org/en/master/devel/api/
    
    Endpoints Principais:
    - GET /api/v2/datasets/ - Listar datasets
    - GET /api/v2/datasets/{id}/ - Detalhes do dataset
    - PATCH /api/v2/datasets/{id}/ - Atualizar dataset
    - GET /api/v2/resources/ - Listar recursos (genérico)
    - GET /api/v2/layers/ - Listar camadas (alternativo)
    
    Authentication:
    - Basic Auth: Authorization: Basic base64(user:password)
    - Token Auth: Authorization: Bearer <token>
    
    Rate Limit: Não especificado, mas recomenda-se rate limiting em produção

📦 Modelos de Dados
    https://docs.geonode.org/en/master/devel/models/
    
    - Layer (Dataset vetorial)
    - GridSet (Cobertura em grade)
    - Document (Documento)
    - ResourceBase (Classe base para recursos)
    - UserGeoFeatureNotification (Notificações)

🔑 Permissões no GeoNode
    https://docs.geonode.org/en/master/usage/managing_layers/permissions.html
    
    Níveis de Acesso:
    - Public (Todos podem ver)
    - Private (Apenas proprietário)
    - Group (Grupo específico)
    - Custom (Permissões personalizadas)

💾 Upload de Dados
    https://docs.geonode.org/en/master/usage/managing_datasets/
    
    Formatos Suportados:
    - Shapefile (ESRI)
    - GeoTIFF
    - CSV
    - Zip Archive
    - XML Metadata
    - SLD (Styled Layer Descriptor)
    - GeoJSON
    - GeoPackage (OGC)

🌐 Demonstração Online
    https://development.demo.geonode.org/
    Usuário: test | Senha: test
"""

# ============================================================================
# 2. DJANGO - AUTENTICAÇÃO E PERMISSÕES
# ============================================================================

"""
DJANGO - Framework Web Python
=============================

📖 Documentação Oficial
    https://docs.djangoproject.com/

🔐 Sistema de Autenticação (Authentication)
    https://docs.djangoproject.com/en/stable/topics/auth/
    
    Componentes:
    - User Model: Modelo de usuário padrão
    - Group Model: Grupos de usuários
    - Permission Model: Permissões atômicas
    - Authentication Backends: Múltiplos backends (LDAP, SAML, etc)
    
    Classes Úteis:
    - django.contrib.auth.models.User
    - django.contrib.auth.models.Group
    - django.contrib.auth.models.Permission
    - django.contrib.auth.decorators

✔️ Permissões (Permissions)
    https://docs.djangoproject.com/en/stable/topics/auth/permissions/
    
    Tipos de Permissão:
    - add_<model> - Pode criar instâncias
    - change_<model> - Pode editar instâncias
    - delete_<model> - Pode deletar instâncias
    - view_<model> - Pode visualizar instâncias
    
    Métodos de Verificação:
    - user.has_perm('app.can_do_something')
    - user.has_perms(['app.permission1', 'app.permission2'])
    - user.user_permissions.all()
    - user.groups.all()
    
    Grupos:
    - Agrupam permissões comuns
    - Simplificam gerenciamento
    - Podem ser aninhados via third-party apps

👥 Grupos (Groups)
    https://docs.djangoproject.com/en/stable/topics/auth/#groups-and-permissions
    
    Exemplo de Criação:
    from django.contrib.auth.models import Group, Permission
    group = Group.objects.create(name='Editors')
    permission = Permission.objects.get(codename='change_layer')
    group.permissions.add(permission)

🔌 Decoradores Úteis
    @login_required
    @permission_required('app.can_edit')
    @user_passes_test(lambda u: u.groups.filter(name='Editors').exists())
    @method_decorator(login_required)

🗄️ Integração com Banco de Dados
    https://docs.djangoproject.com/en/stable/topics/db/models/
    
    ORM Features:
    - Queries relacionais
    - Migrations automáticas
    - Support para PostgreSQL, MySQL, SQLite, Oracle

📚 Django REST Framework
    https://www.django-rest-framework.org/
    
    Componentes:
    - Serializers: Conversão Model ↔ JSON
    - ViewSets: CRUD automático
    - Permissions: Controle de acesso em endpoints
    - Throttling: Rate limiting
    - Filtering: Busca e paginação
"""

# ============================================================================
# 3. INTELIGÊNCIA ARTIFICIAL - ANTHROPIC CLAUDE
# ============================================================================

"""
ANTHROPIC CLAUDE API
====================

🤖 Modelos Disponíveis
    https://platform.claude.com/docs/intro
    
    Modelos de Produção:
    - claude-opus-4-20250805 (Melhor desempenho, mais caro)
    - claude-sonnet-4-20250514 (Balanceado, recomendado)
    - claude-haiku-4.5-20251001 (Mais rápido, mais barato)
    
    Características:
    - Context window: até 200k tokens
    - Max output: até 4k tokens
    - Multimodal: texto, imagens, PDFs
    - API stable, com versionamento

📚 Documentação Oficial
    https://platform.claude.com/docs/
    
    - API Reference: https://platform.claude.com/docs/api/
    - Guides: https://platform.claude.com/docs/guides/
    - Cookbook: https://github.com/anthropic-ai/anthropic-cookbook

💵 Pricing
    https://www.anthropic.com/pricing/claude
    
    Estratégia de Custo:
    - Input tokens (leitura): R$0.003 por 1M
    - Output tokens (escrita): R$0.015 por 1M
    - Batch API: 50% desconto para processamento assíncrono
    - Cache: 90% desconto em tokens repetidos

🔑 Autenticação
    - API Key: Obtém em console.anthropic.com
    - Header: "x-api-key: sk-ant-xxxxx"
    - Rate Limit: Padrão 600 requisições/minuto

📝 Sistema de Prompts
    https://platform.claude.com/docs/build-with-claude/prompt-engineering/
    
    Best Practices:
    - System message: Instruções globais (use sempre)
    - User message: Requisição atual
    - Assistant message: Resposta anterior (em multi-turn)
    - XML tags: Para estruturação de dados
    - Few-shot examples: Exemplos para melhor desempenho

🎯 Use Cases Ideais
    - Análise de textos
    - Geração de conteúdo estruturado (JSON)
    - Resumização e síntese
    - Extração de informações
    - Processamento de dados geoespaciais e metadados

⚠️ Limitações
    - Sem acesso à internet (offline)
    - Sem real-time data
    - Sem chamadas a outros APIs
    - Sem file upload direto (mas suporta base64)
"""

# ============================================================================
# 4. INTELIGÊNCIA ARTIFICIAL - OPENAI GPT
# ============================================================================

"""
OPENAI API - GPT Models
========================

🤖 Modelos Disponíveis
    https://platform.openai.com/docs/models
    
    Modelos Recomendados:
    - gpt-4o (Melhor qualidade, multimodal)
    - gpt-4o-mini (Balanceado, mais barato)
    - gpt-4-turbo (Alternativo, deprecated)
    
    Características:
    - Context window: até 128k tokens
    - Max output: até 4k tokens
    - Vision capabilities (imagens)
    - Function calling (integração com APIs)

📚 Documentação Oficial
    https://platform.openai.com/docs/
    
    - API Reference: https://platform.openai.com/docs/api-reference/
    - Guides: https://platform.openai.com/docs/guides/
    - Cookbooks: https://github.com/openai/openai-cookbook

💵 Pricing
    https://openai.com/pricing/
    
    Estratégia de Custo:
    - gpt-4o: mais caro, melhor qualidade
    - gpt-4o-mini: mais barato, bom para produçao
    - Fine-tuning: disponível para maior customização

🔑 Autenticação
    - API Key: Obtém em platform.openai.com
    - Header: "Authorization: Bearer sk-proj-xxxxx"
    - Organization: Suporte para múltiplas contas

📝 System Prompts
    https://platform.openai.com/docs/guides/prompt-engineering
    
    Best Practices:
    - Instruções claras e específicas
    - Role-playing: "Você é um especialista em..."
    - Chain-of-thought: "Pense passo-a-passo..."
    - Few-shot learning: Exemplos de entrada/saída

🎯 Vantagens
    - Excelente em chat e conversação
    - Function calling nativo
    - Multimodal (visão, análise de imagens)
    - Rate limits altos
    - Suporte a tokens contínuos

⚠️ Limitações
    - Sem acesso à internet em tempo real
    - Requer API key com créditos
    - Sem garantias de determinismo
"""

# ============================================================================
# 5. COMPARAÇÃO: CLAUDE vs GPT-4
# ============================================================================

"""
CLAUDE vs GPT-4 para Este Projeto
==================================

Critério                    | Claude Opus    | GPT-4o
─────────────────────────────────────────────────────
Qualidade de Texto         | ⭐⭐⭐⭐⭐      | ⭐⭐⭐⭐
Análise Técnica            | ⭐⭐⭐⭐        | ⭐⭐⭐⭐
JSON Estruturado           | ⭐⭐⭐⭐⭐      | ⭐⭐⭐⭐⭐
Custo (Input)              | ~R$0.003      | ~R$0.005
Custo (Output)             | ~R$0.015      | ~R$0.015
Context Window             | 200k tokens   | 128k tokens
Speed                      | Moderado      | Rápido
Rate Limits                | 600/min       | Alto
Multimodal                 | Sim (texto)   | Sim (visão)
Determinismo               | Alto          | Médio
Compliance GDPR            | Sim           | Sim
Data Retention             | Curta         | Padrão

RECOMENDAÇÃO PARA ESTE PROJETO: Claude
Razões:
- Melhor em análise textual (metadados)
- JSON mais confiável
- Context window maior
- Determinismo para auditoria
- Interface mais clara
"""

# ============================================================================
# 6. REQUESTS - BIBLIOTECA HTTP PYTHON
# ============================================================================

"""
REQUESTS - HTTP Library for Python
===================================

📖 Documentação
    https://requests.readthedocs.io/
    
    Features:
    - HTTP GET, POST, PUT, PATCH, DELETE
    - Sessions com persistência
    - Basic Auth, Bearer Token, Custom Headers
    - SSL/TLS support
    - Automatic JSON encoding/decoding
    - Timeout handling
    - Retry strategies

🔄 Uso Básico
    import requests
    
    response = requests.get(url)
    response.status_code
    response.json()
    response.text
    response.headers
    
    # Com autenticação
    response = requests.get(url, auth=('user', 'pass'))
    
    # Com headers customizados
    headers = {'Authorization': 'Bearer token'}
    response = requests.get(url, headers=headers)
    
    # POST com JSON
    data = {'key': 'value'}
    response = requests.post(url, json=data)

⚡ Performance Tips
    - Reutilizar Session para conexões persistentes
    - Usar timeout em todas as requisições
    - Implementar retry logic com backoff
    - Usar connection pooling
    - Limpar response.raw para grandes arquivos

🔐 Segurança
    - Nunca commitar API keys em código
    - Usar variáveis de ambiente
    - Validar certificados SSL
    - Implementar rate limiting
    - Logar requisições sem dados sensíveis
"""

# ============================================================================
# 7. POSTGRESQL - BANCO DE DADOS
# ============================================================================

"""
POSTGRESQL - Banco de Dados Relacional
========================================

📖 Documentação
    https://www.postgresql.org/docs/
    
    - Versão Recomendada: 14+ para este projeto
    - Suporte: Longo (PostgreSQL 14 suportado até 2026)

🗄️ Extensões Geoespaciais
    https://postgis.net/
    
    PostGIS:
    - Tipos de dados: Geometry, Geography
    - Funções: ST_DWithin, ST_Intersects, ST_Distance
    - Índices: GIST, BRIN para dados geoespaciais
    - CRS: Suporte a múltiplas projeções

📊 JSON Support
    - JSON Type: Dados não estruturados
    - JSONB Type: Binário, indexável, otimizado
    - Operadores: @>, <@, ?, ?|, ?&
    - Funções: jsonb_agg, jsonb_each, jsonb_object_keys

🔒 Segurança
    - Row-level security (RLS)
    - Roles e permissões granulares
    - Auditoria via pg_stat_statements
    - Criptografia: SSL/TLS

⚡ Performance
    - VACUUM ANALYZE
    - Index strategies
    - Query optimization
    - Connection pooling (pgBouncer)
"""

# ============================================================================
# 8. DOCKER & CONTAINERIZAÇÃO
# ============================================================================

"""
DOCKER - Containerização de Aplicações
=======================================

📖 Documentação
    https://docs.docker.com/
    
    - Getting Started: https://docs.docker.com/get-started/
    - Dockerfile Reference: https://docs.docker.com/engine/reference/builder/
    - Docker Compose: https://docs.docker.com/compose/

🐳 Dockerfile Best Practices
    - Use imagens base oficiais (python:3.11-slim)
    - Layer caching para builds mais rápidos
    - Remover pacotes desnecessários
    - Usar .dockerignore para arquivos grandes
    - Multi-stage builds para otimização

📦 Docker Compose
    https://docs.docker.com/compose/
    
    Serviços para este projeto:
    - geonode: GeoNode principal
    - geonode-ia: Aplicação de IA
    - db: PostgreSQL
    - redis: Cache/Message broker (opcional)
    - nginx: Reverse proxy

🚀 Deployment
    - Docker Swarm: Orquestração simples
    - Kubernetes: Orquestração produção
    - AWS ECS: Serviço gerenciado
    - Google Cloud Run: Serverless
    - DigitalOcean App Platform: Simples e acessível

🔐 Segurança
    - Não usar root user
    - Varredura de imagens (Trivy, Snyk)
    - Secrets via environment variables
    - Update regular de imagens base
"""

# ============================================================================
# 9. CELERY & REDIS - PROCESSAMENTO ASSÍNCRONO
# ============================================================================

"""
CELERY - Distributed Task Queue
===============================

📖 Documentação
    https://docs.celeryproject.io/
    
    - User Guide: https://docs.celeryproject.io/en/stable/userguide/
    - API Reference: https://docs.celeryproject.io/en/stable/reference/

⚙️ Integração com Django
    https://docs.celeryproject.io/en/stable/django/

    Tasks:
    @shared_task
    def process_enrichment(dataset_id):
        manager = GeoNodeAIManager(...)
        enrichment = manager.enrich_metadata_with_ai(...)
        return enrichment
    
    Executar:
    process_enrichment.delay(dataset_id)

📋 Message Broker (Redis)
    https://redis.io/
    
    Setup:
    - Redis local ou remoto
    - Connection string: redis://localhost:6379/0
    - Opcional: Sentinel para alta disponibilidade

🔍 Monitoramento
    - Flower: Dashboard web para tasks
    - celery events: Eventos em tempo real
    - Logs estruturados com JSON

⚡ Performance
    - Task retry com backoff
    - Task timeout
    - Result backend para rastreamento
    - Task pooling (prefork vs gevent)
"""

# ============================================================================
# 10. SEGURANÇA & COMPLIANCE
# ============================================================================

"""
SEGURANÇA NA INTEGRAÇÃO GEONODE + IA
====================================

🔒 Proteção de API Keys
    ✓ Armazenar em .env (gitignored)
    ✓ Usar secrets manager em produção
    ✓ Rotação periódica de keys
    ✓ Audit logs de acesso
    ✗ Nunca commitar em código
    ✗ Nunca logar keys

🔐 Autenticação
    ✓ Basic Auth ou Token Bearer
    ✓ HTTPS/SSL obrigatório
    ✓ Rate limiting por IP
    ✓ 2FA para contas críticas
    ✗ Passwords em cleartext
    ✗ HTTP sem encriptação

📝 Auditoria
    ✓ Log todas as operações
    ✓ Rastreabilidade de usuário
    ✓ Timestamps precisos
    ✓ Imutabilidade de logs
    ✓ Retenção conforme regulação

🔍 Monitoramento
    ✓ Alertas de erros
    ✓ Detecção de anomalias
    ✓ Métricas de performance
    ✓ Scanning de vulnerabilidades
    ✓ SIEM integration

📋 Compliance
    LGPD (Brasil):
    - Consentimento para coleta de dados
    - Direito ao esquecimento
    - Portabilidade de dados
    - Notificação de breaches
    
    GDPR (Europa):
    - Consentimento explícito
    - Data protection officer
    - Privacy by design
    - DPA com provedores

⚖️ Legais
    - Licença: MIT (permitir uso comercial)
    - Termos de Uso claros
    - Política de Privacidade
    - Seguro responsabilidade civil
"""

# ============================================================================
# 11. MONITORAMENTO & OBSERVABILIDADE
# ============================================================================

"""
FERRAMENTAS DE MONITORAMENTO
=============================

📊 Métricas (Prometheus)
    https://prometheus.io/
    
    - Coleta de métricas time-series
    - Scraping de endpoints /metrics
    - Alerting com AlertManager
    - Integração com Grafana

📈 Dashboards (Grafana)
    https://grafana.com/
    
    - Visualização de métricas
    - Alertas visuais
    - Correlação de dados
    - Sharing e embedding

📋 Logs (ELK Stack)
    - Elasticsearch: Armazenamento
    - Logstash: Pipeline
    - Kibana: Visualização
    
    Alternativas:
    - Datadog: Observabilidade completa
    - New Relic: APM + Infraestrutura
    - Splunk: Log analysis enterprise

🔔 Error Tracking (Sentry)
    https://sentry.io/
    
    - Captura de exceções
    - Stack traces estruturados
    - Grouping de erros
    - Release tracking

⏱️ APM (Application Performance Monitoring)
    - Datadog: Completo
    - New Relic: APM focado
    - Dynatrace: IA para detecção
"""

# ============================================================================
# 12. TESTES & QUALIDADE DE CÓDIGO
# ============================================================================

"""
FERRAMENTAS DE TESTE
====================

🧪 Unit Testing (pytest)
    https://docs.pytest.org/
    
    - Framework: pytest
    - Fixtures: Setup/teardown
    - Parametrize: Múltiplos casos
    - Coverage: pytest-cov

📝 Code Quality
    - Black: Formatação automática
    - Flake8: Linting
    - Pylint: Análise detalhada
    - MyPy: Type checking
    - Bandit: Segurança

🔄 CI/CD (GitHub Actions)
    - Testes em push
    - Builds automáticos
    - Deploy em merge
    - Notificações

📊 Coverage
    - pytest --cov=geonode_ia_integration
    - Meta: 80%+ coverage
    - Cobertura de branches críticas
"""

# ============================================================================
# 13. REFERÊNCIAS DE ARTIGOS & BLOGS
# ============================================================================

"""
ARTIGOS E BLOG POSTS
====================

1. GeoNode + IA: Enriquecimento Automático
   https://www.fernandoquadro.com.br/html/2025/10/08/geonode-ia-enriquecimento-automatico-de-metadados/
   
   Autor: Fernando Quadro
   Tema: Automação de metadados com OpenAI
   Ano: 2025

2. Como Usar Grupos e Permissões no Django
   https://mrbytesolutions.com.br/post/2025_04_30_como_usar_grupos_e_permissoes_no_django_com_um_exemplo_de_api_segura
   
   Tema: Controle de acesso granular
   Exemplo: API segura com Django REST Framework
   Ano: 2025

3. Solução Definitiva para Permissões Django
   https://pythonclub.com.br/solucao-quase-definitiva-para-permissoes-em-projetos-django.html
   
   Autor: Eduardo Matos
   Tema: Arquitetura de permissões em produção
   Ano: 2023

4. Django Authentication System
   https://developer.mozilla.org/pt-BR/docs/Learn_web_development/Extensions/Server-side/Django/Authentication
   
   Fonte: MDN Web Docs
   Tema: Tutorial prático de autenticação Django
   Nível: Iniciante

5. REST Framework Permissions
   https://www.django-rest-framework.org/api-guide/permissions/
   
   Tema: Controle de acesso em APIs REST
   Exemplo: Custom permissions e object-level permissions
"""

# ============================================================================
# 14. COMUNIDADES & SUPORTE
# ============================================================================

"""
COMUNIDADES & FÓRUNS
====================

GeoNode
    - GitHub Discussions: https://github.com/GeoNode/geonode/discussions
    - Mailing List: https://lists.osgeo.org/pipermail/geonode-devel/
    - OSGeo Community: https://www.osgeo.org/

Django
    - Django Forum: https://forum.djangoproject.com/
    - Stack Overflow: tags django, django-permissions, django-rest-framework
    - Django Discord: https://discord.gg/xcRH6mN

Python
    - Python Discord: https://discord.gg/python
    - r/Python: https://reddit.com/r/Python
    - Python Brasil: https://python.org.br/

IA & LLMs
    - Anthropic Community: https://www.anthropic.com/
    - OpenAI Community: https://community.openai.com/
    - Hugging Face: https://huggingface.co/

Geoespacial
    - Geospatial Python: https://geo.spatial.gspython.org/
    - PostGIS: https://postgis.net/
    - QGIS: https://qgis.org/
"""

# ============================================================================
# 15. RECURSOS ADICIONAIS
# ============================================================================

"""
RECURSOS EDUCACIONAIS
======================

📚 Livros
    - "REST APIs with Flask and Python" - José Salvatierra
    - "Django for Beginners" - William Vincent
    - "Two Scoops of Django" - Daniel Feldroy & Audrey Roy
    - "PostgreSQL Up and Running" - Regina Obe

📹 Vídeos
    - DjangoCon: https://www.youtube.com/c/DjangoConUS
    - Real Python: https://realpython.com/
    - Traversy Media: Python/Django tutorials

🎓 Cursos Online
    - Coursera: Django & REST APIs
    - Udemy: Complete Python Developer
    - Full Stack Python: https://www.fullstackpython.com/

📖 Documentação Interativa
    - Django Interactive Tutorials
    - API Documentation Tools (Swagger/OpenAPI)
    - Postman Collections para testes

🛠️ Ferramentas Complementares
    - Postman: Testes de API
    - VS Code: Editor recomendado
    - pgAdmin: Gerenciamento PostgreSQL
    - Swagger UI: Documentação interativa
"""

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║           REFERÊNCIAS COMPLETAS - GeoNode IA Integration System           ║
║                                                                            ║
║  Este documento contém 15 seções de referências detalhadas, incluindo:   ║
║                                                                            ║
║  1. GeoNode - Documentação oficial e API                                  ║
║  2. Django - Autenticação, permissões e ORM                               ║
║  3. Claude API - Anthropic                                                ║
║  4. OpenAI API - GPT-4                                                    ║
║  5. Comparação Claude vs GPT-4                                            ║
║  6. Requests - HTTP library                                               ║
║  7. PostgreSQL - Banco de dados                                           ║
║  8. Docker - Containerização                                              ║
║  9. Celery & Redis - Processamento assíncrono                             ║
║  10. Segurança & Compliance                                               ║
║  11. Monitoramento & Observabilidade                                      ║
║  12. Testes & Qualidade de código                                         ║
║  13. Artigos e Blog posts                                                 ║
║  14. Comunidades e Suporte                                                ║
║  15. Recursos educacionais adicionais                                     ║
║                                                                            ║
║  Use este arquivo como referência durante desenvolvimento e produção.    ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝
""")
