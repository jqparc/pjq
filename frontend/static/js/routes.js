import { HomePage } from "./pages/home.js";
import { LoginPage } from "./pages/login.js";
import { SignupPage } from "./pages/signup.js";
import { VerifyEmailPage } from "./pages/verify-email.js";
import { ForgotPasswordPage } from "./pages/forgot-password.js";
import { ResetPasswordPage } from "./pages/reset-password.js";
import { ChangePasswordPage } from "./pages/change-password.js";
import { AssetsPage } from "./pages/assets/index.js";
import { AssetStocksPage } from "./pages/assets/stocks.js";
import { NotFoundPage } from "./pages/not-found.js";


export const routeDefinitions = [
  {
    path: "/",
    page: HomePage,
    section: "home",
    navLabel: "홈",
    subnavLabel: "홈",
  },
  { path: "/login", page: LoginPage },
  { path: "/signup", page: SignupPage },
  { path: "/verify-email", page: VerifyEmailPage },
  { path: "/forgot-password", page: ForgotPasswordPage },
  { path: "/reset-password", page: ResetPasswordPage },
  {
    path: "/change-password",
    page: ChangePasswordPage,
    requiresAuth: true,
  },
  {
    path: "/assets",
    page: AssetsPage,
    requiresAuth: true,
    section: "assets",
    navLabel: "내 자산",
    subnavLabel: "홈",
  },
  {
    path: "/assets/stocks",
    page: AssetStocksPage,
    requiresAuth: true,
    section: "assets",
    subnavLabel: "주식",
  },
  { path: "*", page: NotFoundPage },
];

export function getRoute(path) {
  return routeDefinitions.find((route) => route.path === path) ?? null;
}

export function getPage(path) {
  return getRoute(path)?.page ?? getRoute("*").page;
}

export function getPrimaryNavItems() {
  return routeDefinitions
    .filter((route) => route.navLabel)
    .map((route) => ({
      href: route.path,
      label: route.navLabel,
    }));
}

export function getSubnavItems(path) {
  const activeRoute = getRoute(path) ?? getRoute("/");
  const activeSection = activeRoute?.section ?? "home";

  return routeDefinitions
    .filter((route) => route.section === activeSection && route.subnavLabel)
    .map((route) => ({
      href: route.path,
      label: route.subnavLabel,
    }));
}

export function isProtectedPath(path) {
  return Boolean(getRoute(path)?.requiresAuth);
}
