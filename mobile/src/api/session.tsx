import { useQueryClient } from '@tanstack/react-query';
import * as SecureStore from 'expo-secure-store';
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { Platform } from 'react-native';

import { ApiError, apiFetch } from './client';
import type { TokenPair } from './types';

const storageKey = 'geonode.refresh.v1';

const tokenStorage = Platform.OS === 'web' ? {
  getItemAsync: async (key: string) => sessionStorage.getItem(key),
  setItemAsync: async (key: string, value: string) => { sessionStorage.setItem(key, value); },
  deleteItemAsync: async (key: string) => { sessionStorage.removeItem(key); },
} : SecureStore;

type Phase = 'restoring' | 'unavailable' | 'anonymous' | 'authenticated';

function createSession(onPhase: (phase: Phase) => void, clearCache: () => void) {
  let access: string | undefined;
  let refresh: string | null = null;
  let generation = 0;
  let renewing: Promise<TokenPair> | undefined;
  let storage = Promise.resolve();

  function save(value: string | null) {
    const operation = storage.then(() => value
      ? tokenStorage.setItemAsync(storageKey, value)
      : tokenStorage.deleteItemAsync(storageKey));
    storage = operation.catch(() => {});
    return operation;
  }

  async function accept(pair: TokenPair, epoch: number) {
    if (epoch !== generation) return;
    await save(pair.refresh);
    if (epoch !== generation) return;
    refresh = pair.refresh;
    access = pair.access;
    onPhase('authenticated');
  }

  function clear() {
    generation++;
    refresh = null;
    access = undefined;
    renewing = undefined;
    clearCache();
    onPhase('anonymous');
    return save(null);
  }

  function renew() {
    if (renewing) return renewing;
    const epoch = generation;
    const token = refresh;
    if (!token) return Promise.reject(new ApiError(401, 'Entre novamente para continuar.'));

    const renewal = apiFetch<TokenPair>('/auth/refresh/', {
      method: 'POST',
      body: JSON.stringify({ refresh: token }),
    }).then(async pair => {
      await accept(pair, epoch);
      return pair;
    }).catch(async (error: unknown) => {
      if (epoch === generation && error instanceof ApiError && [400, 401, 403].includes(error.status)) {
        await clear();
      }
      throw error;
    }).finally(() => {
      if (renewing === renewal) renewing = undefined;
    });

    renewing = renewal;
    return renewal;
  }

  return {
    async restore() {
      const epoch = generation;
      onPhase('restoring');
      try {
        await storage;
        const storedToken = await tokenStorage.getItemAsync(storageKey);
        if (epoch !== generation) return;
        refresh = storedToken;
        if (refresh) await renew();
        else onPhase('anonymous');
      } catch {
        if (epoch === generation) onPhase('unavailable');
      }
    },
    async login(username: string, password: string) {
      const epoch = ++generation;
      const pair = await apiFetch<TokenPair>('/auth/login/', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
      if (epoch === generation) {
        clearCache();
        await accept(pair, epoch);
      }
    },
    async logout() {
      const token = refresh;
      const ongoing = renewing;
      const clearing = clear();
      const rotated = await ongoing?.catch(() => undefined);
      const revoke = rotated?.refresh ?? token;
      await clearing;
      if (revoke) {
        await apiFetch('/auth/logout/', {
          method: 'POST',
          body: JSON.stringify({ refresh: revoke }),
        });
      }
    },
    async request<T>(path: string, options?: RequestInit): Promise<T> {
      const usedAccess = access;
      const epoch = generation;
      if (!usedAccess) throw new ApiError(401, 'Entre novamente para continuar.');
      try {
        return await apiFetch<T>(path, options, usedAccess);
      } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 401 || epoch !== generation || options?.signal?.aborted) {
          throw error;
        }
        if (usedAccess === access) await renew();
        if (!access || epoch !== generation) throw error;
        return apiFetch<T>(path, options, access);
      }
    },
  };
}

const SessionContext = createContext<(ReturnType<typeof createSession> & { phase: Phase }) | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const client = useQueryClient();
  const [phase, setPhase] = useState<Phase>('restoring');
  const session = useMemo(() => createSession(setPhase, () => client.clear()), [client]);

  useEffect(() => { void session.restore(); }, [session]);
  return <SessionContext.Provider value={{ phase, ...session }}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const session = useContext(SessionContext);
  if (!session) throw new Error('SessionProvider ausente.');
  return session;
}
