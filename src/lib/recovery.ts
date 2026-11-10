import * as Crypto from 'expo-crypto';
import { hashPassword, verifyPassword } from './password';

/**
 * Recuperação de senha local (sem backend): pergunta de segurança + um código
 * de uso único, mostrado uma vez no cadastro. Os dois guardam só o HASH da
 * resposta/código, nunca o conteúdo claro.
 */

/**
 * Perguntas fixas, em português. Lista fechada de propósito: respostas a
 * perguntas abertas variam demais (vírgula, grafia, detalhe extra) e quebrar
 * a comparação ficaria bem mais provável.
 */
export const SECURITY_QUESTIONS = [
  'Qual é o nome do seu primeiro pet?',
  'Em que cidade você nasceu?',
  'Qual é o nome da sua mãe?',
  'Qual foi o primeiro filme que você viu no cinema?',
  'Qual é o seu prato favorito?',
  'Qual era o seu apelido na infância?',
] as const;

/**
 * Resposta normalizada:
 * - minúsculas (maiúscula não diferencia) — `Mamãe` e `mamãe` casam;
 * - sem espaços sobrando nas pontas, e qualquer sequências de espaços
 *   viram um só — `  o   gato ` vira `o gato`.
 * Acentos SÃO diferenciados: "mamãe" e "mamae" não casam. Diferenciar acento
 * seria o próximo passo natural (NFD + strip), mas não foi pedido e mudar
 * isso depois de gente ter cadastrado resposta quebraria a recuperação dela.
 */
export function normalizeAnswer(answer: string): string {
  return answer.trim().toLowerCase().replace(/\s+/g, ' ');
}

export async function hashAnswer(answer: string): Promise<{ salt: string; hash: string }> {
  return hashPassword(normalizeAnswer(answer));
}

export async function verifyAnswer(
  answer: string,
  salt: string,
  expectedHash: string
): Promise<boolean> {
  return verifyPassword(normalizeAnswer(answer), salt, expectedHash);
}

/**
 * Alfabeto sem caracteres confundíveis (0/O, 1/I/L): quem lê em voz alta ou
 * digita de um print não troca o 0 pelo O.
 */
const CODE_ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';
const CODE_LENGTH = 12;

/** Código no formato XXXX-XXXX-XXXX. Mostrar uma vez, guardar só o hash. */
export async function generateRecoveryCode(): Promise<string> {
  const bytes = await Crypto.getRandomBytesAsync(CODE_LENGTH);
  let raw = '';
  for (let i = 0; i < CODE_LENGTH; i++) {
    raw += CODE_ALPHABET[bytes[i] % CODE_ALPHABET.length];
  }
  return `${raw.slice(0, 4)}-${raw.slice(4, 8)}-${raw.slice(8, 12)}`;
}

/**
 * Normaliza o código digitado: aceita com ou sem traços, com ou sem espaços,
 * em qualquer caixa. O que vale é o conteúdo alfanumérico.
 */
export function normalizeRecoveryCode(code: string): string {
  return code.replace(/[^a-zA-Z0-9]/g, '').toUpperCase();
}

export async function hashRecoveryCode(code: string): Promise<{ salt: string; hash: string }> {
  return hashPassword(normalizeRecoveryCode(code));
}

export async function verifyRecoveryCode(
  code: string,
  salt: string,
  expectedHash: string
): Promise<boolean> {
  return verifyPassword(normalizeRecoveryCode(code), salt, expectedHash);
}
