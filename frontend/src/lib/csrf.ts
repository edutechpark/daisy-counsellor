// CSRF 헬퍼 — non-httpOnly csrf cookie를 읽어 X-CSRF-Token 헤더로 echo.

const CSRF_COOKIE = "counsellor_csrf";

export function readCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const cookies = document.cookie.split(";");
  for (const c of cookies) {
    const [name, value] = c.trim().split("=");
    if (name === CSRF_COOKIE) {
      return decodeURIComponent(value || "");
    }
  }
  return null;
}

export const STATE_CHANGING_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
