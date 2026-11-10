import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  TextInput,
  ActivityIndicator,
  ScrollView,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import { useSimpleNavigation } from '../src/lib/navigation';
import Logo from '../src/components/Logo';
import DatabaseSingleton from '../src/lib/database';
import { hashPassword, normalizeEmail, isValidEmail, MIN_PASSWORD } from '../src/lib/password';
import { verifyAnswer, verifyRecoveryCode } from '../src/lib/recovery';
import { accents, bandColor, theme, cardShadow } from '../src/lib/theme';

type Step =
  | 'email'
  | 'choose'
  | 'answer'
  | 'code'
  | 'newPassword'
  | 'unavailable'
  | 'done';

interface RecoveryInfo {
  id: number;
  name: string;
  securityQuestion: string | null;
  answerSalt: string | null;
  answerHash: string | null;
  codeSalt: string | null;
  codeHash: string | null;
}

/**
 * Esqueci minha senha — 100% local. Sem servidor não existe "te enviamos um
 * link": a prova de que é você é a pergunta de segurança ou o código de
 * recuperação mostrado uma vez no cadastro. Conta que não configurou
 * nenhum dos dois não tem como recuperar, e é a resposta honesta.
 */
export default function RecuperarSenhaScreen() {
  const navigation = useSimpleNavigation();
  const [step, setStep] = useState<Step>('email');
  const [email, setEmail] = useState('');
  const [info, setInfo] = useState<RecoveryInfo | null>(null);
  const [answer, setAnswer] = useState('');
  const [code, setCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const resetError = (): void => setError(null);

  const handleFindAccount = async (): Promise<void> => {
    if (busy) return;
    const mail = normalizeEmail(email);
    if (!isValidEmail(mail)) {
      setError('Confira o e-mail — parece estar incompleto.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const db = await DatabaseSingleton.getInstance();
      const found = await db.getRecoveryInfoByEmail(mail);
      if (!found) {
        setError('Não achei esse e-mail. Quer criar uma conta?');
        return;
      }
      setInfo(found);
      const canQuestion = !!found.securityQuestion && !!found.answerSalt && !!found.answerHash;
      const canCode = !!found.codeSalt && !!found.codeHash;
      if (canQuestion && canCode) setStep('choose');
      else if (canQuestion) setStep('answer');
      else if (canCode) setStep('code');
      else setStep('unavailable');
    } catch {
      setError('Não consegui consultar a conta. Tente de novo.');
    } finally {
      setBusy(false);
    }
  };

  const handleCheckAnswer = async (): Promise<void> => {
    if (busy || !info?.answerSalt || !info.answerHash) return;
    if (answer.trim().length === 0) {
      setError('Digite a resposta da pergunta.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const ok = await verifyAnswer(answer, info.answerSalt, info.answerHash);
      if (!ok) {
        setError('Resposta não confere. Tente de novo — maiúsculas não importam.');
        return;
      }
      setStep('newPassword');
    } catch {
      setError('Não consegui conferir a resposta. Tente de novo.');
    } finally {
      setBusy(false);
    }
  };

  const handleCheckCode = async (): Promise<void> => {
    if (busy || !info?.codeSalt || !info.codeHash) return;
    if (code.replace(/[^a-zA-Z0-9]/g, '').length === 0) {
      setError('Digite o código de recuperação.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const ok = await verifyRecoveryCode(code, info.codeSalt, info.codeHash);
      if (!ok) {
        setError('Código não confere. Confira o que você anotou (XXXX-XXXX-XXXX).');
        return;
      }
      setStep('newPassword');
    } catch {
      setError('Não consegui conferir o código. Tente de novo.');
    } finally {
      setBusy(false);
    }
  };

  const handleResetPassword = async (): Promise<void> => {
    if (busy || !info) return;
    if (newPassword.length < MIN_PASSWORD) {
      setError(`A senha precisa de pelo menos ${MIN_PASSWORD} caracteres.`);
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('As senhas não coincidem. Confira os dois campos.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const { salt, hash } = await hashPassword(newPassword);
      const db = await DatabaseSingleton.getInstance();
      await db.updateUserPassword(info.id, salt, hash);
      setStep('done');
    } catch {
      setError('Não consegui trocar a senha. Tente de novo.');
    } finally {
      setBusy(false);
    }
  };

  const goBack = (): void => navigation.goBack();

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: bandColor(accents.perfil) }]} edges={['top']}>
      <StatusBar style="light" />
      <LinearGradient
        colors={accents.perfil.band}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={styles.band}
      >
        <Logo layout="stack" slogan tone="band" />
      </LinearGradient>

      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <View style={styles.card}>
          <TouchableOpacity style={styles.backRow} onPress={goBack} accessibilityRole="button" accessibilityLabel="Voltar para entrar">
            <Ionicons name="arrow-back" size={18} color={theme.colors.textSecondary} />
            <Text style={styles.backText}>Voltar</Text>
          </TouchableOpacity>

          <Text style={styles.cardTitle}>Esqueci minha senha</Text>

          {step === 'email' && (
            <>
              <Text style={styles.cardSub}>
                Sem e-mail de recuperação aqui: seus dados nunca saem do aparelho.
                A prova de que é você é a sua pergunta de segurança ou o código.
              </Text>
              <Text style={styles.label}>E-mail da conta</Text>
              <TextInput
                style={styles.input}
                value={email}
                onChangeText={text => { setEmail(text); resetError(); }}
                placeholder="voce@exemplo.com"
                placeholderTextColor={theme.colors.textMuted}
                keyboardType="email-address"
                autoCapitalize="none"
                autoCorrect={false}
                autoFocus
                returnKeyType="go"
                onSubmitEditing={handleFindAccount}
                accessibilityLabel="E-mail da sua conta"
              />
              {error && <ErrorBox error={error} />}
              <PrimaryButton label="Procurar conta" busy={busy} onPress={handleFindAccount} />
            </>
          )}

          {step === 'choose' && info && (
            <>
              <Text style={styles.cardSub}>
                Essa conta tem dois jeitos de provar que é você. Escolha um.
              </Text>
              <TouchableOpacity style={styles.optionCard} onPress={() => { setError(null); setStep('answer'); }} accessibilityRole="button">
                <Ionicons name="help-circle-outline" size={22} color={accents.perfil.base} />
                <View style={styles.optionTextCol}>
                  <Text style={styles.optionTitle}>Responder minha pergunta</Text>
                  <Text style={styles.optionSub}>{info.securityQuestion}</Text>
                </View>
              </TouchableOpacity>
              <TouchableOpacity style={styles.optionCard} onPress={() => { setError(null); setStep('code'); }} accessibilityRole="button">
                <Ionicons name="key-outline" size={22} color={accents.perfil.base} />
                <View style={styles.optionTextCol}>
                  <Text style={styles.optionTitle}>Usar meu código de recuperação</Text>
                  <Text style={styles.optionSub}>O código XXXX-XXXX-XXXX que você anotou.</Text>
                </View>
              </TouchableOpacity>
            </>
          )}

          {step === 'answer' && info && (
            <>
              <Text style={styles.cardSub}>Maiúsculas e minúsculas não importam — só a palavra.</Text>
              <Text style={styles.label}>Sua pergunta</Text>
              <Text style={styles.question}>{info.securityQuestion}</Text>
              <Text style={styles.label}>Sua resposta</Text>
              <TextInput
                style={styles.input}
                value={answer}
                onChangeText={text => { setAnswer(text); resetError(); }}
                placeholder="Digite sua resposta"
                placeholderTextColor={theme.colors.textMuted}
                autoCapitalize="words"
                autoFocus
                returnKeyType="go"
                onSubmitEditing={handleCheckAnswer}
                accessibilityLabel="Sua resposta de segurança"
              />
              {error && <ErrorBox error={error} />}
              <PrimaryButton label="Conferir resposta" busy={busy} onPress={handleCheckAnswer} />
            </>
          )}

          {step === 'code' && (
            <>
              <Text style={styles.cardSub}>Digite o código de recuperação que você anotou no cadastro.</Text>
              <Text style={styles.label}>Código de recuperação</Text>
              <TextInput
                style={styles.input}
                value={code}
                onChangeText={text => { setCode(text); resetError(); }}
                placeholder="XXXX-XXXX-XXXX"
                placeholderTextColor={theme.colors.textMuted}
                autoCapitalize="characters"
                autoCorrect={false}
                autoFocus
                returnKeyType="go"
                onSubmitEditing={handleCheckCode}
                accessibilityLabel="Seu código de recuperação"
              />
              {error && <ErrorBox error={error} />}
              <PrimaryButton label="Conferir código" busy={busy} onPress={handleCheckCode} />
            </>
          )}

          {step === 'newPassword' && (
            <>
              <Text style={styles.cardSub}>Pronto, conferido. Agora crie a senha nova.</Text>
              <Text style={styles.label}>Senha nova</Text>
              <View style={styles.passwordRow}>
                <TextInput
                  style={styles.passwordInput}
                  value={newPassword}
                  onChangeText={text => { setNewPassword(text); resetError(); }}
                  placeholder={`Mínimo ${MIN_PASSWORD} caracteres`}
                  placeholderTextColor={theme.colors.textMuted}
                  secureTextEntry={!showPassword}
                  autoCapitalize="none"
                  autoCorrect={false}
                  autoFocus
                  returnKeyType="next"
                  accessibilityLabel="Sua senha nova"
                />
                <TouchableOpacity
                  style={styles.eye}
                  onPress={() => setShowPassword(v => !v)}
                  accessibilityLabel={showPassword ? 'Esconder senhas' : 'Mostrar senhas'}
                >
                  <Ionicons
                    name={showPassword ? 'eye-off-outline' : 'eye-outline'}
                    size={22}
                    color={theme.colors.textSecondary}
                  />
                </TouchableOpacity>
              </View>
              <Text style={styles.label}>Repetir senha nova</Text>
              <TextInput
                style={styles.input}
                value={confirmPassword}
                onChangeText={text => { setConfirmPassword(text); resetError(); }}
                placeholder="Digite a senha de novo"
                placeholderTextColor={theme.colors.textMuted}
                secureTextEntry={!showPassword}
                autoCapitalize="none"
                autoCorrect={false}
                returnKeyType="done"
                onSubmitEditing={handleResetPassword}
                accessibilityLabel="Repita a senha nova"
              />
              {error && <ErrorBox error={error} />}
              <PrimaryButton label="Trocar senha" busy={busy} onPress={handleResetPassword} />
            </>
          )}

          {step === 'unavailable' && (
            <>
              <View style={styles.noticeBox}>
                <Ionicons name="information-circle-outline" size={22} color={theme.colors.warning} />
                <View style={styles.optionTextCol}>
                  <Text style={styles.noticeTitle}>Essa conta não tem recuperação configurada</Text>
                  <Text style={styles.noticeText}>
                    Não há pergunta de segurança nem código de recuperação cadastrados —
                    sem isso não dá para provar que é você, e o app não libera a troca.
                    Se você tem acesso ao aparelho de outra forma, entre em contato com
                    quem te ajudou a configurar o app.
                  </Text>
                </View>
              </View>
              <PrimaryButton label="Voltar para entrar" busy={false} onPress={goBack} />
            </>
          )}

          {step === 'done' && (
            <>
              <View style={styles.doneBox}>
                <Ionicons name="checkmark-circle-outline" size={40} color={theme.colors.success} />
                <Text style={styles.doneTitle}>Senha trocada</Text>
                <Text style={styles.doneText}>Use a senha nova para entrar.</Text>
              </View>
              <PrimaryButton label="Entrar com a senha nova" busy={false} onPress={goBack} />
            </>
          )}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

function ErrorBox({ error }: { error: string }) {
  return (
    <View style={styles.errorBox} accessibilityLiveRegion="polite" accessibilityRole="alert">
      <Ionicons name="alert-circle-outline" size={18} color={theme.colors.danger} />
      <Text style={styles.errorText}>{error}</Text>
    </View>
  );
}

function PrimaryButton({
  label,
  busy,
  onPress,
}: {
  label: string;
  busy: boolean;
  onPress: () => void;
}) {
  return (
    <TouchableOpacity
      style={[styles.cta, busy && styles.ctaBusy]}
      onPress={onPress}
      disabled={busy}
      accessibilityRole="button"
    >
      {busy ? (
        <ActivityIndicator size="small" color={theme.colors.onPrimary} />
      ) : (
        <>
          <Text style={styles.ctaText}>{label}</Text>
          <Ionicons name="arrow-forward" size={18} color={theme.colors.onPrimary} />
        </>
      )}
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  band: {
    alignItems: 'center',
    paddingHorizontal: theme.spacing.xl,
    paddingTop: theme.spacing.xl,
    paddingBottom: theme.spacing.xl,
  },
  content: {
    flexGrow: 1,
    justifyContent: 'center',
    backgroundColor: theme.colors.bg,
    padding: theme.spacing.xl,
    gap: 28,
  },
  card: {
    backgroundColor: theme.colors.surface,
    borderRadius: theme.radius.lg,
    padding: theme.spacing.lg,
    ...cardShadow(),
  },
  backRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    minHeight: 36,
    alignSelf: 'flex-start',
    marginBottom: 8,
  },
  backText: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
    fontWeight: '600',
  },
  cardTitle: {
    fontSize: theme.type.title,
    fontWeight: '800',
    color: theme.colors.text,
  },
  cardSub: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
    marginTop: 4,
    marginBottom: 16,
    lineHeight: 20,
  },
  label: {
    fontSize: theme.type.caption,
    fontWeight: '700',
    color: theme.colors.textMuted,
    textTransform: 'uppercase',
    letterSpacing: 0.8,
    marginBottom: 6,
  },
  question: {
    fontSize: theme.type.body,
    fontWeight: '700',
    color: theme.colors.text,
    lineHeight: 24,
    marginBottom: 12,
  },
  input: {
    backgroundColor: theme.colors.bg,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    borderColor: theme.colors.border,
    padding: 14,
    fontSize: theme.type.body,
    color: theme.colors.text,
    minHeight: 52,
    marginBottom: 12,
  },
  passwordRow: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: theme.colors.bg,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    borderColor: theme.colors.border,
    marginBottom: 12,
  },
  passwordInput: {
    flex: 1,
    padding: 14,
    fontSize: theme.type.body,
    color: theme.colors.text,
    minHeight: 52,
  },
  eye: {
    minWidth: 48,
    minHeight: 48,
    alignItems: 'center',
    justifyContent: 'center',
  },
  optionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    backgroundColor: theme.colors.bg,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    borderColor: theme.colors.border,
    padding: 14,
    marginBottom: 12,
    minHeight: 64,
  },
  optionTextCol: {
    flex: 1,
    gap: 2,
  },
  optionTitle: {
    fontSize: theme.type.callout,
    fontWeight: '700',
    color: theme.colors.text,
  },
  optionSub: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
    lineHeight: 19,
  },
  noticeBox: {
    flexDirection: 'row',
    gap: 12,
    backgroundColor: theme.colors.warningSoft,
    borderRadius: theme.radius.md,
    padding: 14,
    marginBottom: 16,
  },
  noticeTitle: {
    fontSize: theme.type.callout,
    fontWeight: '700',
    color: theme.colors.text,
    marginBottom: 4,
  },
  noticeText: {
    fontSize: theme.type.footnote,
    color: theme.colors.textBody,
    lineHeight: 20,
  },
  errorBox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: theme.colors.dangerSoft,
    borderRadius: theme.radius.md,
    padding: 12,
    marginBottom: 12,
  },
  errorText: {
    flex: 1,
    fontSize: theme.type.footnote,
    color: theme.colors.dangerText,
    lineHeight: 20,
  },
  cta: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    minHeight: 54,
    borderRadius: theme.radius.md,
    backgroundColor: theme.colors.primary,
  },
  ctaBusy: {
    opacity: 0.7,
  },
  ctaText: {
    color: theme.colors.onPrimary,
    fontSize: theme.type.callout,
    fontWeight: '700',
  },
  doneBox: {
    alignItems: 'center',
    gap: 8,
    paddingVertical: 16,
    marginBottom: 16,
  },
  doneTitle: {
    fontSize: theme.type.title,
    fontWeight: '800',
    color: theme.colors.text,
  },
  doneText: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
  },
});
