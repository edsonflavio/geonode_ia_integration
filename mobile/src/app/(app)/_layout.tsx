import { Stack } from 'expo-router';

import { color } from '../../components/ui';

export default function AppLayout() {
  return <Stack screenOptions={{ headerTintColor: color.ink, headerShadowVisible: false, headerBackTitle: 'Voltar' }}>
    <Stack.Screen name="index" options={{ title: 'GeoNode' }} />
    <Stack.Screen name="datasets/[id]" options={{ title: 'Conjunto de dados' }} />
    <Stack.Screen name="datasets/edit" options={{ title: 'Nova proposta' }} />
    <Stack.Screen name="proposals/index" options={{ title: 'Minhas propostas' }} />
    <Stack.Screen name="proposals/[id]" options={{ title: 'Detalhe da proposta' }} />
  </Stack>;
}
