import React from 'react';
import { Image, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { useSimpleNavigation } from '../lib/navigation';
import { theme } from '../lib/theme';
import { useProfile } from '../lib/profile';

/** Iniciais: primeira letra da primeira e da última palavra, em caixa alta. */
function initialsOf(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return '?';
  const first = words[0]?.charAt(0) ?? '';
  const last = words.length > 1 ? words[words.length - 1]?.charAt(0) ?? '' : '';
  return `${first}${last}`.toUpperCase();
}

/**
 * Foto do perfil fixa no canto superior direito de todas as abas. Toque
 * abre a aba Perfil. Sem sessão (tela de Auth), não renderiza nada.
 *
 * O círculo transparente sobre a faixa é a mesma gramática visual do chip
 * de ícone — em vez de competir com o gradiente, ele se apoia nele.
 */
export default function AvatarCornerButton() {
  const { userId, name, photoData } = useProfile();
  const navigation = useSimpleNavigation();

  if (userId === null) return null;

  return (
    <TouchableOpacity
      style={styles.touch}
      onPress={() => navigation.navigate('Perfil')}
      accessibilityRole="button"
      accessibilityLabel="Abrir seu perfil"
      hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
    >
      {photoData ? (
        <Image
          source={{ uri: photoData }}
          style={styles.avatar}
          accessibilityIgnoresInvertColors
        />
      ) : (
        <View style={[styles.avatar, styles.initials]}>
          <Text style={styles.initialsText}>{initialsOf(name)}</Text>
        </View>
      )}
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  touch: {
    position: 'absolute',
    top: theme.spacing.sm,
    right: theme.spacing.lg,
    zIndex: 10,
  },
  avatar: {
    width: 40,
    height: 40,
    borderRadius: 20,
    borderWidth: 1.5,
    borderColor: theme.colors.onBandBorder,
  },
  initials: {
    backgroundColor: theme.colors.onBandSoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  initialsText: {
    color: theme.colors.onBand,
    fontSize: 14,
    fontWeight: '800',
    letterSpacing: 0.5,
  },
});
