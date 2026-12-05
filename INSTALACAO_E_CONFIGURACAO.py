"""
GeoNode IA Integration - Guia de Instalação e Configuração
===========================================================

Referências Completas:
- GeoNode API: https://docs.geonode.org/en/master/devel/api/
- Django Permissions: https://docs.djangoproject.com/en/stable/topics/auth/permissions/
- Claude API: https://platform.claude.com/docs/
- OpenAI API: https://platform.openai.com/docs/api-reference/
"""

# ============================================================================
# REQUISITOS
# ============================================================================

"""
REQUIREMENTS.TXT
================

requests>=2.31.0
anthropic>=0.32.0          # Para usar Claude API
openai>=1.40.0             # Para usar OpenAI API
python-dotenv>=1.0.0       # Para gerenciar variáveis de ambiente
pydantic>=2.0.0            # Para validação de dados (opcional)

INSTALAÇÃO:
    pip install -r requirements.txt
"""

# ============================================================================
# CONFIGURAÇÃO DE VARIÁVEIS DE AMBIENTE (.ENV)
# ============================================================================

"""
.ENV FILE (Criar na raiz do projeto)
=====================================

# GeoNode Configuration
GEONODE_URL=http://localhost:8000
GEONODE_USER=admin
GEONODE_PASSWORD=seu_password_aqui
GEONODE_API_TOKEN=seu_token_aqui  # Alternativo ao Basic Auth

# AI Provider Configuration
AI_PROVIDER=claude  # Ou 'openai'
CLAUDE_API_KEY=sk-ant-xxxxxxxxxxxxx
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=geonode_ia.log

# Feature Flags
REQUIRE_APPROVAL=true
AUTO_ENRICH=false
"""

# ============================================================================
# GUIA DE INSTALAÇÃO PASSO A PASSO
# ============================================================================

"""
PASSO 1: INSTALAÇÃO DE DEPENDÊNCIAS
====================================

1. Clonar/Copiar o projeto:
   git clone seu_repo_aqui
   cd geonode-ia-integration

2. Criar ambiente virtual:
   python -m venv venv
   source venv/bin/activate  # No Windows: venv\Scripts\activate

3. Instalar dependências:
   pip install -r requirements.txt

4. Copiar arquivo .env:
   cp .env.example .env
   # Editar .env com suas credenciais


PASSO 2: CONFIGURAR GEONODE
============================

1. Acessar interface do GeoNode:
   http://seu_geonode:8000

2. Criar usuário admin (se não existir):
   Ir para Admin > Usuários
   Criar novo usuário com permissões de administrador

3. Gerar token API (opcional):
   Ir para Admin > API Tokens
   Criar novo token para integração

4. Criar grupos (recomendado):
   Ir para Admin > Grupos
   Criar grupos:
     - "viewers" (visualizadores)
     - "editors" (editores)
     - "curators" (curadores/aprovadores)
     - "administrators" (administradores)

5. Adicionar usuários aos grupos:
   Ir para Admin > Usuários
   Atribuir cada usuário aos grupos apropriados


PASSO 3: CONFIGURAR CHAVES DE API
==================================

1. Para Claude (Anthropic):
   a) Ir para https://console.anthropic.com/
   b) Criar/obter API Key
   c) Adicionar a .env: CLAUDE_API_KEY=sk-ant-xxxxx

2. Para OpenAI:
   a) Ir para https://platform.openai.com/api-keys
   b) Criar/obter API Key
   c) Adicionar a .env: OPENAI_API_KEY=sk-proj-xxxxx


PASSO 4: TESTAR CONEXÃO
=======================

python -c "
from geonode_ia_integration import GeoNodeAIManager, AIProvider
import os

try:
    manager = GeoNodeAIManager(
        geonode_url=os.getenv('GEONODE_URL', 'http://localhost:8000'),
        geonode_user=os.getenv('GEONODE_USER', 'admin'),
        geonode_password=os.getenv('GEONODE_PASSWORD'),
        ai_provider=AIProvider.CLAUDE,
        ai_api_key=os.getenv('CLAUDE_API_KEY')
    )
    
    datasets = manager.list_datasets(limit=1)
    print('✓ Conexão com GeoNode OK')
    print('✓ Datasets encontrados:', len(datasets))
except Exception as e:
    print('✗ Erro:', e)
"


PASSO 5: EXECUTAR EXEMPLOS
===========================

python geonode_exemplos_uso.py


PASSO 6: INTEGRAR EM PRODUÇÃO
==============================

Ver seção DEPLOY abaixo.
"""

# ============================================================================
# CONFIGURAÇÃO EM DOCKER
# ============================================================================

"""
DOCKERFILE
==========

FROM python:3.11-slim

WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \\
    git \\
    postgresql-client \\
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .

# Instalar dependências Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY geonode_ia_integration.py .
COPY geonode_exemplos_uso.py .

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1

CMD ["python", "geonode_exemplos_uso.py"]


DOCKER-COMPOSE.YML
==================

version: '3.8'

services:
  geonode-ia:
    build: .
    container_name: geonode-ia-integration
    environment:
      - GEONODE_URL=http://geonode:8000
      - GEONODE_USER=admin
      - GEONODE_PASSWORD=${GEONODE_PASSWORD}
      - CLAUDE_API_KEY=${CLAUDE_API_KEY}
    volumes:
      - ./logs:/app/logs
    networks:
      - geonode-network
    depends_on:
      - geonode

  geonode:
    image: geonode/geonode:latest
    container_name: geonode
    environment:
      - DATABASE_URL=postgresql://geonode:geonode@db:5432/geonode
    ports:
      - "8000:8000"
    networks:
      - geonode-network
    depends_on:
      - db

  db:
    image: postgres:14
    container_name: geonode-db
    environment:
      POSTGRES_DB: geonode
      POSTGRES_USER: geonode
      POSTGRES_PASSWORD: geonode
    volumes:
      - db_data:/var/lib/postgresql/data
    networks:
      - geonode-network

volumes:
  db_data:

networks:
  geonode-network:


USAR DOCKER-COMPOSE:
====================

docker-compose up -d
docker-compose logs -f geonode-ia
docker-compose down
"""

# ============================================================================
# INTEGRAÇÃO COM DJANGO/GEONODE
# ============================================================================

"""
COMO INTEGRAR COMO APLICAÇÃO DJANGO
====================================

1. Copiar arquivo em aplicação GeoNode:
   cp geonode_ia_integration.py <geonode_project>/contrib/

2. Criar management command (Django):
   <geonode_project>/contrib/management/commands/enrich_metadata.py
   
   from django.core.management.base import BaseCommand
   from contrib.geonode_ia_integration import GeoNodeAIManager, AIProvider
   import os
   
   class Command(BaseCommand):
       help = 'Enriquece metadados de datasets com IA'
       
       def add_arguments(self, parser):
           parser.add_argument('--dataset-id', type=int)
           parser.add_argument('--all', action='store_true')
       
       def handle(self, *args, **options):
           manager = GeoNodeAIManager(
               geonode_url='http://localhost:8000',
               geonode_user='admin',
               geonode_password=os.getenv('GEONODE_PASSWORD'),
               ai_provider=AIProvider.CLAUDE,
               ai_api_key=os.getenv('CLAUDE_API_KEY')
           )
           
           if options['all']:
               stats = manager.enrich_all_datasets()
               self.stdout.write(f"Processados: {stats['total']}")
           elif options['dataset_id']:
               # Enriquecer dataset específico
               pass

3. Executar command:
   python manage.py enrich_metadata --all


CRIAR ENDPOINT API CUSTOMIZADO
==============================

# <geonode_project>/contrib/views.py

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from .geonode_ia_integration import GeoNodeAIManager, AIProvider

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enrich_dataset_view(request, dataset_id):
    manager = GeoNodeAIManager(...)
    
    enrichment = manager.enrich_metadata_with_ai(
        title=request.data.get('title'),
        abstract=request.data.get('abstract'),
        keywords=request.data.get('keywords', [])
    )
    
    return Response(enrichment)


# <geonode_project>/contrib/urls.py

from django.urls import path
from .views import enrich_dataset_view

urlpatterns = [
    path('api/enrich/<int:dataset_id>/', enrich_dataset_view),
]
"""

# ============================================================================
# CONFIGURAÇÃO DE PERMISSÕES PERSONALIZADAS
# ============================================================================

"""
CRIAR PERMISSÕES CUSTOMIZADAS NO DJANGO
========================================

# models.py (em seu app GeoNode)

from django.db import models
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

# Criar modelo para rastrear as alterações de metadados
class MetadataChange(models.Model):
    dataset = models.ForeignKey('layers.Layer', on_delete=models.CASCADE)
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    old_metadata = models.JSONField()
    new_metadata = models.JSONField()
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pendente'),
            ('approved', 'Aprovado'),
            ('rejected', 'Rejeitado')
        ],
        default='pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        'auth.User',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='approved_changes'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        permissions = [
            ('can_approve_metadata_changes', 'Pode aprovar alterações de metadados'),
            ('can_edit_enriched_metadata', 'Pode editar metadados enriquecidos'),
            ('can_view_change_history', 'Pode visualizar histórico de alterações'),
        ]


# Verificar permissão em views

from django.contrib.auth.decorators import permission_required

@permission_required('app.can_approve_metadata_changes')
def approve_changes_view(request):
    # Lógica de aprovação
    pass
"""

# ============================================================================
# AUDITORIA E LOGGING
# ============================================================================

"""
CONFIGURAÇÃO DE AUDITORIA
==========================

Os arquivos gerados:
- .geonode_audit.log: Todas as operações realizadas
- .geonode_pending_changes_<id>.json: Alterações pendentes por dataset
- .geonode_access_control_<id>.json: Controle de acesso por dataset

ESTRUTURA DO AUDIT LOG:
{
    "timestamp": "2025-05-02T10:30:00",
    "action": "update_metadata",
    "dataset_id": 1,
    "user_id": 2,
    "details": {
        "enhanced_abstract": "...",
        "enhanced_keywords": [...]
    }
}

CONSULTAR AUDITORIA:
python -c "
import json
with open('.geonode_audit.log', 'r') as f:
    for line in f:
        entry = json.loads(line)
        print(f\"{entry['timestamp']} - {entry['action']} - Dataset {entry['dataset_id']}\")
"
"""

# ============================================================================
# TROUBLESHOOTING
# ============================================================================

"""
PROBLEMAS COMUNS E SOLUÇÕES
============================

1. Erro: "Chave API não fornecida"
   Solução: Verificar arquivo .env e variáveis de ambiente
   $ export CLAUDE_API_KEY=sk-ant-xxxxx

2. Erro: "Erro ao conectar com GeoNode"
   Solução: Verificar URL, usuário e senha
   $ python -c "
   import requests
   r = requests.get('http://localhost:8000/api/v2/datasets/', 
                    auth=('admin', 'senha'))
   print(r.status_code)
   "

3. Erro: "JSON decode error"
   Solução: IA retornou JSON inválido, revisar prompt
   Ver log em .geonode_audit.log

4. Erro: "Permission denied"
   Solução: Usuário não tem permissão. Adicionar a grupos apropriados
   Ir para Admin > Usuários > Grupos

5. Lentidão ao enriquecer muitos datasets
   Solução: Usar batch_size menor ou processar em background job
   manager.enrich_all_datasets(batch_size=5)

6. Alterações não aparecem após aprovação
   Solução: Verificar arquivo .geonode_pending_changes_<id>.json
   Pode ser necessário limpar cache do GeoNode
"""

# ============================================================================
# DEPLOY EM PRODUÇÃO
# ============================================================================

"""
CHECKLIST DE PRODUÇÃO
=====================

☐ Usar variáveis de ambiente para todas as credenciais
☐ Configurar SSL/TLS (HTTPS)
☐ Usar banco de dados para persistência (não arquivos JSON)
☐ Configurar backup de dados
☐ Implementar rate limiting para API
☐ Configurar monitoring e alertas
☐ Usar task queue (Celery) para processamentos longos
☐ Implementar criptografia de dados sensíveis
☐ Configurar firewall e VPN
☐ Documentar procedimentos operacionais


EXEMPLO COM CELERY (Para processamento assíncrono)
=================================================

# tasks.py

from celery import shared_task
from geonode_ia_integration import GeoNodeAIManager

@shared_task
def enrich_dataset_task(dataset_id):
    manager = GeoNodeAIManager(...)
    dataset = manager.get_dataset(dataset_id)
    enrichment = manager.enrich_metadata_with_ai(...)
    return manager.update_dataset_metadata(dataset_id, enrichment)

# Call from view
from .tasks import enrich_dataset_task

def request_enrichment(request, dataset_id):
    task = enrich_dataset_task.delay(dataset_id)
    return Response({'task_id': str(task.id)})
"""

# ============================================================================
# REFERÊNCIAS E RECURSOS
# ============================================================================

"""
DOCUMENTAÇÃO OFICIAL
====================

1. GeoNode API Documentation
   https://docs.geonode.org/en/master/devel/api/

2. Django Authentication System
   https://docs.djangoproject.com/en/stable/topics/auth/

3. Django Permissions and Groups
   https://docs.djangoproject.com/en/stable/topics/auth/permissions/

4. Claude API Documentation
   https://platform.claude.com/docs/

5. OpenAI API Documentation
   https://platform.openai.com/docs/api-reference/

6. GeoNode GitHub Repository
   https://github.com/GeoNode/geonode

7. Django REST Framework
   https://www.django-rest-framework.org/


ARTIGOS RELACIONADOS
====================

1. GeoNode + IA: Enriquecimento Automático de Metadados
   https://www.fernandoquadro.com.br/html/2025/10/08/geonode-ia-enriquecimento-automatico-de-metadados/

2. Como Usar Grupos e Permissões no Django
   https://mrbytesolutions.com.br/post/2025_04_30_como_usar_grupos_e_permissoes_no_django_com_um_exemplo_de_api_segura

3. Solução Definitiva para Permissões em Django
   https://pythonclub.com.br/solucao-quase-definitiva-para-permissoes-em-projetos-django.html


COMUNIDADE
==========

1. GeoNode Discussion Forum
   https://github.com/GeoNode/geonode/discussions

2. Django Mailing List
   https://groups.google.com/forum/#!forum/django-users

3. Stack Overflow
   Tags: geonode, django-permissions, anthropic-ai, openai-api
"""

print("Guia de Instalação e Configuração - GeoNode IA Integration")
print("Para detalhes, consulte os comentários neste arquivo")
