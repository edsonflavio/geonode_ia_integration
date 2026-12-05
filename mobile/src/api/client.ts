const baseUrl = process.env.EXPO_PUBLIC_API_URL?.replace(/\/+$/, '');

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

function errorMessage(status: number, payload: unknown): string {
  if (status === 401) return 'A sessão expirou ou os dados de acesso estão incorretos.';
  if (status === 403) return 'Você não tem permissão para esta ação.';
  if (status === 404) return 'Recurso indisponível para sua conta.';
  if (status === 503) return 'O serviço está indisponível. Tente novamente em instantes.';
  if (status === 400 && payload && typeof payload === 'object' && 'fields' in payload) {
    const fields = payload.fields;
    if (fields && typeof fields === 'object' && 'category' in fields) {
      return 'Use uma categoria cadastrada no GeoNode.';
    }
  }
  if (payload && typeof payload === 'object' && 'message' in payload && typeof payload.message === 'string') {
    return payload.message;
  }
  return 'A solicitação falhou. Tente novamente.';
}

export async function apiFetch<T>(path: string, options: RequestInit = {}, access?: string): Promise<T> {
  if (!baseUrl) throw new ApiError(0, 'Configure EXPO_PUBLIC_API_URL para conectar ao servidor.');

  const headers = new Headers(options.headers);
  headers.set('Accept', 'application/json');
  if (options.body !== undefined) headers.set('Content-Type', 'application/json');
  if (access) headers.set('Authorization', `Bearer ${access}`);

  let response: Response;
  const controller = new AbortController();
  const cancel = () => controller.abort();
  const timeout = setTimeout(cancel, 45_000);
  options.signal?.addEventListener('abort', cancel, { once: true });
  if (options.signal?.aborted) cancel();
  try {
    response = await fetch(baseUrl + path, { ...options, headers, signal: controller.signal });
    if (response.status === 204) return undefined as T;
    const payload: unknown = await response.json().catch(() => undefined);
    if (!response.ok) throw new ApiError(response.status, errorMessage(response.status, payload));
    if (payload === undefined) throw new ApiError(0, 'O servidor retornou uma resposta inválida.');
    return payload as T;
  } catch (error) {
    if (error instanceof ApiError || options.signal?.aborted) throw error;
    throw new ApiError(0, 'Falha de conexão. Verifique sua rede e tente novamente.');
  } finally {
    clearTimeout(timeout);
    options.signal?.removeEventListener('abort', cancel);
  }
}
