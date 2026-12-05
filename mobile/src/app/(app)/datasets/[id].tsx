import { useLocalSearchParams, useRouter } from 'expo-router';

import { Action, Busy, Copy, ErrorNotice, Page, Title } from '../../../components/ui';
import { useDataset } from '../../../features/catalog';
import { MetadataCard } from '../../../features/metadata';

export default function DatasetScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const dataset = useDataset(id ?? '');

  if (!id || !/^\d+$/.test(id)) return <Page><Copy>Conjunto de dados inválido.</Copy></Page>;
  if (dataset.isPending) return <Page><Busy /></Page>;
  if (dataset.isError) return <Page>
    <ErrorNotice error={dataset.error} />
    <Action label="Recarregar conjunto" onPress={() => void dataset.refetch()} />
  </Page>;

  return <Page>
    <Title>{dataset.data.title}</Title>
    <MetadataCard title="Metadados publicados" metadata={dataset.data.metadata} />
    {dataset.data.actions?.edit && <Action label="Criar proposta"
      onPress={() => router.push({ pathname: '/datasets/edit', params: { id } })} />}
  </Page>;
}
