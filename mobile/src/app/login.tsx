import { useState } from 'react';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useSession } from '../api/session';
import { Action, ErrorNotice, Field, Page, Title, color } from '../components/ui';

export default function LoginScreen() {
  const { login } = useSession();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  async function submit() {
    if (busy || !username.trim() || !password) return;
    setBusy(true);
    setError(null);
    try {
      await login(username.trim(), password);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return <SafeAreaView style={{ flex: 1, backgroundColor: color.ground }}>
    <Page>
      <Title>Cliente GeoNode</Title>
      <Field label="Usuário" value={username} onChangeText={setUsername}
        autoCapitalize="none" autoCorrect={false} autoComplete="username" />
      <Field label="Senha" value={password} onChangeText={setPassword}
        secureTextEntry autoComplete="current-password" returnKeyType="go" onSubmitEditing={() => void submit()} />
      <ErrorNotice error={error} />
      <Action label={busy ? 'Entrando…' : 'Entrar'} disabled={busy || !username.trim() || !password}
        onPress={() => void submit()} />
    </Page>
  </SafeAreaView>;
}
