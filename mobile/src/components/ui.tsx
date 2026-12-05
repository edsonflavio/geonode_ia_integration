import type { ReactNode } from 'react';
import {
  ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, View,
  type TextInputProps,
} from 'react-native';

export const color = {
  ground: '#EEF4F2',
  paper: '#FFFFFF',
  ink: '#152F39',
  secondary: '#425C64',
  edge: '#B9CCC8',
  action: '#005C59',
  danger: '#952C35',
};

export function Page({ children }: { children: ReactNode }) {
  return <ScrollView style={styles.page} contentContainerStyle={styles.pageContent}
    keyboardShouldPersistTaps="handled">{children}</ScrollView>;
}

export function Title({ children }: { children: ReactNode }) {
  return <Text accessibilityRole="header" style={styles.title}>{children}</Text>;
}

export function Heading({ children }: { children: ReactNode }) {
  return <Text accessibilityRole="header" style={styles.heading}>{children}</Text>;
}

export function Copy({ children }: { children: ReactNode }) {
  return <Text style={styles.copy}>{children}</Text>;
}

export function Section({ children }: { children: ReactNode }) {
  return <View style={styles.section}>{children}</View>;
}

export function ErrorNotice({ error }: { error: unknown }) {
  if (!error) return null;
  return <Text accessibilityRole="alert" accessibilityLiveRegion="polite" style={styles.error}>
    {error instanceof Error ? error.message : 'Algo falhou. Tente novamente.'}
  </Text>;
}

export function Busy({ label = 'Carregando' }: { label?: string }) {
  return <View style={styles.busy}><ActivityIndicator color={color.action} accessibilityLabel={label} /></View>;
}

export function Action({ label, onPress, disabled = false, secondary = false }: {
  label: string;
  onPress: () => void;
  disabled?: boolean;
  secondary?: boolean;
}) {
  return <Pressable accessibilityRole="button" accessibilityState={{ disabled }}
    onPress={onPress} disabled={disabled}
    style={({ pressed }) => [styles.button, secondary && styles.secondaryButton,
      (pressed || disabled) && styles.dimmedButton]}>
    <Text style={[styles.buttonLabel, secondary && styles.secondaryLabel]}>{label}</Text>
  </Pressable>;
}

export function Field({ label, ...props }: TextInputProps & { label: string }) {
  return <View style={styles.field}>
    <Text style={styles.fieldLabel}>{label}</Text>
    <TextInput accessibilityLabel={label} placeholderTextColor={color.secondary}
      style={[styles.input, props.multiline && styles.multiline]} {...props} />
  </View>;
}

export function Row({ title, description, onPress }: {
  title: string;
  description?: string;
  onPress: () => void;
}) {
  return <Pressable accessibilityRole="button" onPress={onPress}
    style={({ pressed }) => [styles.row, pressed && styles.dimmedButton]}>
    <Text style={styles.rowTitle}>{title}</Text>
    {description ? <Copy>{description}</Copy> : null}
  </Pressable>;
}

export const listStyle = StyleSheet.create({
  surface: { backgroundColor: color.ground, flex: 1 },
  content: { paddingTop: 12, paddingHorizontal: 20, paddingBottom: 32, gap: 10 },
  header: { gap: 12, marginBottom: 12 },
});

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: color.ground },
  pageContent: { paddingHorizontal: 20, paddingTop: 16, paddingBottom: 36, gap: 16 },
  title: { color: color.ink, fontSize: 32, fontWeight: '700', letterSpacing: -0.7 },
  heading: { color: color.ink, fontSize: 19, fontWeight: '700' },
  copy: { color: color.secondary, fontSize: 16, lineHeight: 24 },
  section: { backgroundColor: color.paper, borderLeftWidth: 3, borderColor: color.edge, padding: 14, gap: 8 },
  error: { color: color.danger, fontWeight: '600', fontSize: 16 },
  busy: { paddingVertical: 24, alignItems: 'center' },
  button: { minHeight: 48, justifyContent: 'center', alignItems: 'center', paddingHorizontal: 16,
    paddingVertical: 10, backgroundColor: color.action, borderRadius: 6 },
  secondaryButton: { backgroundColor: color.paper, borderColor: color.edge, borderWidth: 1 },
  dimmedButton: { opacity: 0.65 },
  buttonLabel: { color: color.paper, fontWeight: '700', fontSize: 16, textAlign: 'center' },
  secondaryLabel: { color: color.action },
  field: { gap: 6 },
  fieldLabel: { color: color.ink, fontSize: 16, fontWeight: '600' },
  input: { backgroundColor: color.paper, borderWidth: 1, borderColor: color.edge, borderRadius: 6,
    minHeight: 48, paddingHorizontal: 12, paddingVertical: 10, fontSize: 16, color: color.ink },
  multiline: { minHeight: 116, textAlignVertical: 'top' },
  row: { backgroundColor: color.paper, padding: 14, borderBottomWidth: 1, borderColor: color.edge, gap: 5 },
  rowTitle: { fontSize: 17, fontWeight: '700', color: color.ink },
});
