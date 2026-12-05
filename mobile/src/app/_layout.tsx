import { QueryClient, QueryClientProvider, focusManager } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { useEffect, useState } from 'react';
import { AppState } from 'react-native';

import { ApiError } from '../api/client';
import { SessionProvider, useSession } from '../api/session';
import { Action, Busy, Copy, Page, Title, color } from '../components/ui';

function Navigation() {
  const { phase, restore, logout } = useSession();
  if (phase === 'restoring') return <Page><Busy label="Restaurando sessão" /></Page>;
  if (phase === 'unavailable') {
    return <Page>
      <Title>Sessão indisponível</Title>
      <Copy>Verifique sua conexão para restaurar o acesso.</Copy>
      <Action label="Tentar novamente" onPress={() => void restore()} />
      <Action label="Voltar para o login" secondary onPress={() => void logout().catch(() => {})} />
    </Page>;
  }

  return <Stack screenOptions={{ headerTintColor: color.ink, headerShadowVisible: false }}>
    <Stack.Protected guard={phase === 'authenticated'}>
      <Stack.Screen name="(app)" options={{ headerShown: false }} />
    </Stack.Protected>
    <Stack.Protected guard={phase === 'anonymous'}>
      <Stack.Screen name="login" options={{ headerShown: false }} />
    </Stack.Protected>
  </Stack>;
}

export default function RootLayout() {
  const [client] = useState(() => new QueryClient({
    defaultOptions: {
      queries: { retry: (count, error) => count < 1 && (!(error instanceof ApiError) || error.status === 0 || error.status >= 500) },
    },
  }));
  useEffect(() => {
    const subscription = AppState.addEventListener('change', state => focusManager.setFocused(state === 'active'));
    return () => subscription.remove();
  }, []);

  return <QueryClientProvider client={client}><SessionProvider><Navigation /></SessionProvider></QueryClientProvider>;
}
