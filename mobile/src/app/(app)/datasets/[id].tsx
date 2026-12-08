import { useLocalSearchParams, useRouter } from 'expo-router';

import { Action, Busy, Copy, ErrorNotice, Page, Title } from '../../../components/ui';
import { useDataset } from '../../../features/catalog';
import { MetadataCard } from '../../../features/metadata';

export default function DatasetScreen() {
  const { id, type } = useLocalSearchParams<{ id: string; type?: string }>();
  const router = useRouter();
  const resourceType = type === 'document' || type === 'raster' ? type : 'dataset';
  const dataset = useDataset(id ?? '', resourceType);

  if (type && type !== 'dataset' && type !== 'document' && type !== 'raster') {
    return <Page><Copy>Tipo de recurso inválido.</Copy></Page>;
  }
  if (!id || !/^\d+$/.test(id)) return <Page><Copy>Recurso GeoNode inválido.</Copy></Page>;
  if (dataset.isPending) return <Page><Busy /></Page>;
  if (dataset.isError) return <Page>
    <ErrorNotice error={dataset.error} />
    <Action label="Recarregar conjunto" onPress={() => void dataset.refetch()} />
  </Page>;

  return <Page>
    <Title>{dataset.data.title}</Title>
    <MetadataCard title="Metadados publicados" metadata={dataset.data.metadata} />
    {dataset.data.actions?.edit && <Action label="Criar proposta"
      onPress={() => router.push({
        pathname: '/datasets/edit',
        params: { id, type: dataset.data.resource_type },
      })} />}
  </Page>;
}
