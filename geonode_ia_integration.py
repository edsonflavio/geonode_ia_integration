"""
GeoNode IA Integration System
==============================
Sistema completo para integração de Inteligências Artificiais com GeoNode,
enriquecimento automático de metadados e controle de acesso baseado em grupos.

Referências:
- GeoNode API: https://docs.geonode.org/en/master/devel/api/
- Django Permissions: https://docs.djangoproject.com/en/stable/topics/auth/
- Claude API: https://platform.claude.com/docs/
- OpenAI API: https://platform.openai.com/docs/

Autor: Sistema de IA para GeoNode
Data: 2025
Versão: 1.0
"""

import os
import json
import logging
import requests
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import hashlib

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import openai
except ImportError:
    openai = None

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# ENUMERAÇÕES E CLASSES DE DADOS
# ============================================================================

class AIProvider(Enum):
    """Provedores de IA suportados"""
    CLAUDE = "claude"
    OPENAI = "openai"


class PermissionLevel(Enum):
    """Níveis de permissão para datasets"""
    VIEWER = "viewer"  # Apenas leitura
    EDITOR = "editor"  # Pode editar metadados
    CURATOR = "curator"  # Aprovador de alterações
    ADMIN = "admin"  # Controle total


@dataclass
class DatasetMetadata:
    """Estrutura de metadados de dataset"""
    id: int
    title: str
    abstract: str
    keywords: List[str]
    category: Optional[str] = None
    enhanced_abstract: Optional[str] = None
    enhanced_keywords: Optional[List[str]] = None
    enrichment_timestamp: Optional[str] = None
    enrichment_provider: Optional[str] = None


@dataclass
class AccessControl:
    """Estrutura de controle de acesso"""
    dataset_id: int
    allowed_groups: List[str]
    editor_groups: List[str]
    curator_groups: List[str]
    pending_changes: List[Dict[str, Any]]
    approval_required: bool = True


# ============================================================================
# CLASSE PRINCIPAL: GEONODE AI MANAGER
# ============================================================================

class GeoNodeAIManager:
    """
    Gerenciador principal para integração de IA com GeoNode.
    
    Funcionalidades:
    - Conexão com API GeoNode
    - Enriquecimento automático de metadados com IA
    - Controle de acesso baseado em grupos Django
    - Gerenciamento de aprovações de alterações
    - Auditoria de alterações
    """
    
    def __init__(
        self,
        geonode_url: str,
        geonode_user: str,
        geonode_password: str,
        ai_provider: AIProvider = AIProvider.CLAUDE,
        ai_api_key: Optional[str] = None,
        geonode_api_token: Optional[str] = None
    ):
        """
        Inicializa o gerenciador.
        
        Args:
            geonode_url: URL base do GeoNode (ex: http://localhost:8000)
            geonode_user: Usuário admin do GeoNode
            geonode_password: Senha do admin GeoNode
            ai_provider: Provedor de IA (CLAUDE ou OPENAI)
            ai_api_key: Chave API da IA
            geonode_api_token: Token API alternativo do GeoNode
        """
        self.geonode_url = geonode_url.rstrip('/')
        self.geonode_user = geonode_user
        self.geonode_password = geonode_password
        self.geonode_api_token = geonode_api_token
        
        self.ai_provider = ai_provider
        self.ai_api_key = ai_api_key or os.getenv(
            'CLAUDE_API_KEY' if ai_provider == AIProvider.CLAUDE else 'OPENAI_API_KEY'
        )
        
        if not self.ai_api_key:
            raise ValueError(f"Chave API de {ai_provider.value} não fornecida")
        
        self._init_ai_client()
        self.session = self._create_session()
        
        logger.info(f"GeoNodeAIManager inicializado com {ai_provider.value}")
    
    def _init_ai_client(self):
        """Inicializa cliente de IA apropriado"""
        if self.ai_provider == AIProvider.CLAUDE:
            if not anthropic:
                raise ImportError("Claude SDK não instalado: pip install anthropic")
            self.ai_client = anthropic.Anthropic(api_key=self.ai_api_key)
        elif self.ai_provider == AIProvider.OPENAI:
            if not openai:
                raise ImportError("OpenAI SDK não instalado: pip install openai")
            self.ai_client = openai.OpenAI(api_key=self.ai_api_key)
        else:
            raise ValueError(f"Provedor desconhecido: {self.ai_provider}")
    
    def _create_session(self) -> requests.Session:
        """Cria sessão requests com autenticação"""
        session = requests.Session()
        if self.geonode_api_token:
            session.headers.update({
                'Authorization': f'Bearer {self.geonode_api_token}'
            })
        else:
            session.auth = (self.geonode_user, self.geonode_password)
        
        session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        return session
    
    # ========================================================================
    # MÉTODOS DE LISTAGEM E RECUPERAÇÃO DE DADOS
    # ========================================================================
    
    def list_datasets(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        Lista datasets disponíveis do GeoNode.
        
        Args:
            limit: Número máximo de resultados
            offset: Offset para paginação
            
        Returns:
            Lista de datasets
        """
        try:
            url = f"{self.geonode_url}/api/v2/datasets/"
            params = {'limit': limit, 'offset': offset}
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Listados {len(data.get('results', []))} datasets")
            return data.get('results', [])
        
        except requests.RequestException as e:
            logger.error(f"Erro ao listar datasets: {e}")
            return []
    
    def get_dataset(self, dataset_id: int) -> Optional[Dict]:
        """
        Obtém detalhes de um dataset específico.
        
        Args:
            dataset_id: ID do dataset
            
        Returns:
            Dicionário com dados do dataset ou None
        """
        try:
            url = f"{self.geonode_url}/api/v2/datasets/{dataset_id}/"
            response = self.session.get(url)
            response.raise_for_status()
            
            logger.info(f"Dataset {dataset_id} recuperado")
            return response.json()
        
        except requests.RequestException as e:
            logger.error(f"Erro ao recuperar dataset {dataset_id}: {e}")
            return None
    
    def list_groups(self) -> List[Dict]:
        """
        Lista todos os grupos disponíveis no GeoNode/Django.
        
        Returns:
            Lista de grupos com seus IDs e nomes
        """
        try:
            # Endpoint da API de grupos Django
            url = f"{self.geonode_url}/api/o/groups/"
            response = self.session.get(url)
            response.raise_for_status()
            
            groups = response.json().get('results', [])
            logger.info(f"Listados {len(groups)} grupos")
            return groups
        
        except requests.RequestException as e:
            logger.warning(f"Erro ao listar grupos (tentando fallback): {e}")
            # Fallback - retorna lista vazia
            return []
    
    def get_group_members(self, group_id: int) -> List[Dict]:
        """
        Obtém membros de um grupo específico.
        
        Args:
            group_id: ID do grupo
            
        Returns:
            Lista de membros do grupo
        """
        try:
            url = f"{self.geonode_url}/api/o/groups/{group_id}/users/"
            response = self.session.get(url)
            response.raise_for_status()
            
            members = response.json().get('results', [])
            logger.info(f"Grupo {group_id} tem {len(members)} membros")
            return members
        
        except requests.RequestException as e:
            logger.warning(f"Erro ao listar membros do grupo {group_id}: {e}")
            return []
    
    # ========================================================================
    # MÉTODOS DE ENRIQUECIMENTO COM IA
    # ========================================================================
    
    def enrich_metadata_with_ai(
        self,
        title: str,
        abstract: str,
        keywords: List[str],
        additional_info: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Enriquece metadados usando IA generativa.
        
        Args:
            title: Título do dataset
            abstract: Resumo/descrição atual
            keywords: Palavras-chave atuais
            additional_info: Informações adicionais (campo, tipos de dados)
            
        Returns:
            Dicionário com metadados enriquecidos
        """
        prompt = self._create_enrichment_prompt(
            title, abstract, keywords, additional_info
        )
        
        try:
            if self.ai_provider == AIProvider.CLAUDE:
                response = self.ai_client.messages.create(
                    model="claude-opus-4-20250805",
                    max_tokens=1024,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                enriched_text = response.content[0].text
            
            else:  # OpenAI
                response = self.ai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=1024
                )
                enriched_text = response.choices[0].message.content
            
            # Parsear resposta
            result = self._parse_enrichment_response(enriched_text)
            result['enrichment_timestamp'] = datetime.now().isoformat()
            result['enrichment_provider'] = self.ai_provider.value
            
            logger.info(f"Metadados enriquecidos para: {title}")
            return result
        
        except Exception as e:
            logger.error(f"Erro ao enriquecer metadados: {e}")
            return {
                'enhanced_abstract': abstract,
                'enhanced_keywords': keywords,
                'category': 'Não classificado',
                'error': str(e)
            }
    
    def _create_enrichment_prompt(
        self,
        title: str,
        abstract: str,
        keywords: List[str],
        additional_info: Optional[str] = None
    ) -> str:
        """Cria prompt para enriquecimento de metadados"""
        keywords_str = ', '.join(keywords) if keywords else 'Não especificadas'
        
        prompt = f"""Você é um especialista em dados geoespaciais e metadados de catálogos.

Analise os metadados abaixo e gere um enriquecimento automático:

TÍTULO: {title}
RESUMO ATUAL: {abstract}
PALAVRAS-CHAVE ATUAIS: {keywords_str}
"""
        
        if additional_info:
            prompt += f"INFORMAÇÕES ADICIONAIS: {additional_info}\n"
        
        prompt += """
Por favor, forneça em formato JSON estruturado:
{{
    "enhanced_abstract": "Descrição aprimorada (3-4 linhas, linguagem padronizada e formal)",
    "enhanced_keywords": ["palavra1", "palavra2", "palavra3", "palavra4", "palavra5"],
    "category": "Categoria temática sugerida (ex: Ambiente, Infraestrutura, Saúde, etc)",
    "quality_score": Pontuação de qualidade dos metadados atuais (0-100),
    "recommendations": ["Recomendação 1", "Recomendação 2"]
}}

Garanta que a resposta seja VÁLIDO JSON puro, sem markdown ou texto adicional."""
        
        return prompt
    
    def _parse_enrichment_response(self, response_text: str) -> Dict[str, Any]:
        """Parseia resposta da IA em formato JSON"""
        try:
            # Remover markdown code blocks se presentes
            clean_text = response_text.strip()
            if clean_text.startswith('```json'):
                clean_text = clean_text[7:]
            if clean_text.startswith('```'):
                clean_text = clean_text[3:]
            if clean_text.endswith('```'):
                clean_text = clean_text[:-3]
            
            result = json.loads(clean_text)
            return result
        
        except json.JSONDecodeError:
            logger.warning("Erro ao parsear JSON da IA, retornando estrutura padrão")
            return {
                'enhanced_abstract': response_text[:200],
                'enhanced_keywords': [],
                'category': 'Não classificado'
            }
    
    # ========================================================================
    # MÉTODOS DE ATUALIZAÇÃO DE METADADOS
    # ========================================================================
    
    def update_dataset_metadata(
        self,
        dataset_id: int,
        metadata: Dict[str, Any],
        user_id: Optional[int] = None,
        require_approval: bool = True
    ) -> Tuple[bool, str]:
        """
        Atualiza metadados de um dataset.
        
        Args:
            dataset_id: ID do dataset
            metadata: Dicionário com campos a atualizar
            user_id: ID do usuário fazendo a alteração
            require_approval: Se a alteração requer aprovação
            
        Returns:
            Tupla (sucesso, mensagem)
        """
        # Se requer aprovação, criar registro de alteração pendente
        if require_approval:
            change_id = self._create_pending_change(
                dataset_id, metadata, user_id
            )
            logger.info(f"Alteração pendente criada: {change_id}")
            return True, f"Alteração criada para aprovação: {change_id}"
        
        # Caso contrário, atualizar diretamente
        try:
            url = f"{self.geonode_url}/api/v2/datasets/{dataset_id}/"
            
            # Preparar payload apenas com campos permitidos
            payload = {
                'abstract': metadata.get('enhanced_abstract'),
                'keywords': metadata.get('enhanced_keywords', []),
                'category': metadata.get('category')
            }
            
            # Remover valores None
            payload = {k: v for k, v in payload.items() if v is not None}
            
            response = self.session.patch(url, json=payload)
            response.raise_for_status()
            
            # Registrar auditoria
            self._log_audit(
                'update_metadata',
                dataset_id,
                user_id,
                metadata
            )
            
            logger.info(f"Metadados do dataset {dataset_id} atualizados")
            return True, "Metadados atualizados com sucesso"
        
        except requests.RequestException as e:
            logger.error(f"Erro ao atualizar dataset {dataset_id}: {e}")
            return False, f"Erro: {str(e)}"
    
    # ========================================================================
    # MÉTODOS DE CONTROLE DE ACESSO
    # ========================================================================
    
    def set_dataset_access_control(
        self,
        dataset_id: int,
        access_config: AccessControl
    ) -> Tuple[bool, str]:
        """
        Configura controle de acesso para um dataset.
        
        Args:
            dataset_id: ID do dataset
            access_config: Configuração de acesso
            
        Returns:
            Tupla (sucesso, mensagem)
        """
        try:
            # Obter permissões existentes do dataset
            dataset = self.get_dataset(dataset_id)
            if not dataset:
                return False, "Dataset não encontrado"
            
            # Preparar configuração de permissões
            permissions_payload = self._build_permissions_payload(access_config)
            
            # Atualizar permissões via API
            url = f"{self.geonode_url}/api/v2/datasets/{dataset_id}/"
            response = self.session.patch(url, json=permissions_payload)
            response.raise_for_status()
            
            # Registrar configuração em storage local
            self._save_access_control(dataset_id, access_config)
            
            logger.info(f"Controle de acesso configurado para dataset {dataset_id}")
            return True, "Controle de acesso configurado com sucesso"
        
        except Exception as e:
            logger.error(f"Erro ao configurar acesso: {e}")
            return False, f"Erro: {str(e)}"
    
    def check_user_permission(
        self,
        user_id: int,
        dataset_id: int,
        permission: PermissionLevel
    ) -> bool:
        """
        Verifica se um usuário tem permissão para um dataset.
        
        Args:
            user_id: ID do usuário
            dataset_id: ID do dataset
            permission: Nível de permissão necessário
            
        Returns:
            True se o usuário tem permissão, False caso contrário
        """
        try:
            # Obter grupos do usuário
            url = f"{self.geonode_url}/api/v2/users/{user_id}/"
            response = self.session.get(url)
            response.raise_for_status()
            
            user_data = response.json()
            user_groups = user_data.get('groups', [])
            
            # Obter configuração de acesso do dataset
            access_control = self._load_access_control(dataset_id)
            if not access_control:
                # Se não há controle de acesso definido, permitir
                return True
            
            # Verificar permissão baseado em grupos
            if permission == PermissionLevel.VIEWER:
                allowed = any(g in access_control.allowed_groups for g in user_groups)
            elif permission == PermissionLevel.EDITOR:
                allowed = any(g in access_control.editor_groups for g in user_groups)
            elif permission == PermissionLevel.CURATOR:
                allowed = any(g in access_control.curator_groups for g in user_groups)
            else:
                allowed = False
            
            logger.info(
                f"Permissão verificada: usuário={user_id}, "
                f"dataset={dataset_id}, permissão={permission.value}, resultado={allowed}"
            )
            return allowed
        
        except Exception as e:
            logger.error(f"Erro ao verificar permissão: {e}")
            return False
    
    def check_group_permission(
        self,
        group_id: int,
        dataset_id: int,
        permission: PermissionLevel
    ) -> bool:
        """
        Verifica se um grupo tem permissão para um dataset.
        
        Args:
            group_id: ID do grupo
            dataset_id: ID do dataset
            permission: Nível de permissão necessário
            
        Returns:
            True se o grupo tem permissão
        """
        try:
            access_control = self._load_access_control(dataset_id)
            if not access_control:
                return True
            
            # Converter group_id para string para comparação
            group_str = str(group_id)
            
            if permission == PermissionLevel.VIEWER:
                return group_str in access_control.allowed_groups
            elif permission == PermissionLevel.EDITOR:
                return group_str in access_control.editor_groups
            elif permission == PermissionLevel.CURATOR:
                return group_str in access_control.curator_groups
            else:
                return False
        
        except Exception as e:
            logger.error(f"Erro ao verificar permissão de grupo: {e}")
            return False
    
    def _build_permissions_payload(
        self,
        access_config: AccessControl
    ) -> Dict[str, Any]:
        """Constrói payload de permissões para API do GeoNode"""
        # Este é um exemplo simplificado
        # A implementação real dependeria dos endpoints específicos do GeoNode
        return {
            'resource': access_config.dataset_id,
            'access_control': {
                'allowed_groups': access_config.allowed_groups,
                'editor_groups': access_config.editor_groups,
                'curator_groups': access_config.curator_groups
            }
        }
    
    # ========================================================================
    # MÉTODOS DE APROVAÇÃO DE ALTERAÇÕES
    # ========================================================================
    
    def _create_pending_change(
        self,
        dataset_id: int,
        metadata: Dict[str, Any],
        user_id: Optional[int] = None
    ) -> str:
        """Cria registro de alteração pendente de aprovação"""
        change_id = hashlib.md5(
            f"{dataset_id}{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]
        
        pending_change = {
            'change_id': change_id,
            'dataset_id': dataset_id,
            'user_id': user_id,
            'metadata': metadata,
            'created_at': datetime.now().isoformat(),
            'status': 'pending',
            'comments': []
        }
        
        # Salvar em storage (arquivo JSON)
        self._save_pending_change(pending_change)
        
        return change_id
    
    def get_pending_changes(self, dataset_id: int) -> List[Dict]:
        """Obtém alterações pendentes de um dataset"""
        try:
            import json
            pending_file = f".geonode_pending_changes_{dataset_id}.json"
            
            if not os.path.exists(pending_file):
                return []
            
            with open(pending_file, 'r') as f:
                changes = json.load(f)
            
            return changes
        
        except Exception as e:
            logger.error(f"Erro ao recuperar alterações pendentes: {e}")
            return []
    
    def approve_pending_change(
        self,
        change_id: str,
        dataset_id: int,
        curator_id: int,
        comments: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Aprova uma alteração pendente.
        
        Args:
            change_id: ID da alteração
            dataset_id: ID do dataset
            curator_id: ID do curador aprovando
            comments: Comentários da aprovação
            
        Returns:
            Tupla (sucesso, mensagem)
        """
        try:
            pending_changes = self.get_pending_changes(dataset_id)
            
            # Encontrar a alteração
            change = next(
                (c for c in pending_changes if c['change_id'] == change_id),
                None
            )
            
            if not change:
                return False, "Alteração não encontrada"
            
            # Atualizar status
            change['status'] = 'approved'
            change['approved_by'] = curator_id
            change['approved_at'] = datetime.now().isoformat()
            if comments:
                change['comments'].append({
                    'by': curator_id,
                    'text': comments,
                    'timestamp': datetime.now().isoformat()
                })
            
            # Aplicar alteração ao dataset
            success, msg = self.update_dataset_metadata(
                dataset_id,
                change['metadata'],
                curator_id,
                require_approval=False
            )
            
            # Atualizar arquivo de alterações pendentes
            self._save_pending_changes(dataset_id, pending_changes)
            
            logger.info(f"Alteração {change_id} aprovada")
            return True, f"Alteração aprovada e aplicada"
        
        except Exception as e:
            logger.error(f"Erro ao aprovar alteração: {e}")
            return False, f"Erro: {str(e)}"
    
    def reject_pending_change(
        self,
        change_id: str,
        dataset_id: int,
        curator_id: int,
        reason: Optional[str] = None
    ) -> Tuple[bool, str]:
        """Rejeita uma alteração pendente"""
        try:
            pending_changes = self.get_pending_changes(dataset_id)
            
            change = next(
                (c for c in pending_changes if c['change_id'] == change_id),
                None
            )
            
            if not change:
                return False, "Alteração não encontrada"
            
            change['status'] = 'rejected'
            change['rejected_by'] = curator_id
            change['rejected_at'] = datetime.now().isoformat()
            
            if reason:
                change['comments'].append({
                    'by': curator_id,
                    'text': f"REJEIÇÃO: {reason}",
                    'timestamp': datetime.now().isoformat()
                })
            
            self._save_pending_changes(dataset_id, pending_changes)
            
            logger.info(f"Alteração {change_id} rejeitada")
            return True, "Alteração rejeitada"
        
        except Exception as e:
            logger.error(f"Erro ao rejeitar alteração: {e}")
            return False, f"Erro: {str(e)}"
    
    # ========================================================================
    # MÉTODOS DE PERSISTÊNCIA DE DADOS
    # ========================================================================
    
    def _save_pending_change(self, change: Dict) -> None:
        """Salva alteração pendente em arquivo"""
        try:
            dataset_id = change['dataset_id']
            pending_file = f".geonode_pending_changes_{dataset_id}.json"
            
            # Carregar alterações existentes
            changes = []
            if os.path.exists(pending_file):
                with open(pending_file, 'r') as f:
                    changes = json.load(f)
            
            changes.append(change)
            
            # Salvar
            with open(pending_file, 'w') as f:
                json.dump(changes, f, indent=2, ensure_ascii=False)
        
        except Exception as e:
            logger.error(f"Erro ao salvar alteração pendente: {e}")
    
    def _save_pending_changes(
        self,
        dataset_id: int,
        changes: List[Dict]
    ) -> None:
        """Salva lista de alterações pendentes"""
        try:
            pending_file = f".geonode_pending_changes_{dataset_id}.json"
            with open(pending_file, 'w') as f:
                json.dump(changes, f, indent=2, ensure_ascii=False)
        
        except Exception as e:
            logger.error(f"Erro ao salvar alterações: {e}")
    
    def _save_access_control(
        self,
        dataset_id: int,
        access_control: AccessControl
    ) -> None:
        """Salva configuração de controle de acesso"""
        try:
            access_file = f".geonode_access_control_{dataset_id}.json"
            
            config_dict = {
                'dataset_id': access_control.dataset_id,
                'allowed_groups': access_control.allowed_groups,
                'editor_groups': access_control.editor_groups,
                'curator_groups': access_control.curator_groups,
                'approval_required': access_control.approval_required,
                'updated_at': datetime.now().isoformat()
            }
            
            with open(access_file, 'w') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)
        
        except Exception as e:
            logger.error(f"Erro ao salvar controle de acesso: {e}")
    
    def _load_access_control(self, dataset_id: int) -> Optional[AccessControl]:
        """Carrega configuração de controle de acesso"""
        try:
            access_file = f".geonode_access_control_{dataset_id}.json"
            
            if not os.path.exists(access_file):
                return None
            
            with open(access_file, 'r') as f:
                config_dict = json.load(f)
            
            return AccessControl(
                dataset_id=config_dict['dataset_id'],
                allowed_groups=config_dict['allowed_groups'],
                editor_groups=config_dict['editor_groups'],
                curator_groups=config_dict['curator_groups'],
                pending_changes=config_dict.get('pending_changes', []),
                approval_required=config_dict.get('approval_required', True)
            )
        
        except Exception as e:
            logger.error(f"Erro ao carregar controle de acesso: {e}")
            return None
    
    def _log_audit(
        self,
        action: str,
        dataset_id: int,
        user_id: Optional[int],
        details: Dict
    ) -> None:
        """Registra ação em log de auditoria"""
        try:
            audit_file = ".geonode_audit.log"
            
            audit_entry = {
                'timestamp': datetime.now().isoformat(),
                'action': action,
                'dataset_id': dataset_id,
                'user_id': user_id,
                'details': details
            }
            
            with open(audit_file, 'a') as f:
                f.write(json.dumps(audit_entry, ensure_ascii=False) + "\n")
        
        except Exception as e:
            logger.error(f"Erro ao registrar auditoria: {e}")
    
    # ========================================================================
    # MÉTODOS UTILITÁRIOS
    # ========================================================================
    
    def enrich_all_datasets(
        self,
        batch_size: int = 10
    ) -> Dict[str, Any]:
        """
        Enriquece metadados de todos os datasets.
        
        Args:
            batch_size: Número de datasets por requisição
            
        Returns:
            Dicionário com estatísticas de enriquecimento
        """
        stats = {
            'total': 0,
            'enriched': 0,
            'failed': 0,
            'errors': []
        }
        
        offset = 0
        while True:
            datasets = self.list_datasets(limit=batch_size, offset=offset)
            if not datasets:
                break
            
            for dataset in datasets:
                stats['total'] += 1
                
                try:
                    # Enriquecer metadados
                    enrichment = self.enrich_metadata_with_ai(
                        title=dataset.get('title', ''),
                        abstract=dataset.get('abstract', ''),
                        keywords=dataset.get('keywords', [])
                    )
                    
                    # Atualizar dataset
                    success, msg = self.update_dataset_metadata(
                        dataset['id'],
                        enrichment,
                        require_approval=False
                    )
                    
                    if success:
                        stats['enriched'] += 1
                    else:
                        stats['failed'] += 1
                        stats['errors'].append({'dataset': dataset['id'], 'error': msg})
                
                except Exception as e:
                    stats['failed'] += 1
                    stats['errors'].append({'dataset': dataset.get('id'), 'error': str(e)})
            
            offset += batch_size
        
        logger.info(f"Enriquecimento concluído: {stats}")
        return stats


# ============================================================================
# EXEMPLO DE USO
# ============================================================================

if __name__ == "__main__":
    # Configurar credenciais (usar variáveis de ambiente em produção)
    GEONODE_URL = os.getenv('GEONODE_URL', 'http://localhost:8000')
    GEONODE_USER = os.getenv('GEONODE_USER', 'admin')
    GEONODE_PASSWORD = os.getenv('GEONODE_PASSWORD', 'admin')
    CLAUDE_API_KEY = os.getenv('CLAUDE_API_KEY', '')
    
    # Inicializar gerenciador
    manager = GeoNodeAIManager(
        geonode_url=GEONODE_URL,
        geonode_user=GEONODE_USER,
        geonode_password=GEONODE_PASSWORD,
        ai_provider=AIProvider.CLAUDE,
        ai_api_key=CLAUDE_API_KEY
    )
    
    # Exemplo 1: Listar datasets
    print("=" * 70)
    print("EXEMPLO 1: LISTANDO DATASETS")
    print("=" * 70)
    datasets = manager.list_datasets(limit=5)
    for ds in datasets:
        print(f"ID: {ds['id']} | Título: {ds['title']}")
    
    # Exemplo 2: Enriquecer metadados de um dataset
    if datasets:
        print("\n" + "=" * 70)
        print("EXEMPLO 2: ENRIQUECENDO METADADOS")
        print("=" * 70)
        
        dataset = datasets[0]
        enrichment = manager.enrich_metadata_with_ai(
            title=dataset.get('title', ''),
            abstract=dataset.get('abstract', ''),
            keywords=dataset.get('keywords', [])
        )
        
        print(f"\nDataset: {dataset['title']}")
        print(f"Abstract original: {dataset.get('abstract', 'N/A')}")
        print(f"\nAbstract enriquecido: {enrichment.get('enhanced_abstract', 'N/A')}")
        print(f"Categoria: {enrichment.get('category', 'N/A')}")
        print(f"Palavras-chave: {', '.join(enrichment.get('enhanced_keywords', []))}")
    
    # Exemplo 3: Configurar controle de acesso
    print("\n" + "=" * 70)
    print("EXEMPLO 3: CONFIGURANDO CONTROLE DE ACESSO")
    print("=" * 70)
    
    if datasets:
        dataset_id = datasets[0]['id']
        
        # Criar configuração de acesso
        access_config = AccessControl(
            dataset_id=dataset_id,
            allowed_groups=['editors', 'viewers'],  # Grupos que podem ver
            editor_groups=['editors'],  # Grupos que podem editar
            curator_groups=['curators'],  # Grupos que aprovam alterações
            pending_changes=[],
            approval_required=True
        )
        
        success, msg = manager.set_dataset_access_control(dataset_id, access_config)
        print(f"Configuração de acesso: {msg}")
    
    # Exemplo 4: Verificar permissões
    print("\n" + "=" * 70)
    print("EXEMPLO 4: VERIFICANDO PERMISSÕES")
    print("=" * 70)
    
    if datasets:
        dataset_id = datasets[0]['id']
        user_id = 1
        
        has_view = manager.check_user_permission(
            user_id, dataset_id, PermissionLevel.VIEWER
        )
        has_edit = manager.check_user_permission(
            user_id, dataset_id, PermissionLevel.EDITOR
        )
        
        print(f"Usuário {user_id}:")
        print(f"  Pode visualizar: {has_view}")
        print(f"  Pode editar: {has_edit}")
    
    print("\n" + "=" * 70)
    print("EXEMPLOS CONCLUÍDOS!")
    print("=" * 70)
