import { useInfiniteQuery } from '@tanstack/react-query';
import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback } from 'react';
import { FlatList, View } from 'react-native';

import { useSession } from '../../../api/session';
import type { ProposalPage } from '../../../api/types';
import { Action, Busy, Copy, ErrorNotice, Row, listStyle } from '../../../components/ui';
import { resourceTypeLabel } from '../../../features/catalog';
import { formatDate, proposalStatus } from '../../../features/proposals';

export default function ProposalsScreen() {
  const router = useRouter();
  const { request } = useSession();
  const proposals = useInfiniteQuery({
    queryKey: ['proposals'],
    initialPageParam: 0,
    queryFn: ({ pageParam, signal }) =>
      request<ProposalPage>(`/proposals/?mine=true&limit=20&offset=${pageParam}`, { signal }),
    getNextPageParam: (page, _pages, offset) => page.next ? offset + page.results.length : undefined,
  });
  const { refetch } = proposals;
  useFocusEffect(useCallback(() => { void refetch({ cancelRefetch: false }); }, [refetch]));

  const rows = proposals.data?.pages.flatMap(page => page.results) ?? [];
  return <FlatList
    style={listStyle.surface}
    contentContainerStyle={listStyle.content}
    data={rows}
    keyExtractor={item => item.id}
    refreshing={proposals.isRefetching}
    onRefresh={() => void refetch()}
    ListHeaderComponent={<View><ErrorNotice error={proposals.error} /></View>}
    ListEmptyComponent={proposals.isPending ? <Busy /> : proposals.isError
      ? <Action label="Recarregar propostas" onPress={() => void refetch()} />
      : <Copy>Suas propostas de metadados aparecerão aqui.</Copy>}
    ListFooterComponent={proposals.hasNextPage
      ? <Action label={proposals.isFetchingNextPage ? 'Carregando…' : 'Carregar mais propostas'}
        secondary disabled={proposals.isFetching} onPress={() => void proposals.fetchNextPage()} />
      : null}
    renderItem={({ item }) => <Row title={item.dataset_title}
      description={`${resourceTypeLabel(item.resource_type)} · ${proposalStatus(item)} · ${formatDate(item.created_at)}`}
      onPress={() => router.push({ pathname: '/proposals/[id]', params: { id: item.id } })} />}
  />;
}
