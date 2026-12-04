import React, { useCallback, useState } from 'react';
import { View, Text, Modal, StyleSheet, TouchableOpacity, TextInput } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { accents, theme } from '../lib/theme';

const TIMER = accents.timer;

/** Atalho canônico do método (25 min), então é o padrão do app. */
export const DURACAO_PADRAO_MIN = 25;

/** Limites do campo digitado: 1 min já conta, 180 min (3 h) é o teto
 *  sensato — além disso a pessoa deveria estar dividindo em blocos. */
export const MIN_PADRAO = 1;
export const MAX_PADRAO = 180;

interface Opcao {
  min: number;
  /** Quando usar — o rótulo sozinho não ajuda quem não sabe escolher. */
  quando: string;
}

/**
 * Presets primeiro, campo digitado por último. A regra original era só
 * presets — "campo numérico = digitar = barreira de execução" — e ela
 * continua valendo como padrão: os 4 atalhos vêm antes e cobrem a maioria
 * dos casos com um toque. O de 5 minutos existe de propósito — tempo curto
 * é o ponto de entrada mais viável, não um caso extremo.
 *
 * O campo "Outro…" é a escotilha de escape para quem precisa de um tempo
 * fora da lista (30, 50, 90…). Fica escondido até ser pedido, e a validação
 * de 1–180 minutos mantém o valor sempre cumprível — um bloco de 600
 * minutos seria uma promessa que ninguém faz.
 */
export const OPCOES_BLOCO: Opcao[] = [
  { min: 5, quando: 'Para começar agora, sem grande duração' },
  { min: 15, quando: 'Tarefa curta ou energia baixa' },
  { min: 25, quando: 'O bloco clássico, para tarefas de verdade' },
  { min: 45, quando: 'Trabalho profundo, quando o corpo já aqueceu' },
];

interface ConfigurarBlocoProps {
  visible: boolean;
  /** Minutos já em uso; é o que aparece marcado. */
  selectedMin: number;
  onSelect: (min: number) => void;
  onClose: () => void;
}

/**
 * Folha de escolha da duração do bloco. Fica em cima de tudo (RF07: a
 * configuração só aparece quando a pessoa abre, nunca intrometendo no meio
 * do foco).
 */
export default function ConfigurarBloco({
  visible,
  selectedMin,
  onSelect,
  onClose,
}: ConfigurarBlocoProps) {
  /**
   * Campo "Outro…": só aparece quando a linha é tocada, e some ao aplicar.
   * Começa com o valor atual quando ele já é um tempo personalizado —
   * ajustar 30 para 35 não deveria exigir redigitar o 30.
   */
  const [campoAberto, setCampoAberto] = useState(false);
  const [texto, setTexto] = useState('');
  const [erro, setErro] = useState('');

  // Tempo fora da lista = a pessoa já aplicou um valor digitado antes.
  const personalizado = !OPCOES_BLOCO.some(op => op.min === selectedMin);

  const aplicarOutro = useCallback(() => {
    const min = Number(texto);
    // `Number('')` dá 0 e `Number('7.')` dá 7: as duas checagens juntas
    // impedem que lixo vire duração de bloco.
    if (texto.trim() === '' || !Number.isInteger(min) || min < MIN_PADRAO || min > MAX_PADRAO) {
      setErro(`Digite um número de ${MIN_PADRAO} a ${MAX_PADRAO}.`);
      return;
    }
    void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    setErro('');
    setCampoAberto(false);
    onSelect(min);
  }, [texto, onSelect]);

  /** Fechar sempre encolhe o campo: reabrir a folha é recomeçar a escolha. */
  const handleFechar = useCallback(() => {
    setCampoAberto(false);
    setErro('');
    onClose();
  }, [onClose]);

  return (
    <Modal
      visible={visible}
      transparent
      animationType="slide"
      onRequestClose={handleFechar}
      statusBarTranslucent
    >
      <TouchableOpacity
        style={styles.backdrop}
        activeOpacity={1}
        onPress={handleFechar}
        accessibilityLabel="Fechar"
      />
      <View style={styles.sheet}>
        <View style={styles.grabber} />

        <Text style={styles.titulo}>Quanto tempo dura um bloco?</Text>
        <Text style={styles.sub}>
          A escolha vale para os próximos blocos. Trocar no meio de um ciclo zera a contagem.
        </Text>

        <View style={styles.lista}>
          {OPCOES_BLOCO.map(op => {
            const ativo = op.min === selectedMin;
            return (
              <TouchableOpacity
                key={op.min}
                style={[styles.opcao, ativo && styles.opcaoAtiva]}
                onPress={() => {
                  void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
                  onSelect(op.min);
                }}
                testID={`duracao-opcao-${op.min}`}
                  accessibilityRole="radio"
                accessibilityState={{ selected: ativo }}
                accessibilityLabel={`${op.min} minutos. ${op.quando}`}
              >
                <View style={[styles.min, ativo && styles.minAtivo]}>
                  <Text style={[styles.minTexto, ativo && styles.minTextoAtivo]}>{op.min}</Text>
                </View>
                <View style={styles.opcaoTexto}>
                  <Text style={[styles.opcaoTitulo, ativo && styles.opcaoTituloAtivo]}>
                    {op.min} {op.min === 1 ? 'minuto' : 'minutos'}
                  </Text>
                  <Text style={styles.quando}>{op.quando}</Text>
                </View>
                {ativo ? (
                  <Ionicons name="checkmark-circle" size={22} color={TIMER.base} />
                ) : null}
              </TouchableOpacity>
            );
          })}
        </View>

        <TouchableOpacity
          style={[styles.opcao, personalizado && styles.opcaoAtiva]}
          onPress={() => {
            setCampoAberto(true);
            setTexto(personalizado ? String(selectedMin) : texto);
          }}
          testID="duracao-outro"
          accessibilityRole="radio"
          accessibilityState={{ selected: personalizado }}
          accessibilityLabel="Outro tempo. Digitar a duração em minutos"
        >
          <View style={[styles.min, personalizado && styles.minAtivo]}>
            <Ionicons
              name="create-outline"
              size={18}
              color={personalizado ? theme.colors.onPrimary : theme.colors.textSecondary}
            />
          </View>
          <View style={styles.opcaoTexto}>
            <Text style={[styles.opcaoTitulo, personalizado && styles.opcaoTituloAtivo]}>
              {personalizado ? `${selectedMin} minutos` : 'Outro…'}
            </Text>
            <Text style={styles.quando}>Digitar um tempo diferente</Text>
          </View>
          {personalizado ? <Ionicons name="checkmark-circle" size={22} color={TIMER.base} /> : null}
        </TouchableOpacity>

        {campoAberto ? (
          <View style={styles.campoRow}>
            <TextInput
              style={styles.input}
              value={texto}
              // Só dígitos entram: letra ou ponto no campo viraria NaN ou
              // decimal, e duração de bloco é conta de minutos inteiros.
              onChangeText={t => setTexto(t.replace(/\D/g, ''))}
              keyboardType="number-pad"
              maxLength={3}
              autoFocus
              placeholder="min"
              placeholderTextColor={theme.colors.textMuted}
              returnKeyType="done"
              onSubmitEditing={aplicarOutro}
              testID="duracao-campo"
              accessibilityLabel="Duração em minutos"
            />
            <TouchableOpacity
              style={styles.aplicar}
              onPress={aplicarOutro}
              testID="duracao-aplicar"
              accessibilityRole="button"
            >
              <Text style={styles.aplicarText}>Aplicar</Text>
            </TouchableOpacity>
          </View>
        ) : null}

        {erro ? (
          <Text style={styles.erro} testID="duracao-erro" accessibilityRole="alert">
            {erro}
          </Text>
        ) : null}

        <TouchableOpacity style={styles.fechar} onPress={handleFechar} accessibilityRole="button">
          <Text style={styles.fecharText}>Pronto</Text>
        </TouchableOpacity>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: theme.colors.overlay,
  },
  sheet: {
    backgroundColor: theme.colors.surface,
    borderTopLeftRadius: theme.radius.lg,
    borderTopRightRadius: theme.radius.lg,
    paddingHorizontal: theme.spacing.lg,
    paddingBottom: 32,
  },
  grabber: {
    width: 40,
    height: 4,
    borderRadius: 2,
    backgroundColor: theme.colors.border,
    alignSelf: 'center',
    marginTop: theme.spacing.sm,
    marginBottom: theme.spacing.lg,
  },
  titulo: {
    fontSize: theme.type.title,
    fontWeight: '700',
    color: theme.colors.text,
  },
  sub: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
    marginTop: 6,
    marginBottom: theme.spacing.lg,
  },
  lista: {
    gap: 10,
  },
  opcao: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
    minHeight: 60,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: theme.radius.md,
    backgroundColor: theme.colors.surface,
    borderWidth: 1,
    borderColor: theme.colors.border,
  },
  opcaoAtiva: {
    backgroundColor: TIMER.soft,
    borderColor: TIMER.base,
  },
  min: {
    width: 46,
    height: 40,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: theme.radius.sm,
    backgroundColor: theme.colors.surface,
    borderWidth: 1,
    borderColor: theme.colors.border,
  },
  minAtivo: {
    backgroundColor: TIMER.base,
    borderColor: TIMER.base,
  },
  minTexto: {
    fontSize: theme.type.callout,
    fontWeight: '800',
    color: theme.colors.textSecondary,
    fontVariant: ['tabular-nums'],
  },
  minTextoAtivo: {
    color: theme.colors.onPrimary,
  },
  opcaoTexto: {
    flex: 1,
  },
  opcaoTitulo: {
    fontSize: theme.type.callout,
    fontWeight: '700',
    color: theme.colors.text,
  },
  opcaoTituloAtivo: {
    color: TIMER.base,
  },
  quando: {
    fontSize: theme.type.footnote,
    color: theme.colors.textSecondary,
    marginTop: 2,
  },
  campoRow: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 10,
  },
  input: {
    flex: 1,
    minHeight: 48,
    paddingHorizontal: 14,
    borderRadius: theme.radius.md,
    backgroundColor: theme.colors.bg,
    borderWidth: 1,
    borderColor: TIMER.base,
    fontSize: theme.type.callout,
    fontWeight: '700',
    color: theme.colors.text,
  },
  aplicar: {
    minHeight: 48,
    justifyContent: 'center',
    paddingHorizontal: 20,
    borderRadius: theme.radius.md,
    backgroundColor: TIMER.base,
  },
  aplicarText: {
    color: theme.colors.onPrimary,
    fontSize: theme.type.callout,
    fontWeight: '700',
  },
  erro: {
    fontSize: theme.type.footnote,
    color: theme.colors.danger,
    marginTop: 8,
  },
  fechar: {
    marginTop: theme.spacing.lg,
    minHeight: 54,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: theme.radius.md,
    backgroundColor: TIMER.base,
  },
  fecharText: {
    color: theme.colors.onPrimary,
    fontSize: theme.type.callout,
    fontWeight: '700',
  },
});