import type { Metadata } from '../api/types';
import { Copy, Heading, Section } from '../components/ui';

export function MetadataCard({ title, metadata }: { title: string; metadata: Metadata }) {
  return <Section>
    <Heading>{title}</Heading>
    <Copy>{metadata.abstract || 'Resumo indisponível'}</Copy>
    <Copy>Palavras-chave: {metadata.keywords.join(', ') || 'nenhuma'}</Copy>
    <Copy>Categoria: {metadata.category ?? 'sem categoria'}</Copy>
  </Section>;
}
