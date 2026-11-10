import { useEffect, useState } from 'react';
import DatabaseSingleton from './database';
import { getSessionUser } from './session';

/**
 * Espelho leve do perfil para a UI: quem está logado, o nome e a foto.
 * A tela de Perfil grava no banco e chama `refreshProfile()`; todas as telas
 * (inclusive o avatar do canto) ficam sabendo na hora, sem prop drilling.
 * Mesmo padrão pub/sub de `session.ts` e `inboxCount.ts`.
 */
export interface ProfileSnapshot {
  userId: number | null;
  name: string;
  photoData: string | null;
}

const EMPTY: ProfileSnapshot = { userId: null, name: '', photoData: null };

let current: ProfileSnapshot = EMPTY;
const listeners = new Set<(snapshot: ProfileSnapshot) => void>();

export function getProfile(): ProfileSnapshot {
  return current;
}

function setProfile(snapshot: ProfileSnapshot): void {
  current = snapshot;
  listeners.forEach(listener => listener(snapshot));
}

/** Recarrega o espelho a partir do banco. Chamar após login e após salvar. */
export async function refreshProfile(): Promise<ProfileSnapshot> {
  const userId = getSessionUser();
  if (userId === null) {
    setProfile(EMPTY);
    return EMPTY;
  }
  const db = await DatabaseSingleton.getInstance();
  const profile = await db.getProfileDetails(userId);
  const snapshot: ProfileSnapshot = profile
    ? { userId, name: profile.name, photoData: profile.photoData }
    : EMPTY;
  setProfile(snapshot);
  return snapshot;
}

/** Esvazia o espelho (logout, exclusão de conta). */
export function clearProfile(): void {
  setProfile(EMPTY);
}

export function subscribeProfile(listener: (snapshot: ProfileSnapshot) => void): () => void {
  listeners.add(listener);
  listener(current);
  return () => {
    listeners.delete(listener);
  };
}

export function useProfile(): ProfileSnapshot {
  const [snapshot, setSnapshot] = useState<ProfileSnapshot>(getProfile());
  useEffect(() => subscribeProfile(setSnapshot), []);
  return snapshot;
}
