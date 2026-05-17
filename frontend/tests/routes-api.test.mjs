import assert from "node:assert/strict";
import { afterEach, test } from "node:test";

import {
  getPage,
  getPrimaryNavItems,
  getRoute,
  getSubnavItems,
  isProtectedPath,
} from "../static/js/routes.js";
import {
  clearAuthUser,
  getAuthUser,
  refreshAuthState,
  setAuthUser,
} from "../static/js/auth.js";
import {
  ApiError,
  getCurrentUser,
  login,
} from "../static/js/services/api.js";

const originalFetch = globalThis.fetch;
const originalDocument = globalThis.document;

afterEach(() => {
  clearAuthUser();
  globalThis.fetch = originalFetch;
  if (originalDocument === undefined) {
    delete globalThis.document;
  } else {
    globalThis.document = originalDocument;
  }
});

test("route metadata drives primary and secondary navigation", () => {
  assert.deepEqual(getPrimaryNavItems(), [
    { href: "/", label: "홈" },
    { href: "/assets", label: "내 자산" },
  ]);
  assert.deepEqual(getSubnavItems("/"), [{ href: "/", label: "홈" }]);
  assert.deepEqual(getSubnavItems("/assets/stocks"), [
    { href: "/assets", label: "홈" },
    { href: "/assets/stocks", label: "주식" },
  ]);
});

test("route metadata marks protected and not-found pages", () => {
  assert.equal(isProtectedPath("/assets"), true);
  assert.equal(isProtectedPath("/assets/stocks"), true);
  assert.equal(isProtectedPath("/change-password"), true);
  assert.equal(isProtectedPath("/login"), false);
  assert.equal(getPage("/missing"), getRoute("*").page);
});

test("api errors preserve status and payload", async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({
    code: "auth.required",
    message: "인증 필요",
    details: { reason: "missing" },
    requestId: "request-1",
  }), {
    headers: { "Content-Type": "application/json" },
    status: 401,
  });

  await assert.rejects(
    () => getCurrentUser(),
    (error) => {
      assert.equal(error instanceof ApiError, true);
      assert.equal(error.status, 401);
      assert.equal(error.code, "auth.required");
      assert.deepEqual(error.details, { reason: "missing" });
      assert.equal(error.requestId, "request-1");
      assert.equal(error.path, "/api/auth/me");
      return true;
    },
  );
});

test("network failures become user-facing api errors", async () => {
  globalThis.fetch = async () => {
    throw new TypeError("fetch failed");
  };

  await assert.rejects(
    () => getCurrentUser(),
    (error) => {
      assert.equal(error instanceof ApiError, true);
      assert.equal(error.status, 0);
      assert.equal(error.code, "network.unavailable");
      assert.equal(error.payload, null);
      assert.match(error.message, /서버에 연결하지 못했습니다/);
      return true;
    },
  );
});

test("unsafe requests use csrf cookie without loading client config", async () => {
  const requests = [];
  globalThis.document = { cookie: "csrf_token=csrf-1" };
  globalThis.fetch = async (path, options) => {
    requests.push({ path, options });
    return new Response(JSON.stringify({ user: { id: 1, name: "User" } }), {
      headers: { "Content-Type": "application/json" },
      status: 200,
    });
  };

  await login({ email: "user@example.com", password: "password123" });

  assert.equal(requests.length, 1);
  assert.equal(requests[0].path, "/api/auth/login");
  assert.equal(requests[0].options.headers["X-CSRF-Token"], "csrf-1");
});

test("safe requests do not send json content type without a body", async () => {
  let requestOptions;
  globalThis.fetch = async (_path, options) => {
    requestOptions = options;
    return new Response(JSON.stringify({ id: 1, name: "User" }), {
      headers: { "Content-Type": "application/json" },
      status: 200,
    });
  };

  await getCurrentUser();

  assert.equal(requestOptions.headers["Content-Type"], undefined);
});

test("stale auth refreshes do not overwrite newer login state", async () => {
  let resolveRefresh;
  globalThis.fetch = async () => new Promise((resolve) => {
    resolveRefresh = resolve;
  });

  const refresh = refreshAuthState({ force: true });
  await Promise.resolve();
  setAuthUser({ id: 1, name: "새로그인" });

  resolveRefresh(new Response(JSON.stringify({ id: 2, name: "늦은응답" }), {
    headers: { "Content-Type": "application/json" },
    status: 200,
  }));

  await refresh;

  assert.equal(getAuthUser().name, "새로그인");
});
