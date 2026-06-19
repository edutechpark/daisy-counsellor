// 토큰은 localStorage에 저장 (Phase 1 단순화). Phase 2: httpOnly cookie + CSRF로 강화 권고.

const KEY = "counsellor_token";
const USER_KEY = "counsellor_user";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(KEY);
}

export function setToken(tok: string) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(KEY, tok);
}

export function clearToken() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(KEY);
  window.localStorage.removeItem(USER_KEY);
}

export function setStoredUser(user: unknown) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function getStoredUser<T = unknown>(): T | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try { return JSON.parse(raw) as T; } catch { return null; }
}
