import { useMutation, useQueryClient } from '@tanstack/react-query';
import { randomUUID } from 'expo-crypto';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useRef, useState } from 'react';

import { ApiError } from '../../../api/client';
import { useSession } from '../../../api/session';
import type { Dataset, Metadata, Proposal, Suggestion } from '../../../api/types';
import { Action, Busy, Copy, ErrorNotice, Field, Page, Section, Title } from '../../../components/ui';
import { useDataset } from '../../../features/catalog';
import { MetadataCard } from '../../../features/metadata';

export default function EditScreen() {
  const { id, type } = useLocalSearchParams<{ id: string; type?: string }>();
  const resourceType = type === 'document' || type === 'raster' ? type : 'dataset';
  const dataset = useDataset(id ?? '', resourceType);
  if (type && type !== 'dataset' && type !== 'document' && type !== 'raster') {
    return <Page><Copy>Tipo de recurso inválido.</Copy></Page>;
  }
  if (!id || !/^\d+$/.test(id)) return <Page><Copy>Conjunto de dados inválido.</Copy></Page>;
  if (!dataset.data && dataset.isPending) return <Page><Busy /></Page>;
  if (!dataset.data) return <Page>
    <ErrorNotice error={dataset.error} />
    <Action label="Recarregar conjunto" onPress={() => void dataset.refetch()} />
  </Page>;
  return <ProposalEditor
    key={`${dataset.data.resource_type}:${id}`}
    dataset={dataset.data}
    reload={() => dataset.refetch()}
  />;
}

function ProposalEditor({ dataset, reload }: {
  dataset: Dataset;
  reload: () => Promise<{ data?: Dataset; error?: unknown; isError: boolean }>;
}) {
  const router = useRouter();
  const cache = useQueryClient();
  const { request } = useSession();
  const [source, setSource] = useState(dataset);
  const [abstract, setAbstract] = useState(source.metadata.abstract);
  const [keywords, setKeywords] = useState(source.metadata.keywords.join('\n'));
  const [category, setCategory] = useState(source.metadata.category ?? '');
  const [preview, setPreview] = useState<Suggestion | null>(null);
  const [reloadError, setReloadError] = useState<unknown>(null);
  const [reloading, setReloading] = useState(false);
  const lastAttempt = useRef<{ payload: string; key: string } | undefined>(undefined);

  const suggestion = useMutation({
    mutationFn: () => request<Suggestion>(
      `/resources/${source.resource_type}/${source.id}/suggestions/`, { method: 'POST' },
    ),
    onSuccess: setPreview,
  });
  const submission = useMutation({
    mutationFn: ({ payload, key }: { payload: string; key: string }) =>
      request<Proposal>(`/resources/${source.resource_type}/${source.id}/proposals/`, {
        method: 'POST',
        body: payload,
        headers: { 'Idempotency-Key': key },
      }),
    onSuccess: proposal => {
      void cache.invalidateQueries({ queryKey: ['proposals'] });
      router.replace({ pathname: '/proposals/[id]', params: { id: proposal.id } });
    },
  });

  const proposed: Metadata = {
    abstract: abstract.trim(),
    keywords: [...new Set(keywords.split('\n').map(word => word.trim()).filter(Boolean))].sort(),
    category: category.trim() || null,
  };
  const changes: Partial<Metadata> = {};
  if (proposed.abstract !== source.metadata.abstract.trim()) changes.abstract = proposed.abstract;
  if (proposed.category !== source.metadata.category) changes.category = proposed.category;
  if (JSON.stringify(proposed.keywords) !== JSON.stringify([...source.metadata.keywords].sort())) {
    changes.keywords = proposed.keywords;
  }

  const invalidKeywords = proposed.keywords.length > 50 || proposed.keywords.some(word => word.length > 100);
  const conflict = submission.error instanceof ApiError && submission.error.status === 409;
  const stale = dataset.version !== source.version;
  const disabled = submission.isPending || reloading;

  function send() {
    const payload = JSON.stringify({ source_version: source.version, changes });
    if (lastAttempt.current?.payload !== payload) lastAttempt.current = { payload, key: randomUUID() };
    submission.mutate(lastAttempt.current);
  }

  async function updateSource() {
    setReloading(true);
    setReloadError(null);
    try {
      const result = await reload();
      if (result.isError || !result.data) throw result.error ?? new Error('Não foi possível atualizar os metadados.');
      const latest = result.data;
      if (!('abstract' in changes)) setAbstract(latest.metadata.abstract);
      if (!('keywords' in changes)) setKeywords(latest.metadata.keywords.join('\n'));
      if (!('category' in changes)) setCategory(latest.metadata.category ?? '');
      setSource(latest);
      submission.reset();
    } catch (error) {
      setReloadError(error);
    } finally {
      setReloading(false);
    }
  }

  if (!dataset.actions?.edit) {
    return <Page><Copy>Sua conta não pode propor alterações neste conjunto.</Copy></Page>;
  }

  return <Page>
    <Title>{source.title}</Title>
    <MetadataCard title="Metadados de origem" metadata={source.metadata} />
    <Field label="Resumo proposto" value={abstract} onChangeText={setAbstract}
      maxLength={20000} multiline editable={!disabled} />
    <Field label="Palavras-chave propostas, uma por linha" value={keywords} onChangeText={setKeywords}
      multiline editable={!disabled} />
    {invalidKeywords && <Copy>Use até 50 palavras-chave com até 100 caracteres cada.</Copy>}
    <Field label="Identificador da categoria proposta" value={category} onChangeText={setCategory}
      maxLength={120} autoCapitalize="none" editable={!disabled} />
    <Action label={suggestion.isPending ? 'Consultando IA…' : 'Gerar sugestão com IA'}
      onPress={() => suggestion.mutate()} disabled={disabled || suggestion.isPending} secondary />
    <ErrorNotice error={suggestion.error} />
    {preview && <Section>
      <MetadataCard title="Sugestão da IA" metadata={preview} />
      <Copy>{preview.quality_score === null
        ? 'Qualidade dos metadados de origem: indisponível'
        : `Qualidade dos metadados de origem: ${preview.quality_score}/100`}</Copy>
      <Action label="Usar sugestão no formulário" disabled={disabled} onPress={() => {
        setAbstract(preview.abstract);
        setKeywords(preview.keywords.join('\n'));
        setCategory(preview.category ?? '');
        setPreview(null);
      }} />
      <Action label="Descartar sugestão" secondary onPress={() => setPreview(null)} />
    </Section>}
    {(stale || conflict) && <>
      {stale && <Copy>Há metadados publicados mais recentes. Atualize a origem e revise suas alterações.</Copy>}
      <Action label={reloading ? 'Atualizando…' : 'Atualizar origem e manter minhas alterações'}
        secondary disabled={disabled} onPress={() => void updateSource()} />
      <ErrorNotice error={reloadError} />
    </>}
    <ErrorNotice error={submission.error} />
    <Action label={submission.isPending ? 'Enviando…' : 'Enviar para revisão'} onPress={send}
      disabled={disabled || stale || invalidKeywords || !Object.keys(changes).length} />
  </Page>;
}
