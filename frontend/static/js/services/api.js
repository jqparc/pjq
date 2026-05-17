const CSRF_HEADER_NAME = "X-CSRF-Token";
const CSRF_TOKEN_COOKIE_NAME = "csrf_token";

let unauthorizedHandler;


export class ApiError extends Error {
  constructor(message, { cause, code, details, path, payload, requestId, status }) {
    super(message, { cause });
    this.name = "ApiError";
    this.code = code;
    this.details = details;
    this.path = path;
    this.payload = payload;
    this.requestId = requestId;
    this.status = status;
  }
}


export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}


async function request(path, options = {}) {
  const {
    skipUnauthorizedHandler = false,
    ...fetchOptions
  } = options;
  const method = fetchOptions.method ?? "GET";
  const headers = {
    ...(fetchOptions.body ? { "Content-Type": "application/json" } : {}),
    ...(await getCsrfHeader(method)),
    ...fetchOptions.headers,
  };

  let response;
  try {
    response = await fetch(path, {
      ...fetchOptions,
      credentials: "same-origin",
      headers,
    });
  } catch (error) {
    throw new ApiError("서버에 연결하지 못했습니다. 네트워크 상태를 확인해 주세요.", {
      cause: error,
      code: "network.unavailable",
      details: null,
      path,
      payload: null,
      requestId: null,
      status: 0,
    });
  }

  const contentType = response.headers.get("content-type") ?? "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : null;

  if (!response.ok) {
    const message = getErrorMessage(payload);
    const requestId = payload?.requestId ?? response.headers.get("X-Request-ID");
    const error = new ApiError(message, {
      code: payload?.code ?? `http.${response.status}`,
      details: payload?.details ?? null,
      path,
      payload,
      requestId,
      status: response.status,
    });

    if (response.status === 401 && !skipUnauthorizedHandler) {
      unauthorizedHandler?.(error);
    }

    throw error;
  }

  return payload;
}


function getErrorMessage(payload) {
  if (typeof payload?.message === "string") {
    return payload.message;
  }

  if (typeof payload?.detail === "string") {
    return payload.detail;
  }

  if (Array.isArray(payload?.detail)) {
    const messages = payload.detail
      .map((error) => error.msg)
      .filter(Boolean)
      .join(" ");

    return messages || "입력값을 다시 확인해 주세요.";
  }

  return "요청을 처리하지 못했습니다.";
}


export function signup({ email, name, password }) {
  return request("/api/auth/signup", {
    method: "POST",
    body: JSON.stringify({ email, name, password }),
  });
}


export function login({ email, password }) {
  return request("/api/auth/login", {
    method: "POST",
    skipUnauthorizedHandler: true,
    body: JSON.stringify({ email, password }),
  });
}


export function verifyEmail({ token }) {
  return request("/api/auth/verify-email", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}


export function resendVerification({ email }) {
  return request("/api/auth/resend-verification", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}


export function requestPasswordReset({ email }) {
  return request("/api/auth/password-reset/request", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}


export function confirmPasswordReset({ token, password }) {
  return request("/api/auth/password-reset/confirm", {
    method: "POST",
    body: JSON.stringify({ token, password }),
  });
}


export function changePassword({ currentPassword, newPassword }) {
  return request("/api/auth/password", {
    method: "POST",
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
}


export function logout() {
  return request("/api/auth/logout", {
    method: "POST",
  });
}


export function getCurrentUser() {
  return request("/api/auth/me", {
    skipUnauthorizedHandler: true,
  });
}


async function getCsrfHeader(method) {
  const normalizedMethod = method.toUpperCase();
  if (["GET", "HEAD", "OPTIONS"].includes(normalizedMethod)) {
    return {};
  }

  const csrfToken = getCookie(CSRF_TOKEN_COOKIE_NAME);
  return csrfToken ? { [CSRF_HEADER_NAME]: csrfToken } : {};
}


function getCookie(name) {
  if (typeof document === "undefined") {
    return "";
  }

  const encodedName = `${encodeURIComponent(name)}=`;
  return document.cookie
    .split(";")
    .map((cookie) => cookie.trim())
    .find((cookie) => cookie.startsWith(encodedName))
    ?.slice(encodedName.length) ?? "";
}
