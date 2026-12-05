import type { Proposal } from '../api/types';

const status = {
  pending: 'Aguardando revisão',
  rejected: 'Rejeitada',
  approved: 'Aprovada',
  queued: 'Aguardando publicação',
  applying: 'Publicação em andamento',
  published: 'Publicada',
  failed: 'Falha na publicação',
  uncertain: 'Publicação a confirmar',
  conflict: 'Conflito com os metadados publicados',
};

export function proposalStatus(proposal: Proposal) {
  return status[proposal.publication || proposal.decision];
}

export function formatDate(value: string) {
  return new Date(value).toLocaleString('pt-BR', { dateStyle: 'medium', timeStyle: 'short' });
}
