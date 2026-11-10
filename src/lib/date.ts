export function toLocalDateString(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

/**
 * Início do dia **local**, gravado no mesmo formato que o SQLite usa em
 * `CURRENT_TIMESTAMP` ("YYYY-MM-DD HH:MM:SS") e sempre em UTC.
 *
 * Por que passar o limite como parâmetro em vez de usar `date('now')` ou
 * `date(col, 'localtime')` no SQL: o SQLite do navegador (wa-sqlite) roda
 * sem acesso ao fuso do sistema, então `localtime` ali voltaria a ser UTC —
 * e o bug reaparecia só no web, que é onde dá para testar sem aparelho. Com
 * os dois lados em UTC, a comparação de strings já é a ordem do tempo, e o
 * mesmo código vale para web e Android.
 */
export function utcDayStart(offsetDays = 0): string {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  d.setHours(0, 0, 0, 0);
  return d.toISOString().slice(0, 19).replace('T', ' ');
}

export function addDays(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return toLocalDateString(d);
}

export type DueTone = 'overdue' | 'today' | 'later';

export interface DueInfo {
  label: string | null;
  /** true quando o prazo venceu ou vence hoje. */
  urgent: boolean;
  /**
   * O estado do prazo como categoria, não como cor. O ícone do badge vem
   * daqui: cor sozinha não distingue vermelho de verde para quem tem
   * deuteranopia (~8% dos homens), então cada tom tem um glifo próprio.
   */
  tone: DueTone | null;
}

export function dueLabel(dueDate?: string | null): DueInfo {
  if (!dueDate) return { label: null, urgent: false, tone: null };
  const today = toLocalDateString(new Date());
  if (dueDate < today) return { label: 'atrasada', urgent: true, tone: 'overdue' };
  if (dueDate === today) return { label: 'vence hoje', urgent: true, tone: 'today' };
  if (dueDate === addDays(1)) return { label: 'vence amanhã', urgent: false, tone: 'later' };
  const [, m, d] = dueDate.split('-').map(Number);
  return {
    label: `vence ${String(d).padStart(2, '0')}/${String(m).padStart(2, '0')}`,
    urgent: false,
    tone: 'later',
  };
}

/** Fundo pastel do pill de categoria (fundo claro → tinta escura da mesma matiz). */
export const CATEGORY_COLORS: Record<string, string> = {
  Trabalho: '#DBEAFE',
  Estudo: '#F3E8FF',
  'Família': '#ECFCCB',
  Casa: '#FFEDD5',
  Mercado: '#FCE7F3',
  Outros: '#E7E5E4',
};

/** Texto do pill: sempre a versão escura da matiz (contraste ≥4.5:1). */
export const CATEGORY_TEXT: Record<string, string> = {
  Trabalho: '#1D4ED8',
  Estudo: '#7E22CE',
  'Família': '#3F6212',
  Casa: '#C2410C',
  Mercado: '#BE185D',
  Outros: '#57534E',
};

export const CATEGORIES = ['Trabalho', 'Estudo', 'Família', 'Casa', 'Mercado', 'Outros'];

export const DUE_OPTIONS: { key: string; label: string; value: string | null }[] = [
  { key: 'none', label: 'Sem prazo', value: null },
  { key: 'today', label: 'Hoje', value: addDays(0) },
  { key: 'tomorrow', label: 'Amanhã', value: addDays(1) },
  { key: 'week', label: '7 dias', value: addDays(7) },
];

/** Rótulo curto de um dia: "Sáb 25/10". */
export function shortDayLabel(date: Date): string {
  const s = date.toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' });
  // `weekday: 'short'` vem como "sáb." — tira o ponto para caber no chip.
  return s.replace('.', '').replace(/^./, c => c.toUpperCase());
}

/** "2026-10-25" → "25/10". */
export function isoToDayMonth(value: string): string {
  const [, m, d] = value.split('-');
  return `${d}/${m}`;
}

/**
 * Os `count` dias a partir de `start` dias no futuro, para a fileira de
 * "Escolher data…". `start` é o que faz a fileira virar janela: a janela 1
 * começa em 1 (amanhã) e as setas avançam de 30 em 30 até
 * `LIMITE_HORIZONTE_DIAS`. Presets em vez de campo de digitação: digitar é
 * barreira de execução — mesma decisão dos presets de duração do Timer.
 */
export function upcomingDays(count = 30, start = 1): { key: string; label: string; value: string }[] {
  const days: { key: string; label: string; value: string }[] = [];
  for (let i = start; i < start + count; i++) {
    const d = new Date();
    d.setDate(d.getDate() + i);
    days.push({ key: `day-${i}`, label: shortDayLabel(d), value: toLocalDateString(d) });
  }
  return days;
}

/**
 * Ordenação da lista por data — o espelho JS do `ORDER BY due_date IS NULL
 * ASC, due_date ASC, created_at DESC` do banco: itens com data em sequência
 * crescente (atrasada primeiro), itens sem data depois, recentes primeiro.
 * A regra vive aqui para a tela e no SQL para o banco não discordarem
 * (mesma lógica do limite de 3 em `limites.ts`: um lugar só).
 */
export function sortByDueDate<T extends { due_date?: string | null; created_at: string }>(items: T[]): T[] {
  return [...items].sort((a, b) => {
    const da = a.due_date ?? null;
    const db = b.due_date ?? null;
    if (da === null && db === null) return b.created_at.localeCompare(a.created_at);
    if (da === null) return 1;
    if (db === null) return -1;
    return da.localeCompare(db);
  });
}