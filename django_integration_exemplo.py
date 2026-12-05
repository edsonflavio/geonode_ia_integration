"""
GeoNode IA Integration - Integração com Django REST Framework
==============================================================

Exemplo de como integrar o sistema em uma aplicação Django existente,
criando endpoints REST para as operações.

Este arquivo deve ser adaptado para sua estrutura de projeto Django.
"""

# ============================================================================
# MODELS.PY - Modelos Django para Rastreamento
# ============================================================================

from django.db import models
from django.contrib.auth.models import User, Group
from geonode.layers.models import Layer
import json


class MetadataEnrichment(models.Model):
    '''Modelo para rastrear enriquecimentos de metadados'''
    
    dataset = models.OneToOneField(Layer, on_delete=models.CASCADE)
    original_abstract = models.TextField()
    enriched_abstract = models.TextField()
    original_keywords = models.JSONField(default=list)
    enriched_keywords = models.JSONField(default=list)
    category = models.CharField(max_length=100, blank=True, null=True)
    ai_provider = models.CharField(
        max_length=20,
        choices=[('claude', 'Claude'), ('openai', 'OpenAI')]
    )
    quality_score = models.IntegerField(null=True)
    enriched_at = models.DateTimeField(auto_now_add=True)
    enriched_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Enriquecimento de Metadados'
        verbose_name_plural = 'Enriquecimentos de Metadados'
    
    def __str__(self):
        return f"{self.dataset.title} - Enriquecido em {self.enriched_at}"


class MetadataChange(models.Model):
    '''Modelo para rastrear alterações de metadados com aprovação'''
    
    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('approved', 'Aprovado'),
        ('rejected', 'Rejeitado'),
    ]
    
    dataset = models.ForeignKey(Layer, on_delete=models.CASCADE)
    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='requested_metadata_changes'
    )
    old_abstract = models.TextField()
    new_abstract = models.TextField()
    old_keywords = models.JSONField()
    new_keywords = models.JSONField()
    old_category = models.CharField(max_length=100, blank=True, null=True)
    new_category = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Aprovação
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_metadata_changes'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_comments = models.TextField(blank=True)
    
    class Meta:
        verbose_name = 'Alteração de Metadados'
        verbose_name_plural = 'Alterações de Metadados'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.dataset.title} - {self.status}"


class DatasetAccessControl(models.Model):
    '''Modelo para controle granular de acesso a datasets'''
    
    dataset = models.OneToOneField(Layer, on_delete=models.CASCADE)
    viewer_groups = models.ManyToManyField(
        Group,
        related_name='datasets_can_view',
        blank=True
    )
    editor_groups = models.ManyToManyField(
        Group,
        related_name='datasets_can_edit',
        blank=True
    )
    curator_groups = models.ManyToManyField(
        Group,
        related_name='datasets_can_curate',
        blank=True
    )
    approval_required = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Controle de Acesso do Dataset'
        verbose_name_plural = 'Controles de Acesso de Datasets'
    
    def __str__(self):
        return f"Acesso - {self.dataset.title}"
"""

# ============================================================================
# SERIALIZERS.PY - Serializers DRF
# ============================================================================

"""
from rest_framework import serializers
from django.contrib.auth.models import Group


class MetadataEnrichmentSerializer(serializers.ModelSerializer):
    '''Serializer para enriquecimento de metadados'''
    
    class Meta:
        model = MetadataEnrichment
        fields = [
            'id',
            'dataset',
            'original_abstract',
            'enriched_abstract',
            'original_keywords',
            'enriched_keywords',
            'category',
            'ai_provider',
            'quality_score',
            'enriched_at',
            'enriched_by'
        ]
        read_only_fields = ['enriched_at', 'enriched_by']


class MetadataChangeSerializer(serializers.ModelSerializer):
    '''Serializer para rastreamento de alterações'''
    
    requested_by_username = serializers.CharField(
        source='requested_by.username',
        read_only=True
    )
    approved_by_username = serializers.CharField(
        source='approved_by.username',
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = MetadataChange
        fields = [
            'id',
            'dataset',
            'requested_by',
            'requested_by_username',
            'old_abstract',
            'new_abstract',
            'old_keywords',
            'new_keywords',
            'old_category',
            'new_category',
            'status',
            'created_at',
            'approved_by',
            'approved_by_username',
            'approved_at',
            'approval_comments'
        ]
        read_only_fields = ['created_at']


class DatasetAccessControlSerializer(serializers.ModelSerializer):
    '''Serializer para controle de acesso'''
    
    viewer_groups = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        many=True
    )
    editor_groups = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        many=True
    )
    curator_groups = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        many=True
    )
    
    class Meta:
        model = DatasetAccessControl
        fields = [
            'id',
            'dataset',
            'viewer_groups',
            'editor_groups',
            'curator_groups',
            'approval_required',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
"""

# ============================================================================
# VIEWS.PY - ViewSets e Endpoints
# ============================================================================

"""
from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User, Group
from geonode.layers.models import Layer
from django.utils.timezone import now
from datetime import timedelta

from geonode_ia_integration import (
    GeoNodeAIManager,
    AIProvider,
    PermissionLevel,
    AccessControl
)
from .models import MetadataEnrichment, MetadataChange, DatasetAccessControl
from .serializers import (
    MetadataEnrichmentSerializer,
    MetadataChangeSerializer,
    DatasetAccessControlSerializer
)


class MetadataEnrichmentViewSet(viewsets.ModelViewSet):
    '''ViewSet para gerenciar enriquecimento de metadados'''
    
    queryset = MetadataEnrichment.objects.all()
    serializer_class = MetadataEnrichmentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_ai_manager(self):
        '''Instancia gerenciador de IA'''
        return GeoNodeAIManager(
            geonode_url='http://localhost:8000',
            geonode_user='admin',
            geonode_password='admin',
            ai_provider=AIProvider.CLAUDE,
            ai_api_key='seu_token_aqui'
        )
    
    @action(detail=False, methods=['post'])
    def enrich_dataset(self, request):
        '''Enriquece metadados de um dataset específico'''
        
        dataset_id = request.data.get('dataset_id')
        if not dataset_id:
            return Response(
                {'error': 'dataset_id é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            dataset = Layer.objects.get(id=dataset_id)
        except Layer.DoesNotExist:
            return Response(
                {'error': 'Dataset não encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Verificar permissão
        manager = self.get_ai_manager()
        if not manager.check_user_permission(
            request.user.id,
            dataset_id,
            PermissionLevel.EDITOR
        ):
            return Response(
                {'error': 'Sem permissão para editar este dataset'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Enriquecer
        enrichment = manager.enrich_metadata_with_ai(
            title=dataset.title,
            abstract=dataset.abstract or '',
            keywords=dataset.keywords or []
        )
        
        # Salvar no banco de dados
        meta_enrichment, created = MetadataEnrichment.objects.update_or_create(
            dataset=dataset,
            defaults={
                'original_abstract': dataset.abstract or '',
                'enriched_abstract': enrichment.get('enhanced_abstract', ''),
                'original_keywords': dataset.keywords or [],
                'enriched_keywords': enrichment.get('enhanced_keywords', []),
                'category': enrichment.get('category'),
                'ai_provider': 'claude',
                'quality_score': enrichment.get('quality_score'),
                'enriched_by': request.user
            }
        )
        
        serializer = self.get_serializer(meta_enrichment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['post'])
    def enrich_all(self, request):
        '''Enriquece todos os datasets'''
        
        # Verificar permissão de admin
        if not request.user.is_staff:
            return Response(
                {'error': 'Apenas administradores podem enriquecer todos'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        manager = self.get_ai_manager()
        stats = manager.enrich_all_datasets(batch_size=10)
        
        return Response(stats, status=status.HTTP_200_OK)


class MetadataChangeViewSet(viewsets.ModelViewSet):
    '''ViewSet para gerenciar alterações de metadados com aprovação'''
    
    queryset = MetadataChange.objects.all()
    serializer_class = MetadataChangeSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        '''Define o usuário que requisita a alteração'''
        serializer.save(requested_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        '''Aprova uma alteração de metadados'''
        
        change = self.get_object()
        
        # Verificar se é curador
        curator_groups = Group.objects.filter(
            name__in=['curators', 'administrators']
        )
        if not request.user.groups.filter(name__in=['curators', 'administrators']).exists():
            return Response(
                {'error': 'Sem permissão para aprovar'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Atualizar dataset
        dataset = change.dataset
        dataset.abstract = change.new_abstract
        dataset.keywords = change.new_keywords
        dataset.save()
        
        # Marcar como aprovado
        change.status = 'approved'
        change.approved_by = request.user
        change.approved_at = now()
        change.approval_comments = request.data.get('comments', '')
        change.save()
        
        serializer = self.get_serializer(change)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        '''Rejeita uma alteração de metadados'''
        
        change = self.get_object()
        
        # Verificar permissão
        if not request.user.groups.filter(name__in=['curators', 'administrators']).exists():
            return Response(
                {'error': 'Sem permissão para rejeitar'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        change.status = 'rejected'
        change.approved_by = request.user
        change.approved_at = now()
        change.approval_comments = request.data.get('reason', '')
        change.save()
        
        serializer = self.get_serializer(change)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def get_queryset(self):
        '''Filtra alterações por dataset se especificado'''
        queryset = super().get_queryset()
        
        dataset_id = self.request.query_params.get('dataset_id')
        if dataset_id:
            queryset = queryset.filter(dataset_id=dataset_id)
        
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset


class DatasetAccessControlViewSet(viewsets.ModelViewSet):
    '''ViewSet para gerenciar controle de acesso a datasets'''
    
    queryset = DatasetAccessControl.objects.all()
    serializer_class = DatasetAccessControlSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    @action(detail=False, methods=['get'])
    def user_accessible_datasets(self, request):
        '''Lista datasets que o usuário pode acessar'''
        
        user_groups = request.user.groups.all()
        
        datasets = DatasetAccessControl.objects.filter(
            viewer_groups__in=user_groups
        ).distinct()
        
        serializer = self.get_serializer(datasets, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def user_editable_datasets(self, request):
        '''Lista datasets que o usuário pode editar'''
        
        user_groups = request.user.groups.all()
        
        datasets = DatasetAccessControl.objects.filter(
            editor_groups__in=user_groups
        ).distinct()
        
        serializer = self.get_serializer(datasets, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def user_curator_datasets(self, request):
        '''Lista datasets que o usuário pode curar (aprovar)'''
        
        user_groups = request.user.groups.all()
        
        datasets = DatasetAccessControl.objects.filter(
            curator_groups__in=user_groups
        ).distinct()
        
        serializer = self.get_serializer(datasets, many=True)
        return Response(serializer.data)
"""

# ============================================================================
# URLS.PY - URLs dos ViewSets
# ============================================================================

"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    MetadataEnrichmentViewSet,
    MetadataChangeViewSet,
    DatasetAccessControlViewSet
)

router = DefaultRouter()
router.register(r'enrichments', MetadataEnrichmentViewSet)
router.register(r'changes', MetadataChangeViewSet)
router.register(r'access-control', DatasetAccessControlViewSet)

urlpatterns = [
    path('api/', include(router.urls)),
]
"""

# ============================================================================
# PERMISSIONS.PY - Permissões Customizadas
# ============================================================================

"""
from rest_framework import permissions
from geonode_ia_integration import PermissionLevel


class CanViewDataset(permissions.BasePermission):
    '''Permissão: pode visualizar dataset'''
    
    def has_object_permission(self, request, view, obj):
        from .models import DatasetAccessControl
        
        try:
            access = DatasetAccessControl.objects.get(dataset=obj.dataset)
            return request.user.groups.filter(
                id__in=access.viewer_groups.all()
            ).exists()
        except:
            return True  # Padrão: permitir se não há controle


class CanEditDataset(permissions.BasePermission):
    '''Permissão: pode editar metadados do dataset'''
    
    def has_object_permission(self, request, view, obj):
        from .models import DatasetAccessControl
        
        try:
            access = DatasetAccessControl.objects.get(dataset=obj.dataset)
            return request.user.groups.filter(
                id__in=access.editor_groups.all()
            ).exists()
        except:
            return request.user.is_staff


class CanCurateDataset(permissions.BasePermission):
    '''Permissão: pode aprovar alterações do dataset'''
    
    def has_object_permission(self, request, view, obj):
        from .models import DatasetAccessControl
        
        try:
            access = DatasetAccessControl.objects.get(dataset=obj.dataset)
            return request.user.groups.filter(
                id__in=access.curator_groups.all()
            ).exists()
        except:
            return request.user.is_staff
"""

# ============================================================================
# ADMIN.PY - Interface Admin Django
# ============================================================================

"""
from django.contrib import admin
from .models import MetadataEnrichment, MetadataChange, DatasetAccessControl


@admin.register(MetadataEnrichment)
class MetadataEnrichmentAdmin(admin.ModelAdmin):
    list_display = [
        'dataset',
        'ai_provider',
        'quality_score',
        'enriched_at',
        'enriched_by'
    ]
    list_filter = ['ai_provider', 'enriched_at']
    search_fields = ['dataset__title']
    readonly_fields = ['enriched_at', 'enriched_by']
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.enriched_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(MetadataChange)
class MetadataChangeAdmin(admin.ModelAdmin):
    list_display = [
        'dataset',
        'requested_by',
        'status',
        'created_at',
        'approved_by'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['dataset__title', 'requested_by__username']
    readonly_fields = ['created_at', 'requested_by']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('dataset', 'requested_by', 'created_at')
        }),
        ('Conteúdo Original', {
            'fields': ('old_abstract', 'old_keywords', 'old_category'),
            'classes': ('collapse',)
        }),
        ('Conteúdo Novo', {
            'fields': ('new_abstract', 'new_keywords', 'new_category')
        }),
        ('Aprovação', {
            'fields': ('status', 'approved_by', 'approved_at', 'approval_comments')
        }),
    )


@admin.register(DatasetAccessControl)
class DatasetAccessControlAdmin(admin.ModelAdmin):
    list_display = ['dataset', 'approval_required', 'updated_at']
    filter_horizontal = ['viewer_groups', 'editor_groups', 'curator_groups']
    search_fields = ['dataset__title']
    readonly_fields = ['created_at', 'updated_at']
"""

# ============================================================================
# EXAMPLE API CALLS
# ============================================================================

EXEMPLOS DE CHAMADAS À API
===========================

1. Enriquecer um dataset:
POST /api/enrichments/enrich_dataset/
{
    "dataset_id": 1
}

2. Enriquecer todos os datasets:
POST /api/enrichments/enrich_all/

3. Solicitar alteração de metadados:
POST /api/changes/
{
    "dataset": 1,
    "new_abstract": "Nova descrição...",
    "new_keywords": ["palavra1", "palavra2"],
    "new_category": "Nova categoria"
}

4. Listar alterações pendentes:
GET /api/changes/?status=pending

5. Aprovar alteração:
POST /api/changes/1/approve/
{
    "comments": "Alteração aprovada"
}

6. Rejeitar alteração:
POST /api/changes/1/reject/
{
    "reason": "Metadados incompletos"
}

7. Configurar controle de acesso:
POST /api/access-control/
{
    "dataset": 1,
    "viewer_groups": [1, 2],
    "editor_groups": [2],
    "curator_groups": [3],
    "approval_required": true
}

8. Listar datasets acessíveis pelo usuário:
GET /api/access-control/user_accessible_datasets/

9. Listar datasets editáveis pelo usuário:
GET /api/access-control/user_editable_datasets/

10. Listar datasets que o usuário pode curar:
GET /api/access-control/user_curator_datasets/
"""

print("Django Integration Example - Copie os modelos, serializers e views para seu projeto")
