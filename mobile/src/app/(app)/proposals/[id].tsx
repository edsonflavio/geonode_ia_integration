import { useQuery } from '@tanstack/react-query';
import { useFocusEffect, useLocalSearchParams } from 'expo-router';
import { useCallback, useState } from 'react';

import { useSession } from '../../../api/session';
import type { Proposal } from '../../../api/types';
import { Action, Busy, Copy, ErrorNotice, Heading, Page, Section, Title } from '../../../components/ui';
import { resourceTypeLabel } from '../../../features/catalog';
import { MetadataCard } from '../../../features/metadata';
import { formatDate, proposalStatus } from '../../../features/proposals';

export default function ProposalScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { request } = useSession();
  const [refreshNotice, setRefreshNotice] = useState('');
  const valid = typeof id === 'string' && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(id);
  const query = useQuery({
    queryKey: ['proposal', id],
    queryFn: ({ signal }) => request<Proposal>(`/proposals/${id}/`, { signal }),
    enabled: valid,
  });
  const { refetch } = query;
  useFocusEffect(useCallback(() => { if (valid) void refetch({ cancelRefetch: false }); }, [valid, refetch]));

  async function updateStatus() {
    setRefreshNotice('');
    const result = await refetch({ cancelRefetch: false });
    if (result.isSuccess && result.data) {
      setRefreshNotice(`Consulta concluída. Situação atual: ${proposalStatus(result.data)}.`);
    }
  }

  if (!valid) return <Page><Copy>Proposta inválida.</Copy></Page>;
  if (!query.data && query.isPending) return <Page><Busy /></Page>;
  if (!query.data) {
    return <Page><ErrorNotice error={query.error} />
      <Action label="Recarregar proposta" onPress={() => void refetch()} />
    </Page>;
  }

  const proposal = query.data;
  return <Page>
    <Title>{proposal.dataset_title}</Title>
    <Section>
      <Copy>Tipo de recurso: {resourceTypeLabel(proposal.resource_type)}</Copy>
      <Heading>{proposalStatus(proposal)}</Heading>
      <Copy>Enviada em {formatDate(proposal.created_at)}</Copy>
      {proposal.reviewed_at && <Copy>Revisada em {formatDate(proposal.reviewed_at)}</Copy>}
      {!!proposal.comment && <Copy>{proposal.comment}</Copy>}
    </Section>
    <MetadataCard title="Metadados antes da proposta" metadata={proposal.original} />
    <MetadataCard title="Metadados propostos" metadata={{ ...proposal.original, ...proposal.changes }} />
    <ErrorNotice error={query.error} />
    <Action label={query.isFetching ? 'Atualizando…' : 'Atualizar situação'} secondary
      disabled={query.isFetching} onPress={() => void updateStatus()} />
    {!!refreshNotice && <Copy>{refreshNotice}</Copy>}
  </Page>;
}
