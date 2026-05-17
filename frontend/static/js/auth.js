import { getCurrentUser } from "./services/api.js";


const subscribers = new Set();
let authRevision = 0;
let refreshPromise = null;

const authState = {
  checked: false,
  user: null,
};

export function getAuthUser() {
  return authState.user;
}

export function setAuthUser(user) {
  authRevision += 1;
  authState.checked = true;
  authState.user = user;
  notifyAuthSubscribers();
}

export function clearAuthUser() {
  setAuthUser(null);
}

export function subscribeAuthState(subscriber) {
  subscribers.add(subscriber);
  return () => subscribers.delete(subscriber);
}

export async function ensureAuthState({ force = false } = {}) {
  if (!force && authState.checked) {
    return authState.user;
  }

  return refreshAuthState({ force });
}

export async function refreshAuthState({ force = false } = {}) {
  if (refreshPromise && !force) {
    return refreshPromise;
  }

  const requestRevision = authRevision;

  refreshPromise = getCurrentUser()
    .then((user) => {
      if (authRevision === requestRevision) {
        setAuthUser(user);
      }
      return user;
    })
    .catch(() => {
      if (authRevision === requestRevision) {
        clearAuthUser();
      }
      return null;
    })
    .finally(() => {
      refreshPromise = null;
    });

  return refreshPromise;
}

function notifyAuthSubscribers() {
  for (const subscriber of subscribers) {
    subscriber(authState);
  }
}
