import React, { useCallback, useState } from 'react';
import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  TouchableOpacity,
  TextInput,
  ActivityIndicator,
  Image,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import * as ImagePicker from 'expo-image-picker';
import ScreenShell from '../../../src/components/ScreenShell';
import DatabaseSingleton from '../../../src/lib/database';
import { setSessionUser, getSessionUser } from '../../../src/lib/session';
import { clearProfile, refreshProfile, useProfile } from '../../../src/lib/profile';
import {
  hashPassword,
  verifyPassword,
  normalizeEmail,
  isValidEmail,
  MIN_PASSWORD,
} from '../../../src/lib/password';
import {
  SECURITY_QUESTIONS,
  generateRecoveryCode,
  hashAnswer,
  hashRecoveryCode,
  normalizeAnswer,
} from '../../../src/lib/recovery';
import { notify } from '../../../src/lib/notify';
import { accents, cardShadow, theme } from '../../../src/lib/theme';

const PERFIL = accents.perfil;
const CONFIRM_PHRASE = 'EXCLUIR';

/** Lê a imagem escolhida como data URI, com ou sem base64 do picker. */
async function readAssetAsDataUri(asset: ImagePicker.ImagePickerAsset): Promise<string> {
  if (asset.base64) {
    return `data:${asset.mimeType ?? 'image/jpeg'};base64,${asset.base64}`;
  }
  // Na web, `base64` nem sempre volta junto quando há recorte. O blob resolve.
  const response = await fetch(asset.uri);
  const blob = await response.blob();
  return new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(new Error('READ_FAILED'));
    reader.readAsDataURL(blob);
  });
}

export default function PerfilScreen() {
  const { name: profileName, photoData } = useProfile();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [securityQuestion, setSecurityQuestion] = useState<string | null>(null);
  const [saveBusy, setSaveBusy] = useState(false);
  const [accountError, setAccountError] = useState<string | null>(null);
  const [accountSaved, setAccountSaved] = useState(false);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [photoBusy, setPhotoBusy] = useState(false);

  const [expanded, setExpanded] = useState<'senha' | 'pergunta' | null>(null);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [passwordSaved, setPasswordSaved] = useState(false);
  const [passwordBusy, setPasswordBusy] = useState(false);

  const [questionChoice, setQuestionChoice] = useState<string>(SECURITY_QUESTIONS[0]);
  const [answer, setAnswer] = useState('');
  const [confirmAnswer, setConfirmAnswer] = useState('');
  const [questionError, setQuestionError] = useState<string | null>(null);
  const [questionSaved, setQuestionSaved] = useState(false);
  const [questionBusy, setQuestionBusy] = useState(false);

  const [plainCode, setPlainCode] = useState<string | null>(null);
  const [codeBusy, setCodeBusy] = useState(false);
  /**
   * Sem isso, o primeiro quadro mostrava "Não configurada" e campos vazios
   * antes de `loadDetails` responder — informação falsa por meio segundo.
   */
  const [detailsLoaded, setDetailsLoaded] = useState(false);
  const [detailsError, setDetailsError] = useState(false);

  const [deletePhrase, setDeletePhrase] = useState('');
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const userId = getSessionUser();

  const loadDetails = useCallback(async (): Promise<void> => {
    if (userId === null) {
      setDetailsLoaded(true);
      return;
    }
    setDetailsError(false);
    try {
      const db = await DatabaseSingleton.getInstance();
      const details = await db.getProfileDetails(userId);
      if (details) {
        setName(details.name);
        setEmail(details.email ?? '');
        setSecurityQuestion(details.securityQuestion);
        setQuestionChoice(details.securityQuestion ?? SECURITY_QUESTIONS[0]);
      }
      setDetailsLoaded(true);
    } catch (error) {
      console.error('Erro ao carregar perfil:', error);
      setDetailsError(true);
      setDetailsLoaded(true);
    }
  }, [userId]);

  useFocusEffect(
    useCallback(() => {
      void loadDetails();
    }, [loadDetails])
  );

  const handlePickPhoto = async (source: 'library' | 'camera'): Promise<void> => {
    if (userId === null || photoBusy) return;
    setPhotoError(null);
    setPhotoBusy(true);
    try {
      const options: ImagePicker.ImagePickerOptions = {
        mediaTypes: ['images'],
        allowsEditing: true,
        aspect: [1, 1],
        quality: 0.6,
        base64: true,
      };
      let result: ImagePicker.ImagePickerResult;
      if (source === 'camera') {
        const perm = await ImagePicker.requestCameraPermissionsAsync();
        if (!perm.granted) {
          setPhotoError('Sem permissão para usar a câmera. Libere nas configurações do aparelho.');
          return;
        }
        result = await ImagePicker.launchCameraAsync(options);
      } else {
        const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
        if (!perm.granted) {
          setPhotoError('Sem permissão para acessar suas fotos. Libere nas configurações.');
          return;
        }
        result = await ImagePicker.launchImageLibraryAsync(options);
      }
      if (result.canceled) return;
      const asset = result.assets?.[0];
      if (!asset) {
        setPhotoError('Não consegui ler essa imagem. Tente outra.');
        return;
      }
      const dataUri = await readAssetAsDataUri(asset);
      const db = await DatabaseSingleton.getInstance();
      await db.setUserPhoto(userId, dataUri);
      await refreshProfile();
    } catch (error) {
      console.error('Erro ao escolher foto:', error);
      setPhotoError('Não consegui usar essa imagem. Tente outra.');
    } finally {
      setPhotoBusy(false);
    }
  };

  const handleRemovePhoto = async (): Promise<void> => {
    if (userId === null) return;
    setPhotoError(null);
    try {
      const db = await DatabaseSingleton.getInstance();
      await db.setUserPhoto(userId, null);
      await refreshProfile();
    } catch {
      setPhotoError('Não consegui remover a foto. Tente de novo.');
    }
  };

  const handleSaveAccount = async (): Promise<void> => {
    if (userId === null || saveBusy) return;
    const trimmed = name.trim();
    const mail = normalizeEmail(email);
    if (trimmed.length < 2) {
      setAccountError('Me diga seu nome (2 letras no mínimo).');
      return;
    }
    if (!isValidEmail(mail)) {
      setAccountError('Confira o e-mail — parece estar incompleto.');
      return;
    }
    setSaveBusy(true);
    setAccountError(null);
    setAccountSaved(false);
    try {
      const db = await DatabaseSingleton.getInstance();
      await db.updateUserProfile(userId, trimmed, mail);
      await refreshProfile();
      setAccountSaved(true);
    } catch (e) {
      if (e instanceof Error && e.message === 'EMAIL_TAKEN') {
        setAccountError('Esse e-mail já tem conta.');
        return;
      }
      setAccountError('Não consegui salvar. Tente de novo.');
    } finally {
      setSaveBusy(false);
    }
  };

  const handleSavePassword = async (): Promise<void> => {
    if (userId === null || passwordBusy) return;
    if (newPassword.length < MIN_PASSWORD) {
      setPasswordError(`A senha nova precisa de pelo menos ${MIN_PASSWORD} caracteres.`);
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setPasswordError('As senhas não coincidem. Confira os dois campos.');
      return;
    }
    setPasswordBusy(true);
    setPasswordError(null);
    setPasswordSaved(false);
    try {
      const db = await DatabaseSingleton.getInstance();
      const auth = await db.getAuthById(userId);
      if (!auth?.salt || !auth.passwordHash) {
        setPasswordError('Não achei sua senha atual no aparelho. Tente de novo.');
        return;
      }
      const ok = await verifyPassword(currentPassword, auth.salt, auth.passwordHash);
      if (!ok) {
        setPasswordError('A senha atual não confere.');
        return;
      }
      const { salt, hash } = await hashPassword(newPassword);
      await db.updateUserPassword(userId, salt, hash);
      setPasswordSaved(true);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
    } catch {
      setPasswordError('Não consegui trocar a senha. Tente de novo.');
    } finally {
      setPasswordBusy(false);
    }
  };

  const handleSaveQuestion = async (): Promise<void> => {
    if (userId === null || questionBusy) return;
    if (normalizeAnswer(answer).length < 2) {
      setQuestionError('A resposta precisa de pelo menos 2 letras.');
      return;
    }
    if (normalizeAnswer(answer) !== normalizeAnswer(confirmAnswer)) {
      setQuestionError('As respostas não coincidem. Confira os dois campos.');
      return;
    }
    setQuestionBusy(true);
    setQuestionError(null);
    setQuestionSaved(false);
    try {
      const { salt, hash } = await hashAnswer(answer);
      const db = await DatabaseSingleton.getInstance();
      await db.setSecurityQuestion(userId, questionChoice, salt, hash);
      setSecurityQuestion(questionChoice);
      setQuestionSaved(true);
      setAnswer('');
      setConfirmAnswer('');
    } catch {
      setQuestionError('Não consegui salvar a pergunta. Tente de novo.');
    } finally {
      setQuestionBusy(false);
    }
  };

  const handleGenerateCode = async (): Promise<void> => {
    if (userId === null || codeBusy) return;
    setCodeBusy(true);
    try {
      const code = await generateRecoveryCode();
      const { salt, hash } = await hashRecoveryCode(code);
      const db = await DatabaseSingleton.getInstance();
      await db.setRecoveryCode(userId, salt, hash);
      setPlainCode(code);
    } catch {
      notify('Ops', 'Não consegui gerar o código. Tente de novo.');
    } finally {
      setCodeBusy(false);
    }
  };

  const handleLogout = async (): Promise<void> => {
    try {
      const db = await DatabaseSingleton.getInstance();
      await db.setActiveUserId(null);
      setSessionUser(null);
      clearProfile();
    } catch {
      notify('Ops', 'Não consegui sair. Tente de novo.');
    }
  };

  const handleDeleteAccount = async (): Promise<void> => {
    if (userId === null) return;
    if (deletePhrase.trim().toUpperCase() !== CONFIRM_PHRASE) {
      setDeleteError('Digite EXCLUIR exatamente assim para confirmar.');
      return;
    }
    setDeleteError(null);
    try {
      const db = await DatabaseSingleton.getInstance();
      await db.wipeUserAndData(userId);
      setSessionUser(null);
      clearProfile();
    } catch {
      setDeleteError('Não consegui excluir. Tente de novo.');
    }
  };

  const initials = (profileName || name || '?')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map(word => word.charAt(0).toUpperCase())
    .join('');

  return (
    <ScreenShell
      accent="perfil"
      icon="person-outline"
      label="Perfil"
      headline="Seu perfil"
      state={detailsLoaded ? profileName || name || 'Sem nome' : undefined}
      meta={detailsLoaded && email ? email : undefined}
      loading={!detailsLoaded}
    >
      <ScrollView contentContainerStyle={styles.scrollContent} keyboardShouldPersistTaps="handled">
        {detailsError && (
          <View style={styles.detailsErrorCard}>
            <Ionicons name="refresh-circle-outline" size={20} color={PERFIL.base} />
            <Text style={styles.detailsErrorText}>
              Não consegui ler seu perfil agora. Saia da aba e volte — a leitura acontece de novo.
            </Text>
          </View>
        )}

        {/* Foto */}
        <View style={styles.avatarBlock}>
          {photoData ? (
            <Image source={{ uri: photoData }} style={styles.bigAvatar} accessibilityLabel="Sua foto de perfil" />
          ) : (
            <View style={[styles.bigAvatar, styles.bigAvatarInitials]}>
              <Text style={styles.bigInitials}>{initials}</Text>
            </View>
          )}
          <View style={styles.photoBtnRow}>
            <TouchableOpacity style={styles.photoBtn} onPress={() => handlePickPhoto('library')} disabled={photoBusy} accessibilityRole="button">
              {photoBusy ? (
                <ActivityIndicator size="small" color={PERFIL.base} />
              ) : (
                <Text style={styles.photoBtnText}>Galeria</Text>
              )}
            </TouchableOpacity>
            <TouchableOpacity style={styles.photoBtn} onPress={() => handlePickPhoto('camera')} disabled={photoBusy} accessibilityRole="button">
              <Text style={styles.photoBtnText}>Câmera</Text>
            </TouchableOpacity>
            {photoData && (
              <TouchableOpacity style={styles.photoBtn} onPress={handleRemovePhoto} accessibilityRole="button">
                <Text style={styles.photoBtnText}>Remover</Text>
              </TouchableOpacity>
            )}
          </View>
          {photoError && <Text style={styles.inlineError}>{photoError}</Text>}
        </View>

        {/* Conta */}
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Conta</Text>
          <Text style={styles.label}>Nome</Text>
          <TextInput
            style={styles.input}
            value={name}
            onChangeText={text => { setName(text); setAccountError(null); setAccountSaved(false); }}
            placeholder="Seu nome"
            placeholderTextColor={theme.colors.textMuted}
            autoCapitalize="words"
            maxLength={30}
            accessibilityLabel="Seu nome"
          />
          <Text style={styles.label}>E-mail</Text>
          <TextInput
            style={styles.input}
            value={email}
            onChangeText={text => { setEmail(text); setAccountError(null); setAccountSaved(false); }}
            placeholder="voce@exemplo.com"
            placeholderTextColor={theme.colors.textMuted}
            keyboardType="email-address"
            autoCapitalize="none"
            autoCorrect={false}
            accessibilityLabel="Seu e-mail"
          />
          {accountError && <Text style={styles.inlineError}>{accountError}</Text>}
          {accountSaved && <Text style={styles.inlineSuccess}>Salvo.</Text>}
          <TouchableOpacity
            style={[styles.smallCta, saveBusy && styles.ctaBusy]}
            onPress={handleSaveAccount}
            disabled={saveBusy}
            accessibilityRole="button"
          >
            {saveBusy ? (
              <ActivityIndicator size="small" color={theme.colors.onPrimary} />
            ) : (
              <Text style={styles.smallCtaText}>Salvar conta</Text>
            )}
          </TouchableOpacity>
        </View>

        {/* Segurança */}
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Segurança</Text>

          <TouchableOpacity
            style={styles.expandRow}
            onPress={() => setExpanded(expanded === 'senha' ? null : 'senha')}
            accessibilityRole="button"
            accessibilityState={{ expanded: expanded === 'senha' }}
          >
            <Ionicons name="lock-closed-outline" size={18} color={PERFIL.base} />
            <Text style={styles.expandRowText}>Alterar senha</Text>
            <Ionicons
              name={expanded === 'senha' ? 'chevron-up' : 'chevron-down'}
              size={18}
              color={theme.colors.textMuted}
            />
          </TouchableOpacity>
          {expanded === 'senha' && (
            <View style={styles.expandBody}>
              <Text style={styles.label}>Senha atual</Text>
              <TextInput
                style={styles.input}
                value={currentPassword}
                onChangeText={text => { setCurrentPassword(text); setPasswordError(null); setPasswordSaved(false); }}
                placeholder="Sua senha de hoje"
                placeholderTextColor={theme.colors.textMuted}
                secureTextEntry
                autoCapitalize="none"
                autoCorrect={false}
                accessibilityLabel="Senha atual"
              />
              <Text style={styles.label}>Senha nova</Text>
              <TextInput
                style={styles.input}
                value={newPassword}
                onChangeText={text => { setNewPassword(text); setPasswordError(null); setPasswordSaved(false); }}
                placeholder={`Mínimo ${MIN_PASSWORD} caracteres`}
                placeholderTextColor={theme.colors.textMuted}
                secureTextEntry
                autoCapitalize="none"
                autoCorrect={false}
                accessibilityLabel="Sua senha nova"
              />
              <Text style={styles.label}>Repetir senha nova</Text>
              <TextInput
                style={styles.input}
                value={confirmNewPassword}
                onChangeText={text => { setConfirmNewPassword(text); setPasswordError(null); setPasswordSaved(false); }}
                placeholder="Digite a senha de novo"
                placeholderTextColor={theme.colors.textMuted}
                secureTextEntry
                autoCapitalize="none"
                autoCorrect={false}
                accessibilityLabel="Repita a senha nova"
              />
              {passwordError && <Text style={styles.inlineError}>{passwordError}</Text>}
              {passwordSaved && <Text style={styles.inlineSuccess}>Senha alterada.</Text>}
              <TouchableOpacity
                style={[styles.smallCta, passwordBusy && styles.ctaBusy]}
                onPress={handleSavePassword}
                disabled={passwordBusy}
                accessibilityRole="button"
              >
                {passwordBusy ? (
                  <ActivityIndicator size="small" color={theme.colors.onPrimary} />
                ) : (
                  <Text style={styles.smallCtaText}>Salvar senha</Text>
                )}
              </TouchableOpacity>
            </View>
          )}

          <View style={styles.divider} />

          <TouchableOpacity
            style={styles.expandRow}
            onPress={() => setExpanded(expanded === 'pergunta' ? null : 'pergunta')}
            accessibilityRole="button"
            accessibilityState={{ expanded: expanded === 'pergunta' }}
          >
            <Ionicons name="help-circle-outline" size={18} color={PERFIL.base} />
            <View style={styles.expandRowCol}>
              <Text style={styles.expandRowText}>Pergunta de segurança</Text>
              <Text style={styles.expandRowSub} numberOfLines={1}>
                {securityQuestion ?? 'Não configurada'}
              </Text>
            </View>
            <Ionicons
              name={expanded === 'pergunta' ? 'chevron-up' : 'chevron-down'}
              size={18}
              color={theme.colors.textMuted}
            />
          </TouchableOpacity>
          {expanded === 'pergunta' && (
            <View style={styles.expandBody}>
              <View style={styles.questionList}>
                {SECURITY_QUESTIONS.map(q => {
                  const selected = q === questionChoice;
                  return (
                    <TouchableOpacity
                      key={q}
                      style={[styles.questionRow, selected && styles.questionRowSelected]}
                      onPress={() => { setQuestionChoice(q); setQuestionSaved(false); }}
                      accessibilityRole="button"
                      accessibilityState={{ selected }}
                    >
                      <Ionicons
                        name={selected ? 'checkmark-circle' : 'ellipse-outline'}
                        size={18}
                        color={selected ? PERFIL.base : theme.colors.textMuted}
                      />
                      <Text style={[styles.questionText, selected && styles.questionTextSelected]}>
                        {q}
                      </Text>
                    </TouchableOpacity>
                  );
                })}
              </View>
              <Text style={styles.label}>Resposta nova</Text>
              <TextInput
                style={styles.input}
                value={answer}
                onChangeText={text => { setAnswer(text); setQuestionError(null); setQuestionSaved(false); }}
                placeholder="Maiúsculas e minúsculas não importam"
                placeholderTextColor={theme.colors.textMuted}
                autoCapitalize="words"
                autoCorrect={false}
                secureTextEntry
                accessibilityLabel="Sua resposta nova"
              />
              <Text style={styles.label}>Repetir resposta</Text>
              <TextInput
                style={styles.input}
                value={confirmAnswer}
                onChangeText={text => { setConfirmAnswer(text); setQuestionError(null); setQuestionSaved(false); }}
                placeholder="Digite a resposta de novo"
                placeholderTextColor={theme.colors.textMuted}
                autoCapitalize="words"
                autoCorrect={false}
                secureTextEntry
                accessibilityLabel="Repita sua resposta"
              />
              {questionError && <Text style={styles.inlineError}>{questionError}</Text>}
              {questionSaved && <Text style={styles.inlineSuccess}>Pergunta salva.</Text>}
              <TouchableOpacity
                style={[styles.smallCta, questionBusy && styles.ctaBusy]}
                onPress={handleSaveQuestion}
                disabled={questionBusy}
                accessibilityRole="button"
              >
                {questionBusy ? (
                  <ActivityIndicator size="small" color={theme.colors.onPrimary} />
                ) : (
                  <Text style={styles.smallCtaText}>Salvar pergunta</Text>
                )}
              </TouchableOpacity>
            </View>
          )}

          <View style={styles.divider} />

          <View style={styles.codeBlock}>
            <View style={styles.expandRow}>
              <Ionicons name="key-outline" size={18} color={PERFIL.base} />
              <View style={styles.expandRowCol}>
                <Text style={styles.expandRowText}>Código de recuperação</Text>
                <Text style={styles.expandRowSub}>Gerar um código novo invalida o anterior.</Text>
              </View>
            </View>
            {plainCode && (
              <View style={styles.codeBox}>
                <Text style={styles.codeBoxLabel}>Guarde agora — não aparece de novo:</Text>
                <Text style={styles.codeText} accessibilityLabel={`Código de recuperação: ${plainCode}`}>
                  {plainCode}
                </Text>
                <TouchableOpacity onPress={() => setPlainCode(null)} accessibilityRole="button">
                  <Text style={styles.codeDone}>Já anotei</Text>
                </TouchableOpacity>
              </View>
            )}
            <TouchableOpacity
              style={[styles.outlineBtn, codeBusy && styles.ctaBusy]}
              onPress={handleGenerateCode}
              disabled={codeBusy}
              accessibilityRole="button"
            >
              {codeBusy ? (
                <ActivityIndicator size="small" color={PERFIL.base} />
              ) : (
                <Text style={styles.outlineBtnText}>Gerar novo código</Text>
              )}
            </TouchableOpacity>
          </View>
        </View>

        {/* Sessão */}
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Sessão</Text>
          <Text style={styles.cardNote}>
            Sair mantém tudo no aparelho — você volta para esta tela quando entrar de novo.
          </Text>
          <TouchableOpacity style={styles.outlineBtn} onPress={handleLogout} accessibilityRole="button">
            <Ionicons name="log-out-outline" size={18} color={theme.colors.textBody} />
            <Text style={styles.outlineBtnText}>Sair</Text>
          </TouchableOpacity>

          <View style={styles.dangerZone}>
            <View style={styles.dangerHeader}>
              <Ionicons name="warning-outline" size={18} color={theme.colors.danger} />
              <Text style={styles.dangerTitle}>Excluir conta e apagar tudo</Text>
            </View>
            <Text style={styles.dangerText}>
              Apaga seu perfil e TODOS os dados do app neste aparelho — inbox, prioridades,
              timer e revisão. Não tem volta.
            </Text>
            <Text style={styles.label}>Digite {CONFIRM_PHRASE} para confirmar</Text>
            <TextInput
              style={styles.input}
              value={deletePhrase}
              onChangeText={text => { setDeletePhrase(text); setDeleteError(null); }}
              placeholder={CONFIRM_PHRASE}
              placeholderTextColor={theme.colors.textMuted}
              autoCapitalize="characters"
              autoCorrect={false}
              accessibilityLabel={`Digite ${CONFIRM_PHRASE} para confirmar a exclusão`}
            />
            {deleteError && <Text style={styles.inlineError}>{deleteError}</Text>}
            <TouchableOpacity style={styles.dangerBtn} onPress={handleDeleteAccount} accessibilityRole="button">
              <Ionicons name="trash-outline" size={18} color={theme.colors.onPrimary} />
              <Text style={styles.dangerBtnText}>Excluir e apagar tudo</Text>
            </TouchableOpacity>
          </View>
        </View>
      </ScrollView>
    </ScreenShell>
  );
}

const styles = StyleSheet.create({
  scrollContent: {
    paddingHorizontal: theme.spacing.lg,
    paddingTop: theme.spacing.lg,
    paddingBottom: 32,
    gap: 16,
  },
  detailsErrorCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: theme.colors.warningSoft,
    borderRadius: theme.radius.md,
    padding: theme.spacing.md,
  },
  detailsErrorText: {
    flex: 1,
    fontSize: theme.type.footnote,
    color: theme.colors.textBody,
    lineHeight: 20,
  },
  avatarBlock: {
    alignItems: 'center',
    gap: 12,
  },
  bigAvatar: {
    width: 96,
    height: 96,
    borderRadius: 48,
    borderWidth: 2,
    borderColor: theme.colors.border,
  },
  bigAvatarInitials: {
    backgroundColor: PERFIL.soft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  bigInitials: {
    fontSize: 32,
    fontWeight: '800',
    color: PERFIL.base,
    letterSpacing: 1,
  },
  photoBtnRow: {
    flexDirection: 'row',
    gap: 8,
  },
  photoBtn: {
    minHeight: 44,
    paddingHorizontal: 16,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    borderColor: theme.colors.border,
    backgroundColor: theme.colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  photoBtnText: {
    fontSize: theme.type.footnote,
    fontWeight: '700',
    color: theme.colors.textBody,
  },
  inlineError: {
    fontSize: theme.type.footnote,
    color: theme.colors.dangerText,
    lineHeight: 19,
  },
  inlineSuccess: {
    fontSize: theme.type.footnote,
    color: theme.colors.success,
    fontWeight: '600',
  },
  card: {
    backgroundColor: theme.colors.surface,
    borderRadius: theme.radius.lg,
    padding: theme.spacing.lg,
    ...cardShadow(),
  },
  cardTitle: {
    fontSize: theme.type.caption,
    fontWeight: '700',
    color: theme.colors.textMuted,
    textTransform: 'uppercase',
    letterSpacing: 0.8,
    marginBottom: 12,
  },
  cardNote: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
    lineHeight: 19,
    marginBottom: 12,
  },
  label: {
    fontSize: theme.type.caption,
    fontWeight: '700',
    color: theme.colors.textMuted,
    textTransform: 'uppercase',
    letterSpacing: 0.8,
    marginBottom: 6,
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
  smallCta: {
    minHeight: 48,
    borderRadius: theme.radius.md,
    backgroundColor: theme.colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 4,
  },
  smallCtaText: {
    color: theme.colors.onPrimary,
    fontSize: theme.type.callout,
    fontWeight: '700',
  },
  ctaBusy: {
    opacity: 0.7,
  },
  expandRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    minHeight: 48,
    paddingVertical: 6,
  },
  expandRowCol: {
    flex: 1,
    gap: 2,
  },
  expandRowText: {
    flex: 1,
    fontSize: theme.type.callout,
    fontWeight: '700',
    color: theme.colors.text,
  },
  expandRowSub: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
  },
  expandBody: {
    marginTop: 8,
    marginBottom: 4,
  },
  divider: {
    height: 1,
    backgroundColor: theme.colors.border,
    marginVertical: 12,
  },
  questionList: {
    gap: 8,
    marginBottom: 12,
  },
  questionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    borderWidth: 1,
    borderColor: theme.colors.border,
    borderRadius: theme.radius.md,
    padding: 10,
    backgroundColor: theme.colors.bg,
    minHeight: 44,
  },
  questionRowSelected: {
    borderColor: PERFIL.base,
    backgroundColor: PERFIL.soft,
  },
  questionText: {
    flex: 1,
    fontSize: theme.type.footnote,
    color: theme.colors.textBody,
    lineHeight: 18,
  },
  questionTextSelected: {
    color: theme.colors.text,
    fontWeight: '700',
  },
  codeBlock: {
    gap: 4,
  },
  codeBox: {
    alignItems: 'center',
    gap: 6,
    backgroundColor: theme.colors.bg,
    borderWidth: 1,
    borderColor: PERFIL.base,
    borderRadius: theme.radius.md,
    paddingVertical: 14,
    paddingHorizontal: 12,
    marginTop: 8,
  },
  codeBoxLabel: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
  },
  codeText: {
    fontSize: 22,
    fontWeight: '800',
    color: theme.colors.text,
    letterSpacing: 2,
  },
  codeDone: {
    fontSize: theme.type.footnote,
    fontWeight: '700',
    color: PERFIL.base,
    paddingVertical: 6,
  },
  outlineBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    minHeight: 48,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    borderColor: theme.colors.border,
    backgroundColor: theme.colors.surface,
    marginTop: 8,
  },
  outlineBtnText: {
    fontSize: theme.type.callout,
    fontWeight: '700',
    color: theme.colors.textBody,
  },
  dangerZone: {
    marginTop: 16,
    borderWidth: 1,
    borderColor: theme.colors.danger,
    borderRadius: theme.radius.md,
    padding: theme.spacing.md,
    gap: 10,
  },
  dangerHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  dangerTitle: {
    fontSize: theme.type.callout,
    fontWeight: '800',
    color: theme.colors.dangerText,
  },
  dangerText: {
    fontSize: theme.type.footnote,
    color: theme.colors.textBody,
    lineHeight: 20,
  },
  dangerBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    minHeight: 50,
    borderRadius: theme.radius.md,
    backgroundColor: theme.colors.danger,
    marginTop: 4,
  },
  dangerBtnText: {
    fontSize: theme.type.callout,
    fontWeight: '800',
    color: theme.colors.onPrimary,
  },
});
