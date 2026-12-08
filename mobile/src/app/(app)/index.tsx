import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import { FlatList, View } from 'react-native';

import { useSession } from '../../api/session';
import type { Identity } from '../../api/types';
import { Action, Busy, Copy, ErrorNotice, Field, Row, Title, listStyle } from '../../components/ui';
import { resourceTypeLabel, useCatalog } from '../../features/catalog';

export default function CatalogScreen() {
  const router = useRouter();
  const { logout, request } = useSession();
  const [input, setInput] = useState('');
  const [search, setSearch] = useState('');
  const catalog = useCatalog(search);
  const identity = useQuery({
    queryKey: ['identity'],
    queryFn: ({ signal }) => request<Identity>('/me/', { signal }),
  });
  const rows = catalog.data?.pages.flatMap(page => page.results) ?? [];
  const hasError = catalog.isError;
  const searchCatalog = () => {
    const next = input.trim();
    if (next === search) void catalog.refetch();
    else setSearch(next);
  };

  return <FlatList
    style={listStyle.surface}
    contentContainerStyle={listStyle.content}
    keyboardShouldPersistTaps="handled"
    data={rows}
    keyExtractor={item => `${item.resource_type}:${item.id}`}
    refreshing={catalog.isRefetching}
    onRefresh={() => void catalog.refetch()}
    ListHeaderComponent={<View style={listStyle.header}>
      <Title>Catálogo de dados</Title>
      {identity.data && <Copy>{identity.data.username}</Copy>}
      <Action label="Minhas propostas" secondary onPress={() => router.push('/proposals')} />
      <Action label="Sair da conta" secondary onPress={() => void logout().catch(() => {})} />
      <Field label="Buscar por título" value={input} onChangeText={setInput} returnKeyType="search"
        onSubmitEditing={searchCatalog} maxLength={200} />
      <Action label="Buscar" onPress={searchCatalog} />
      <ErrorNotice error={catalog.error} />
    </View>}
    ListEmptyComponent={catalog.isPending ? <Busy /> : hasError
      ? <Action label="Recarregar catálogo" onPress={() => void catalog.refetch()} />
      : <Copy>{search ? 'Nenhum conjunto corresponde à busca.' : 'Nenhum conjunto está disponível para sua conta.'}</Copy>}
    ListFooterComponent={catalog.hasNextPage
      ? <Action label={catalog.isFetchingNextPage ? 'Carregando…' : 'Carregar mais conjuntos'}
        secondary disabled={catalog.isFetching} onPress={() => void catalog.fetchNextPage()} />
      : null}
    renderItem={({ item }) => <Row title={item.title}
      description={[
        resourceTypeLabel(item.resource_type),
        item.metadata.category,
      ].filter(Boolean).join(' · ')}
      onPress={() => router.push({
        pathname: '/datasets/[id]',
        params: { id: String(item.id), type: item.resource_type },
      })} />}
  />;
}
