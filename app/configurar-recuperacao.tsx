import React, { useEffect, useState } from 'react';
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
import Logo from '../src/components/Logo';
import DatabaseSingleton from '../src/lib/database';
import { getSessionUser } from '../src/lib/session';
import {
  SECURITY_QUESTIONS,
  generateRecoveryCode,
  hashAnswer,
  hashRecoveryCode,
  normalizeAnswer,
} from '../src/lib/recovery';
import { accents, bandColor, theme, cardShadow } from '../src/lib/theme';

type Step = 'loading' | 'question' | 'code' | 'error';

/**
 * Bloqueio pós-login: enquanto a conta não tiver pergunta de segurança e
 * código de recuperação, as abas não abrem. Sem rede de segurança contra
 * "esqueci a senha", o aparelho viraria um cofre sem chave — e foi o próprio
 * dono que pediu que ninguém ficasse descoberto.
 *
 * Se a pergunta já existe mas o código não, abre direto na geração do código
 * (não faz sentido reaprender a pergunta que a pessoa acabou de definir).
 */
export default function ConfigurarRecuperacao({ onDone }: { onDone: () => void }) {
  const [step, setStep] = useState<Step>('loading');
  const [question, setQuestion] = useState<string>(SECURITY_QUESTIONS[0]);
  const [answer, setAnswer] = useState('');
  const [confirmAnswer, setConfirmAnswer] = useState('');
  const [showAnswer, setShowAnswer] = useState(false);
  const [plainCode, setPlainCode] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const userId = getSessionUser();
        if (userId === null) {
          onDone();
          return;
        }
        const db = await DatabaseSingleton.getInstance();
        const status = await db.getRecoveryStatus(userId);
        if (!alive) return;
        // Quem já tem pergunta pula direto para a geração do código.
        setStep(status.hasQuestion ? 'code' : 'question');
      } catch (e) {
        console.error('Erro ao checar recuperação:', e);
        if (alive) setStep('error');
      }
    })();
    return () => {
      alive = false;
    };
    // onDone estável por montagem: roda uma vez só.
  }, []);

  // Ao entrar na etapa de código, gera e guarda o hash. O texto claro só
  // existe nesta tela, na memória, até a pessoa dizer que anotou.
  useEffect(() => {
    if (step !== 'code' || plainCode !== null) return;
    let alive = true;
    (async () => {
      try {
        const userId = getSessionUser();
        if (userId === null) return;
        const code = await generateRecoveryCode();
        const { salt, hash } = await hashRecoveryCode(code);
        const db = await DatabaseSingleton.getInstance();
        await db.setRecoveryCode(userId, salt, hash);
        if (alive) setPlainCode(code);
      } catch (e) {
        console.error('Erro ao gerar código de recuperação:', e);
        if (alive) {
          setError('Não consegui gerar o código. Tente de novo.');
          setStep('error');
        }
      }
    })();
    return () => {
      alive = false;
    };
  }, [step, plainCode]);

  const handleCreateQuestion = async (): Promise<void> => {
    if (busy) return;
    if (normalizeAnswer(answer).length < 2) {
      setError('A resposta precisa de pelo menos 2 letras.');
      return;
    }
    if (normalizeAnswer(answer) !== normalizeAnswer(confirmAnswer)) {
      setError('As respostas não coincidem. Confira os dois campos.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const userId = getSessionUser();
      if (userId === null) {
        onDone();
        return;
      }
      const { salt, hash } = await hashAnswer(answer);
      const db = await DatabaseSingleton.getInstance();
      await db.setSecurityQuestion(userId, question, salt, hash);
      setStep('code');
    } catch {
      setError('Não consegui salvar sua pergunta. Tente de novo.');
    } finally {
      setBusy(false);
    }
  };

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
          <Text style={styles.cardTitle}>Antes de começar</Text>
          <Text style={styles.cardSub}>
            30 segundos e sua senha nunca mais fica presa: criamos sua rede de
            segurança. Seus dados continuam só neste aparelho.
          </Text>

          {step === 'loading' && (
            <View style={styles.loadingBox}>
              <ActivityIndicator size="large" color={accents.perfil.base} />
            </View>
          )}

          {step === 'error' && (
            <View style={styles.errorBox} accessibilityLiveRegion="polite" accessibilityRole="alert">
              <Ionicons name="alert-circle-outline" size={18} color={theme.colors.danger} />
              <Text style={styles.errorText}>{error ?? 'Algo deu errado. Tente de novo.'}</Text>
            </View>
          )}

          {step === 'question' && (
            <>
              <Text style={styles.label}>1. Sua pergunta</Text>
              <View style={styles.questionList}>
                {SECURITY_QUESTIONS.map(q => {
                  const selected = q === question;
                  return (
                    <TouchableOpacity
                      key={q}
                      style={[styles.questionRow, selected && styles.questionRowSelected]}
                      onPress={() => setQuestion(q)}
                      accessibilityRole="button"
                      accessibilityState={{ selected }}
                    >
                      <Ionicons
                        name={selected ? 'checkmark-circle' : 'ellipse-outline'}
                        size={20}
                        color={selected ? accents.perfil.base : theme.colors.textMuted}
                      />
                      <Text style={[styles.questionText, selected && styles.questionTextSelected]}>
                        {q}
                      </Text>
                    </TouchableOpacity>
                  );
                })}
              </View>

              <Text style={styles.label}>Resposta</Text>
              <View style={styles.passwordRow}>
                <TextInput
                  style={styles.passwordInput}
                  value={answer}
                  onChangeText={text => { setAnswer(text); setError(null); }}
                  placeholder="Sua resposta — maiúsculas não importam"
                  placeholderTextColor={theme.colors.textMuted}
                  secureTextEntry={!showAnswer}
                  autoCapitalize="words"
                  autoCorrect={false}
                  accessibilityLabel="Sua resposta"
                />
                <TouchableOpacity
                  style={styles.eye}
                  onPress={() => setShowAnswer(v => !v)}
                  accessibilityLabel={showAnswer ? 'Esconder resposta' : 'Mostrar resposta'}
                >
                  <Ionicons
                    name={showAnswer ? 'eye-off-outline' : 'eye-outline'}
                    size={22}
                    color={theme.colors.textSecondary}
                  />
                </TouchableOpacity>
              </View>

              <Text style={styles.label}>Repetir resposta</Text>
              <TextInput
                style={styles.input}
                value={confirmAnswer}
                onChangeText={text => { setConfirmAnswer(text); setError(null); }}
                placeholder="Digite a resposta de novo"
                placeholderTextColor={theme.colors.textMuted}
                secureTextEntry={!showAnswer}
                autoCapitalize="words"
                autoCorrect={false}
                returnKeyType="done"
                onSubmitEditing={handleCreateQuestion}
                accessibilityLabel="Repita sua resposta"
              />

              {error && (
                <View style={styles.errorBox} accessibilityLiveRegion="polite" accessibilityRole="alert">
                  <Ionicons name="alert-circle-outline" size={18} color={theme.colors.danger} />
                  <Text style={styles.errorText}>{error}</Text>
                </View>
              )}

              <TouchableOpacity
                style={[styles.cta, busy && styles.ctaBusy]}
                onPress={handleCreateQuestion}
                disabled={busy}
                accessibilityRole="button"
              >
                {busy ? (
                  <ActivityIndicator size="small" color={theme.colors.onPrimary} />
                ) : (
                  <>
                    <Text style={styles.ctaText}>Criar pergunta</Text>
                    <Ionicons name="arrow-forward" size={18} color={theme.colors.onPrimary} />
                  </>
                )}
              </TouchableOpacity>
            </>
          )}

          {step === 'code' && (
            <>
              <Text style={styles.label}>2. Seu código de recuperação</Text>
              <Text style={styles.codeHelp}>
                Este código troca sua senha se você esquecer — e só aparece agora.
                Anote num lugar seguro ou tire um print.
              </Text>
              <View style={styles.codeBox}>
                {plainCode ? (
                  <Text style={styles.codeText} accessibilityLabel={`Código de recuperação: ${plainCode}`}>
                    {plainCode}
                  </Text>
                ) : (
                  <ActivityIndicator size="small" color={theme.colors.textSecondary} />
                )}
              </View>
              <TouchableOpacity
                style={[styles.cta, !plainCode && styles.ctaBusy]}
                onPress={onDone}
                disabled={!plainCode}
                accessibilityRole="button"
              >
                <Text style={styles.ctaText}>Já anotei — entrar no app</Text>
                <Ionicons name="arrow-forward" size={18} color={theme.colors.onPrimary} />
              </TouchableOpacity>
            </>
          )}
        </View>
      </ScrollView>
    </SafeAreaView>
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
    padding: theme.spacing.lg,
    paddingBottom: theme.spacing.xl,
  },
  card: {
    backgroundColor: theme.colors.surface,
    borderRadius: theme.radius.lg,
    padding: theme.spacing.lg,
    ...cardShadow(),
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
  loadingBox: {
    paddingVertical: 32,
    alignItems: 'center',
  },
  label: {
    fontSize: theme.type.caption,
    fontWeight: '700',
    color: theme.colors.textMuted,
    textTransform: 'uppercase',
    letterSpacing: 0.8,
    marginBottom: 8,
  },
  questionList: {
    gap: 8,
    marginBottom: 16,
  },
  questionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    borderWidth: 1,
    borderColor: theme.colors.border,
    borderRadius: theme.radius.md,
    padding: 12,
    backgroundColor: theme.colors.bg,
    minHeight: 48,
  },
  questionRowSelected: {
    borderColor: accents.perfil.base,
    backgroundColor: accents.perfil.soft,
  },
  questionText: {
    flex: 1,
    fontSize: theme.type.footnote,
    color: theme.colors.textBody,
    lineHeight: 19,
  },
  questionTextSelected: {
    color: theme.colors.text,
    fontWeight: '700',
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
  codeHelp: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
    lineHeight: 20,
    marginBottom: 12,
  },
  codeBox: {
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: theme.colors.bg,
    borderWidth: 1,
    borderColor: accents.perfil.base,
    borderRadius: theme.radius.md,
    paddingVertical: 20,
    paddingHorizontal: 12,
    marginBottom: 16,
    minHeight: 64,
  },
  codeText: {
    fontSize: 26,
    fontWeight: '800',
    color: theme.colors.text,
    letterSpacing: 3,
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
});
