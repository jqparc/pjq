import { getAuthUser } from "./auth.js";
import { getPrimaryNavItems, getSubnavItems } from "./routes.js";


export function renderHeader({ path }) {
  const user = getAuthUser();

  renderAccountLinks(user);
  renderPrimaryNav({ path, user });
  renderSubnav({ path, user });
}

function renderAccountLinks(user) {
  const authLinks = document.querySelector(".auth-links");
  if (!authLinks) return;

  authLinks.innerHTML = "";

  if (!user) {
    authLinks.append(
      createHeaderLink({ href: "/login", label: "로그인" }),
      createHeaderLink({
        className: "button-link",
        href: "/signup",
        label: "회원가입",
      }),
    );
    return;
  }

  const name = document.createElement("span");
  name.className = "account-name";
  name.textContent = `${user.name}님`;

  const logoutButton = document.createElement("button");
  logoutButton.className = "button secondary";
  logoutButton.dataset.logout = "";
  logoutButton.type = "button";
  logoutButton.textContent = "로그아웃";

  authLinks.append(name, logoutButton);
}

function renderPrimaryNav({ path, user }) {
  const nav = document.querySelector(".nav");
  if (!nav) return;

  nav.innerHTML = "";
  nav.hidden = !user;

  if (!user) return;

  for (const item of getPrimaryNavItems()) {
    nav.append(createHeaderLink({
      ...item,
      isActive: isPrimaryNavActive({ href: item.href, path }),
    }));
  }
}

function renderSubnav({ path, user }) {
  const subnav = document.querySelector(".subnav");
  if (!subnav) return;

  subnav.innerHTML = "";
  subnav.hidden = !user;

  if (!user) return;

  for (const item of getSubnavItems(path)) {
    subnav.append(createHeaderLink({
      ...item,
      isActive: item.href === path,
    }));
  }
}

function createHeaderLink({ className, href, isActive = false, label }) {
  const link = document.createElement("a");
  const classNames = [className, isActive ? "is-active" : ""].filter(Boolean);

  if (classNames.length) {
    link.className = classNames.join(" ");
  }

  if (isActive) {
    link.setAttribute("aria-current", "page");
  }
  link.dataset.link = "";
  link.href = href;
  link.textContent = label;
  return link;
}

function isPrimaryNavActive({ href, path }) {
  return path === href || (href !== "/" && path.startsWith(`${href}/`));
}
