/**
 * Centralized CSRF utilities for the Medici Dashboard Client.
 * Provides cookie extraction, in-memory/sessionStorage fallback, and header formatting.
 */

let inMemoryCsrfToken: string | null = null;

export function getCookie(name: string): string | null {
  if (typeof document === 'undefined') return null;
  const cookies = document.cookie.split(';');
  for (let cookie of cookies) {
    cookie = cookie.trim();
    if (cookie.startsWith(name + '=')) {
      return decodeURIComponent(cookie.substring(name.length + 1));
    }
  }
  return null;
}

/**
 * Retrieves the current CSRF token with multiple fallbacks:
 * 1. `medici_csrf` cookie
 * 2. `sessionStorage` fallback (e.g. if cookies are sandboxed or delayed)
 * 3. In-memory runtime variable
 */
export function getCsrfToken(): string | null {
  const fromCookie = getCookie('medici_csrf');
  if (fromCookie) return fromCookie;

  if (typeof sessionStorage !== 'undefined') {
    try {
      const fromSession = sessionStorage.getItem('medici_csrf');
      if (fromSession) return fromSession;
    } catch {
      // Storage access blocked or restricted
    }
  }

  return inMemoryCsrfToken;
}

/**
 * Explicitly caches the CSRF token in memory and sessionStorage.
 */
export function setStoredCsrfToken(token: string | null | undefined): void {
  if (!token) return;
  inMemoryCsrfToken = token;
  if (typeof sessionStorage !== 'undefined') {
    try {
      sessionStorage.setItem('medici_csrf', token);
    } catch {
      // Storage access blocked or restricted
    }
  }
}

/**
 * Clears the stored CSRF token from memory and sessionStorage.
 */
export function clearStoredCsrfToken(): void {
  inMemoryCsrfToken = null;
  if (typeof sessionStorage !== 'undefined') {
    try {
      sessionStorage.removeItem('medici_csrf');
    } catch {
      // Storage access blocked or restricted
    }
  }
}
