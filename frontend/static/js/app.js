import {
  clearAuthUser,
  ensureAuthState,
  refreshAuthState,
  setAuthUser,
  subscribeAuthState,
} from "./auth.js";
import { renderHeader } from "./navigation.js";
import { createRouter } from "./router.js";
import { getPage, isProtectedPath } from "./routes.js";
import { logout, setUnauthorizedHandler } from "./services/api.js";


async function protectRoute({ path }) {
  if (!isProtectedPath(path)) return null;

  const user = await ensureAuthState();
  return user ? null : { redirectTo: "/login" };
}

function renderCurrentHeader() {
  renderHeader({ path: window.location.pathname });
}

const router = createRouter({
  beforeRouteChange: protectRoute,
  getPage,
  getPageContext: () => ({
    onAuthChange: setAuthUser,
  }),
  onRouteChange: renderHeader,
  outlet: document.querySelector("#app"),
});

setUnauthorizedHandler(() => {
  clearAuthUser();

  if (isProtectedPath(window.location.pathname)) {
    router.navigate("/login", { replace: true });
  }
});

subscribeAuthState(renderCurrentHeader);

document.querySelector(".auth-links")?.addEventListener("click", async (event) => {
  const target = event.target instanceof Element ? event.target : null;
  const logoutButton = target?.closest("[data-logout]");
  if (!(logoutButton instanceof HTMLButtonElement)) return;

  logoutButton.disabled = true;

  try {
    await logout();
  } catch {
    // The header should reset even if the server session is already gone.
  }

  clearAuthUser();
  router.navigate("/login", { replace: true });
});

renderCurrentHeader();
router.start();
refreshAuthState();
