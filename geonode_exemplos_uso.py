"""
GeoNode IA Integration - Exemplos Práticos
============================================
Casos de uso e exemplos práticos do sistema integrado.

Autor: Sistema de IA para GeoNode
Data: 2025
"""

import os
import sys
from geonode_ia_integration import (
    GeoNodeAIManager,
    AIProvider,
    PermissionLevel,
    AccessControl
)


# ============================================================================
# EXEMPLO 1: Inicialização e Autenticação
# ============================================================================

def exemplo_1_inicializacao():
    """
    Demonstra como inicializar o gerenciador com diferentes configurações.
    """
    print("\n" + "="*70)
    print("EXEMPLO 1: INICIALIZAÇÃO E AUTENTICAÇÃO")
    print("="*70)
    
    # Opção 1: Usando Claude (Anthropic)
    print("\n1. Inicializando com Claude API:")
    try:
        manager_claude = GeoNodeAIManager(
            geonode_url="http://localhost:8000",
            geonode_user="admin",
            geonode_password="seu_password",
            ai_provider=AIProvider.CLAUDE,
            ai_api_key="sk-ant-xxx"  # Será lido de CLAUDE_API_KEY env var se não informado
        )
        print("✓ Manager Claude inicializado com sucesso")
    except ValueError as e:
        print(f"✗ Erro: {e}")
    
    # Opção 2: Usando OpenAI (GPT-4)
    print("\n2. Inicializando com OpenAI API:")
    try:
        manager_openai = GeoNodeAIManager(
            geonode_url="http://localhost:8000",
            geonode_user="admin",
            geonode_password="seu_password",
            ai_provider=AIProvider.OPENAI,
            ai_api_key="sk-proj-xxx"  # Será lido de OPENAI_API_KEY env var se não informado
        )
        print("✓ Manager OpenAI inicializado com sucesso")
    except ValueError as e:
        print(f"✗ Erro: {e}")
    
    # Opção 3: Usando token API em vez de Basic Auth
    print("\n3. Inicializando com Token API:")
    try:
        manager_token = GeoNodeAIManager(
            geonode_url="http://localhost:8000",
            geonode_user="",
            geonode_password="",
            geonode_api_token="a1b2c3d4e5f6g7h8",
            ai_provider=AIProvider.CLAUDE
        )
        print("✓ Manager com token API inicializado com sucesso")
    except ValueError as e:
        print(f"✗ Erro: {e}")


# ============================================================================
# EXEMPLO 2: Listagem de Datasets
# ============================================================================

def exemplo_2_listagem_datasets(manager):
    """
    Demonstra como listar e recuperar informações de datasets.
    """
    print("\n" + "="*70)
    print("EXEMPLO 2: LISTAGEM DE DATASETS")
    print("="*70)
    
    # Listar todos os datasets com paginação
    print("\n1. Listando primeiros 10 datasets:")
    datasets = manager.list_datasets(limit=10)
    
    if datasets:
        for i, ds in enumerate(datasets, 1):
            print(f"\n   {i}. {ds['title']} (ID: {ds['id']})")
            print(f"      Resumo: {ds.get('abstract', 'N/A')[:100]}...")
            print(f"      Palavras-chave: {', '.join(ds.get('keywords', [])[:3])}")
    else:
        print("   Nenhum dataset encontrado")
    
    # Recuperar dataset específico
    if datasets:
        print("\n2. Recuperando detalhes de um dataset específico:")
        dataset_id = datasets[0]['id']
        dataset = manager.get_dataset(dataset_id)
        
        if dataset:
            print(f"\n   ID: {dataset['id']}")
            print(f"   Título: {dataset['title']}")
            print(f"   Resumo: {dataset.get('abstract', 'N/A')}")
            print(f"   Tipo: {dataset.get('subtype', 'N/A')}")
            print(f"   SRC: {dataset.get('srid', 'N/A')}")
            print(f"   Bounding Box: {dataset.get('bbox_string', 'N/A')}")


# ============================================================================
# EXEMPLO 3: Enriquecimento de Metadados
# ============================================================================

def exemplo_3_enriquecimento(manager):
    """
    Demonstra enriquecimento automático de metadados com IA.
    """
    print("\n" + "="*70)
    print("EXEMPLO 3: ENRIQUECIMENTO AUTOMÁTICO DE METADADOS")
    print("="*70)
    
    # Exemplo com dados fictícios
    exemplo_data = {
        'title': 'Limites Municipais de Santa Catarina',
        'abstract': 'Camada com limites municipais',
        'keywords': ['limites', 'municípios', 'santa catarina']
    }
    
    print("\n1. Dados originais:")
    print(f"   Título: {exemplo_data['title']}")
    print(f"   Resumo: {exemplo_data['abstract']}")
    print(f"   Palavras-chave: {', '.join(exemplo_data['keywords'])}")
    
    print("\n2. Enriquecendo com IA...")
    enrichment = manager.enrich_metadata_with_ai(
        title=exemplo_data['title'],
        abstract=exemplo_data['abstract'],
        keywords=exemplo_data['keywords'],
        additional_info="Tipo: Shapefile | Projeção: EPSG:4326 | Campos: id, name, area"
    )
    
    print("\n3. Metadados enriquecidos:")
    print(f"   Resumo aprimorado: {enrichment.get('enhanced_abstract', 'N/A')}")
    print(f"   Categoria: {enrichment.get('category', 'N/A')}")
    print(f"   Palavras-chave sugeridas: {', '.join(enrichment.get('enhanced_keywords', []))}")
    if enrichment.get('recommendations'):
        print(f"   Recomendações: {enrichment.get('recommendations')}")
    
    # Enriquecer todos os datasets
    print("\n4. Enriquecendo todos os datasets (processo em lote):")
    stats = manager.enrich_all_datasets(batch_size=5)
    print(f"   Total processado: {stats['total']}")
    print(f"   Enriquecidos: {stats['enriched']}")
    print(f"   Falhados: {stats['failed']}")
    if stats['errors']:
        print(f"   Erros: {stats['errors'][:3]}")


# ============================================================================
# EXEMPLO 4: Atualização de Metadados com Aprovação
# ============================================================================

def exemplo_4_atualizacao_com_aprovacao(manager):
    """
    Demonstra como atualizar metadados com fluxo de aprovação.
    """
    print("\n" + "="*70)
    print("EXEMPLO 4: ATUALIZAÇÃO COM FLUXO DE APROVAÇÃO")
    print("="*70)
    
    # Simular dataset ID
    dataset_id = 1
    user_id = 5  # ID do usuário editor
    
    # Novos metadados
    new_metadata = {
        'enhanced_abstract': 'Nova descrição aprimorada do dataset...',
        'enhanced_keywords': ['novo', 'metadata', 'aprovação'],
        'category': 'Infraestrutura'
    }
    
    print(f"\n1. Solicitando atualização de metadados:")
    print(f"   Dataset ID: {dataset_id}")
    print(f"   Usuário: {user_id}")
    print(f"   Novos dados: {new_metadata}")
    
    success, msg = manager.update_dataset_metadata(
        dataset_id=dataset_id,
        metadata=new_metadata,
        user_id=user_id,
        require_approval=True  # Requer aprovação
    )
    
    print(f"   Resultado: {msg}")
    
    if success:
        # Listar alterações pendentes
        print(f"\n2. Alterações pendentes de aprovação:")
        pending = manager.get_pending_changes(dataset_id)
        
        if pending:
            for change in pending:
                print(f"\n   Alteração: {change['change_id']}")
                print(f"   Status: {change['status']}")
                print(f"   Solicitado por: Usuário {change['user_id']}")
                print(f"   Data: {change['created_at']}")
        else:
            print("   Nenhuma alteração pendente")
    
    # Simular aprovação por curador
    if pending and pending[0]['status'] == 'pending':
        print(f"\n3. Curando (aprovando) alteração:")
        change_id = pending[0]['change_id']
        curator_id = 2  # ID do curador
        
        success, msg = manager.approve_pending_change(
            change_id=change_id,
            dataset_id=dataset_id,
            curator_id=curator_id,
            comments="Metadados melhorados, aprovado para publicação"
        )
        
        print(f"   {msg}")
    
    # Simular rejeição de alteração (comentado)
    """
    success, msg = manager.reject_pending_change(
        change_id=change_id,
        dataset_id=dataset_id,
        curator_id=curator_id,
        reason="Palavras-chave não apropriadas para este contexto"
    )
    print(f"   {msg}")
    """


# ============================================================================
# EXEMPLO 5: Controle de Acesso Baseado em Grupos
# ============================================================================

def exemplo_5_controle_acesso(manager):
    """
    Demonstra configuração de controle de acesso com grupos.
    """
    print("\n" + "="*70)
    print("EXEMPLO 5: CONTROLE DE ACESSO BASEADO EM GRUPOS")
    print("="*70)
    
    dataset_id = 1
    
    # Listar grupos disponíveis
    print("\n1. Grupos disponíveis no GeoNode:")
    groups = manager.list_groups()
    
    if groups:
        for group in groups[:10]:
            print(f"   - ID: {group['id']}, Nome: {group['name']}")
            # Listar membros do grupo
            members = manager.get_group_members(group['id'])
            print(f"     Membros: {len(members)}")
    else:
        print("   Nenhum grupo encontrado (pode ser endpoint não disponível)")
    
    # Configurar controle de acesso para dataset
    print(f"\n2. Configurando acesso para Dataset {dataset_id}:")
    
    access_config = AccessControl(
        dataset_id=dataset_id,
        # Quem pode VER
        allowed_groups=['public', 'registered_users', 'editors'],
        # Quem pode EDITAR
        editor_groups=['editors', 'data_managers'],
        # Quem APROVA alterações
        curator_groups=['data_curators', 'administrators'],
        pending_changes=[],
        approval_required=True
    )
    
    success, msg = manager.set_dataset_access_control(dataset_id, access_config)
    print(f"   Resultado: {msg}")
    
    # Configuração visual
    if success:
        print("\n3. Resumo de permissões configuradas:")
        print(f"   Visualização: {', '.join(access_config.allowed_groups)}")
        print(f"   Edição: {', '.join(access_config.editor_groups)}")
        print(f"   Curadoria: {', '.join(access_config.curator_groups)}")
        print(f"   Aprovação obrigatória: {access_config.approval_required}")


# ============================================================================
# EXEMPLO 6: Verificação de Permissões
# ============================================================================

def exemplo_6_verificacao_permissoes(manager):
    """
    Demonstra como verificar permissões de usuários e grupos.
    """
    print("\n" + "="*70)
    print("EXEMPLO 6: VERIFICAÇÃO DE PERMISSÕES")
    print("="*70)
    
    dataset_id = 1
    
    # Cenários de teste
    test_cases = [
        {'user_id': 1, 'grupo': 'admin', 'permissao': PermissionLevel.CURATOR},
        {'user_id': 2, 'grupo': 'editors', 'permissao': PermissionLevel.EDITOR},
        {'user_id': 3, 'grupo': 'viewers', 'permissao': PermissionLevel.VIEWER},
    ]
    
    print(f"\nVerificando permissões para Dataset {dataset_id}:\n")
    
    for test in test_cases:
        user_id = test['user_id']
        
        # Verificar cada nível de permissão
        has_view = manager.check_user_permission(
            user_id, dataset_id, PermissionLevel.VIEWER
        )
        has_edit = manager.check_user_permission(
            user_id, dataset_id, PermissionLevel.EDITOR
        )
        has_curate = manager.check_user_permission(
            user_id, dataset_id, PermissionLevel.CURATOR
        )
        
        print(f"Usuário {user_id} ({test['grupo']}):")
        print(f"   ✓ Visualizar: {has_view}")
        print(f"   ✓ Editar: {has_edit}")
        print(f"   ✓ Curar: {has_curate}")
        
        # Verificação de grupo
        group_id = user_id * 10  # Exemplo simulado
        group_has_edit = manager.check_group_permission(
            group_id, dataset_id, PermissionLevel.EDITOR
        )
        print(f"   ✓ Grupo pode editar: {group_has_edit}\n")


# ============================================================================
# EXEMPLO 7: Fluxo Completo
# ============================================================================

def exemplo_7_fluxo_completo(manager):
    """
    Demonstra um fluxo completo desde listagem até aprovação.
    """
    print("\n" + "="*70)
    print("EXEMPLO 7: FLUXO COMPLETO")
    print("="*70)
    
    print("\n1️⃣  Listando datasets disponíveis...")
    datasets = manager.list_datasets(limit=3)
    
    if not datasets:
        print("   Nenhum dataset encontrado. Encerrando fluxo.")
        return
    
    dataset = datasets[0]
    dataset_id = dataset['id']
    
    print(f"   ✓ Dataset selecionado: {dataset['title']} (ID: {dataset_id})")
    
    # 2. Configurar acesso
    print("\n2️⃣  Configurando controle de acesso...")
    access_config = AccessControl(
        dataset_id=dataset_id,
        allowed_groups=['viewers', 'editors'],
        editor_groups=['editors'],
        curator_groups=['curators'],
        pending_changes=[],
        approval_required=True
    )
    
    success, msg = manager.set_dataset_access_control(dataset_id, access_config)
    print(f"   ✓ {msg}")
    
    # 3. Enriquecer metadados
    print("\n3️⃣  Enriquecendo metadados com IA...")
    enrichment = manager.enrich_metadata_with_ai(
        title=dataset['title'],
        abstract=dataset.get('abstract', ''),
        keywords=dataset.get('keywords', [])
    )
    print(f"   ✓ Categoria sugerida: {enrichment.get('category', 'N/A')}")
    
    # 4. Solicitar atualização
    print("\n4️⃣  Solicitando atualização de metadados...")
    success, msg = manager.update_dataset_metadata(
        dataset_id=dataset_id,
        metadata=enrichment,
        user_id=2,  # Editor
        require_approval=True
    )
    print(f"   ✓ {msg}")
    
    # 5. Verificar alterações pendentes
    print("\n5️⃣  Verificando alterações pendentes...")
    pending = manager.get_pending_changes(dataset_id)
    
    if pending:
        change = pending[0]
        print(f"   ✓ Alteração: {change['change_id']}")
        print(f"   ✓ Status: {change['status']}")
        
        # 6. Aprovar alteração
        print("\n6️⃣  Aprovando alteração...")
        success, msg = manager.approve_pending_change(
            change_id=change['change_id'],
            dataset_id=dataset_id,
            curator_id=3,
            comments="Metadados enriquecidos com sucesso"
        )
        print(f"   ✓ {msg}")
    
    print("\n✅ Fluxo completo concluído!")


# ============================================================================
# FUNÇÃO PRINCIPAL
# ============================================================================

def main():
    """Executa todos os exemplos"""
    
    print("╔" + "="*68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "GeoNode + IA Integration - Exemplos Práticos".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "="*68 + "╝")
    
    # Configurações
    GEONODE_URL = os.getenv('GEONODE_URL', 'http://localhost:8000')
    GEONODE_USER = os.getenv('GEONODE_USER', 'admin')
    GEONODE_PASSWORD = os.getenv('GEONODE_PASSWORD', 'admin')
    CLAUDE_API_KEY = os.getenv('CLAUDE_API_KEY', '')
    
    print("\nVariáveis de Ambiente:")
    print(f"  GEONODE_URL: {GEONODE_URL}")
    print(f"  GEONODE_USER: {GEONODE_USER}")
    print(f"  CLAUDE_API_KEY: {'Configurada' if CLAUDE_API_KEY else 'NÃO CONFIGURADA'}")
    
    # Inicializar manager
    try:
        manager = GeoNodeAIManager(
            geonode_url=GEONODE_URL,
            geonode_user=GEONODE_USER,
            geonode_password=GEONODE_PASSWORD,
            ai_provider=AIProvider.CLAUDE,
            ai_api_key=CLAUDE_API_KEY
        )
        print("\n✓ Manager inicializado com sucesso!\n")
    except Exception as e:
        print(f"\n✗ Erro ao inicializar: {e}")
        return
    
    # Executar exemplos
    exemplos = [
        ("Inicialização", exemplo_1_inicializacao),
        ("Listagem de Datasets", lambda: exemplo_2_listagem_datasets(manager)),
        ("Enriquecimento de Metadados", lambda: exemplo_3_enriquecimento(manager)),
        ("Atualização com Aprovação", lambda: exemplo_4_atualizacao_com_aprovacao(manager)),
        ("Controle de Acesso", lambda: exemplo_5_controle_acesso(manager)),
        ("Verificação de Permissões", lambda: exemplo_6_verificacao_permissoes(manager)),
        ("Fluxo Completo", lambda: exemplo_7_fluxo_completo(manager)),
    ]
    
    print("\nExemplos disponíveis:")
    for i, (nome, _) in enumerate(exemplos, 1):
        print(f"  {i}. {nome}")
    
    print("\n" + "="*70)
    print("Executando todos os exemplos...\n")
    
    for nome, func in exemplos:
        try:
            func()
        except Exception as e:
            print(f"\n⚠️  Erro em {nome}: {e}")
    
    print("\n" + "="*70)
    print("✅ TODOS OS EXEMPLOS CONCLUÍDOS!")
    print("="*70)


if __name__ == "__main__":
    main()
