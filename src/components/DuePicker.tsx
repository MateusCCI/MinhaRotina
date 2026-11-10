import React, { useEffect, useMemo, useState } from 'react';
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { DUE_OPTIONS, isoToDayMonth, upcomingDays } from '../lib/date';
import { LIMITE_HORIZONTE_DIAS } from '../lib/limites';
import { theme } from '../lib/theme';

interface DuePickerProps {
  /** Data ISO "YYYY-MM-DD" escolhida, ou null para "sem prazo". */
  value: string | null;
  onChange: (due: string | null) => void;
}

/** Quantos dias cada janela da fileira mostra. É UI; o alcance é regra
 *  (LIMITE_HORIZONTE_DIAS, em `limites.ts`). */
const JANELA_DIAS = 30;

/**
 * Seletor de prazo da captura e da edição — um componente só para os dois
 * lugares. Os presets (Sem prazo, Hoje, Amanhã, 7 dias) cobrem o dia a dia
 * em um toque; "Escolher data…" abre a fileira de dias para marcar um dia
 * específico (prova, consulta, vencimento).
 *
 * A fileira é uma **janela de 30 dias navegável**: as setas avançam 30 em 30
 * até um ano à frente, porque a prova de três meses não cabe em presets nem
 * pode custar digitação — mesma régua da duração do Timer. E a fileira começa
 * escondida para não cobrar de cada captura uma decisão que 90% delas não
 * precisa.
 */
export default function DuePicker({ value, onChange }: DuePickerProps) {
  const [showDays, setShowDays] = useState(false);
  /** Primeiro dia da janela atual, em dias a partir de hoje. Janela 1 = 1. */
  const [windowStart, setWindowStart] = useState(1);

  // "Sem prazo" fecha a fileira: o estado é um só, e escolher "sem" depois
  // de escolher um dia não pode deixar a fileira aberta sugerindo escolha.
  useEffect(() => {
    if (value === null) setShowDays(false);
  }, [value]);

  const days = useMemo(() => upcomingDays(JANELA_DIAS, windowStart), [windowStart]);

  const primeiraJanela = windowStart === 1;
  const ultimaJanela = windowStart + JANELA_DIAS > LIMITE_HORIZONTE_DIAS;
  const intervalo = `${isoToDayMonth(days[0].value)} – ${isoToDayMonth(days[days.length - 1].value)}`;

  const isPreset = DUE_OPTIONS.some(o => o.value === value);
  const customLabel = value !== null && !isPreset ? isoToDayMonth(value) : null;
  /** Ativo com a fileira aberta OU com data escolhida. Uma variável só
   *  pinta fundo, ícone e texto — antes o fundo considerava os dois
   *  estados e o texto só um deles: fileira aberta sem data escolhida
   *  virava letra cinza sobre verde, ilegível. */
  const customActive = showDays || !!customLabel;

  const handleDay = (dayValue: string): void => {
    // Tocar no dia já escolhido desmarca, como os chips de categoria.
    onChange(value === dayValue ? null : dayValue);
  };

  const voltarJanela = (): void => setWindowStart(prev => Math.max(1, prev - JANELA_DIAS));
  const avancarJanela = (): void =>
    setWindowStart(prev => Math.min(LIMITE_HORIZONTE_DIAS - JANELA_DIAS + 1, prev + JANELA_DIAS));

  return (
    <View>
      <View style={styles.chips}>
        {DUE_OPTIONS.map(opt => {
          const active = value === opt.value;
          return (
            <TouchableOpacity
              key={opt.key}
              style={[styles.chip, active && styles.chipActive]}
              onPress={() => onChange(opt.value)}
              accessibilityLabel={`Prazo: ${opt.label}`}
              accessibilityState={{ selected: active }}
              accessibilityRole="button"
            >
              <Text style={[styles.chipText, active && styles.chipTextActive]}>{opt.label}</Text>
            </TouchableOpacity>
          );
        })}
        <TouchableOpacity
          style={[styles.chip, customActive && styles.chipActive]}
          onPress={() => setShowDays(prev => !prev)}
          accessibilityLabel="Escolher uma data específica"
          accessibilityState={{ expanded: showDays, selected: !!customLabel }}
          accessibilityRole="button"
          testID="prazo-abrir-dias"
        >
          <Ionicons
            name="calendar-outline"
            size={15}
            color={customActive ? theme.colors.onPrimary : theme.colors.textSecondary}
          />
          <Text style={[styles.chipText, customActive && styles.chipTextActive]}>
            {customLabel ?? 'Escolher data…'}
          </Text>
        </TouchableOpacity>
      </View>

      {showDays && (
        <View>
          <View style={styles.windowRow}>
            <TouchableOpacity
              style={[styles.windowBtn, primeiraJanela && styles.windowBtnOff]}
              onPress={voltarJanela}
              disabled={primeiraJanela}
              accessibilityLabel="Trinta dias anteriores"
              accessibilityRole="button"
            >
              <Ionicons
                name="chevron-back"
                size={16}
                color={primeiraJanela ? theme.colors.disabled : theme.colors.textSecondary}
              />
            </TouchableOpacity>
            <Text style={styles.windowLabel} accessibilityLabel={`Datas de ${intervalo}`}>
              {intervalo}
            </Text>
            <TouchableOpacity
              style={[styles.windowBtn, ultimaJanela && styles.windowBtnOff]}
              onPress={avancarJanela}
              disabled={ultimaJanela}
              accessibilityLabel="Trinta dias seguintes"
              accessibilityRole="button"
            >
              <Ionicons
                name="chevron-forward"
                size={16}
                color={ultimaJanela ? theme.colors.disabled : theme.colors.textSecondary}
              />
            </TouchableOpacity>
          </View>
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.daysRow}
            testID="prazo-dias"
          >
            {days.map(day => {
              const active = value === day.value;
              return (
                <TouchableOpacity
                  key={day.key}
                  style={[styles.dayChip, active && styles.chipActive]}
                  onPress={() => handleDay(day.value)}
                  accessibilityLabel={`Prazo: ${day.label}`}
                  accessibilityState={{ selected: active }}
                  accessibilityRole="button"
                >
                  <Text style={[styles.dayText, active && styles.chipTextActive]}>{day.label}</Text>
                </TouchableOpacity>
              );
            })}
          </ScrollView>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  chips: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginBottom: theme.spacing.sm,
  },
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    minHeight: 44,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    borderColor: theme.colors.border,
  },
  chipActive: {
    backgroundColor: theme.colors.primary,
    borderColor: theme.colors.primary,
  },
  chipText: {
    fontSize: theme.type.footnote,
    fontWeight: '600',
    color: theme.colors.textSecondary,
  },
  chipTextActive: {
    color: theme.colors.onPrimary,
  },
  windowRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 10,
    marginBottom: 6,
  },
  windowBtn: {
    width: 44,
    minHeight: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
  windowBtnOff: {
    opacity: 0.5,
  },
  windowLabel: {
    fontSize: theme.type.footnote,
    fontWeight: '700',
    color: theme.colors.textMuted,
  },
  daysRow: {
    gap: 8,
    paddingRight: theme.spacing.lg,
    marginBottom: theme.spacing.sm,
  },
  dayChip: {
    minHeight: 44,
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    borderColor: theme.colors.border,
    backgroundColor: theme.colors.surfaceAlt,
  },
  dayText: {
    fontSize: theme.type.footnote,
    fontWeight: '600',
    color: theme.colors.textSecondary,
  },
});
