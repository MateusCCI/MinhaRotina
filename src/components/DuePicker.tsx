import React, { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { DUE_OPTIONS, upcomingDays } from '../lib/date';
import { theme } from '../lib/theme';

interface DuePickerProps {
  /** Data ISO "YYYY-MM-DD" escolhida, ou null para "sem prazo". */
  value: string | null;
  onChange: (due: string | null) => void;
}

/**
 * Seletor de prazo da captura e da edição — um componente só para os dois
 * lugares. Os presets (Sem prazo, Hoje, Amanhã, 7 dias) cobrem o dia a dia
 * em um toque; "Escolher data…" abre a fileira dos próximos 30 dias para
 * marcar um dia específico (prova, consulta, vencimento).
 *
 * Presets e não campo de digitação, pelos mesmos motivos da duração do
 * Timer: digitar é barreira de execução. E a fileira começa escondida para
 * não cobrar de cada captura uma decisão que 90% delas não precisa.
 */
const DAYS = upcomingDays(30);

/** "2026-10-25" → "25/10", para o chip que mostra a data escolhida. */
function isoToShort(value: string): string {
  const [, m, d] = value.split('-');
  return `${d}/${m}`;
}

export default function DuePicker({ value, onChange }: DuePickerProps) {
  const [showDays, setShowDays] = useState(false);

  // "Sem prazo" fecha a fileira: o estado é um só, e escolher "sem" depois
  // de escolher um dia não pode deixar a fileira aberta sugerindo escolha.
  useEffect(() => {
    if (value === null) setShowDays(false);
  }, [value]);

  const isPreset = DUE_OPTIONS.some(o => o.value === value);
  const customLabel = value !== null && !isPreset ? isoToShort(value) : null;

  const handleDay = (dayValue: string): void => {
    // Tocar no dia já escolhido desmarca, como os chips de categoria.
    onChange(value === dayValue ? null : dayValue);
  };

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
          style={[styles.chip, (showDays || customLabel) && styles.chipActive]}
          onPress={() => setShowDays(prev => !prev)}
          accessibilityLabel="Escolher uma data específica"
          accessibilityState={{ expanded: showDays, selected: !!customLabel }}
          accessibilityRole="button"
          testID="prazo-abrir-dias"
        >
          <Ionicons
            name="calendar-outline"
            size={15}
            color={customLabel ? theme.colors.onPrimary : theme.colors.textSecondary}
          />
          <Text style={[styles.chipText, !!customLabel && styles.chipTextActive]}>
            {customLabel ?? 'Escolher data…'}
          </Text>
        </TouchableOpacity>
      </View>

      {showDays && (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.daysRow}
          testID="prazo-dias"
        >
          {DAYS.map(day => {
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
