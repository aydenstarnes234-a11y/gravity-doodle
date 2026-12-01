import type { ChatChange, ChatTurn, Dashboard, Fact, FactValue, Message, TellResult } from './types';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method,
    credentials: 'same-origin',
    headers: method === 'GET' ? {} : { 'Content-Type': 'application/json' },
    body: method === 'GET' ? undefined : JSON.stringify(body ?? {}),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    // Session expired or password changed elsewhere: tell the app to show the sign-in screen.
    if (res.status === 401 && !path.startsWith('/login')) window.dispatchEvent(new Event('sb:unauthorized'));
    throw new ApiError(res.status, (data as { error?: string }).error || `Request failed (${res.status})`);
  }
  return data as T;
}

export const api = {
  session: () => call<{ has_password: boolean; authenticated: boolean }>('GET', '/session'),
  setup: (password: string, confirm: string) => call<{ ok: true }>('POST', '/setup', { password, confirm }),
  login: (password: string) => call<{ ok: true }>('POST', '/login', { password }),
  logout: () => call<{ ok: true }>('POST', '/logout'),
  changePassword: (current: string, password: string, confirm: string) =>
    call<{ ok: true }>('POST', '/password', { current, password, confirm }),

  dashboard: (date?: string) => call<Dashboard>('GET', date ? `/dashboard?date=${date}` : '/dashboard'),
  regenerate: (date: string) => call<Dashboard>('POST', `/brief/regenerate?date=${date}`),
  tell: (text: string) => call<TellResult>('POST', '/tell', { text }),

  facts: () => call<{ categories: Record<string, string>; facts: Fact[] }>('GET', '/facts'),
  editFact: (id: number, data: Record<string, FactValue>) => call<Fact>('PATCH', `/facts/${id}`, { data }),
  deleteFact: (id: number) => call<{ ok: true }>('DELETE', `/facts/${id}`),

  messages: () => call<{ messages: Message[] }>('GET', '/messages'),
  deleteMessage: (id: number, withFacts: boolean) =>
    call<{ ok: true }>('DELETE', `/messages/${id}`, { with_facts: withFacts }),

  chatHistory: () => call<{ history: ChatTurn[] }>('GET', '/chat'),
  chat: (text: string) => call<{ reply: string; changes: ChatChange[] }>('POST', '/chat', { text }),
  clearChat: () => call<{ ok: true }>('DELETE', '/chat'),

  exportUrl: '/api/export',
  wipe: (reseed: boolean) => call<{ ok: true }>('POST', '/wipe', { reseed }),
};

/** $1,234.50 / -$12.00 / "-" for missing values. */
export function money(v: number | null | undefined): string {
  if (v == null) return '-';
  const abs = Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return v < 0 ? `-$${abs}` : `$${abs}`;
}
