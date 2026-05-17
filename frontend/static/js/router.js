export function createRouter({
  outlet,
  beforeRouteChange,
  getPageContext,
  getPage,
  onRouteChange,
}) {
  if (!outlet) {
    throw new Error("Router outlet element is required.");
  }

  let renderId = 0;

  const render = async () => {
    const currentRenderId = ++renderId;
    const path = window.location.pathname;
    const searchParams = new URLSearchParams(window.location.search);
    const guardResult = await beforeRouteChange?.({
      navigate,
      path,
      searchParams,
    });

    if (currentRenderId !== renderId) return;

    if (guardResult?.redirectTo) {
      navigate(guardResult.redirectTo, { replace: true });
      return;
    }

    const currentPath = window.location.pathname;
    const Page = getPage(currentPath);

    onRouteChange?.({
      path: currentPath,
      searchParams: new URLSearchParams(window.location.search),
    });

    outlet.innerHTML = "";
    try {
      const element = await Page({
        ...(getPageContext?.({ path: currentPath }) ?? {}),
        navigate,
        searchParams: new URLSearchParams(window.location.search),
      });

      if (currentRenderId !== renderId) return;

      outlet.append(element);
    } catch (error) {
      if (currentRenderId !== renderId) return;

      const message = document.createElement("p");
      message.className = "message error";
      message.textContent = error.message;
      outlet.append(message);
    }

    outlet.focus({ preventScroll: true });
  };

  const navigate = (url, options = {}) => {
    const nextUrl = new URL(url, window.location.origin);

    if (nextUrl.origin !== window.location.origin) {
      window.location.href = nextUrl.href;
      return;
    }

    const nextPath = `${nextUrl.pathname}${nextUrl.search}`;
    if (options.replace) {
      window.history.replaceState({}, "", nextPath);
    } else {
      window.history.pushState({}, "", nextPath);
    }
    render();
  };

  const handleDocumentClick = (event) => {
    const target = event.target instanceof Element ? event.target : null;
    const link = target?.closest("a[data-link]");
    if (!link) return;

    event.preventDefault();
    navigate(link.href);
  };

  return {
    start() {
      document.addEventListener("click", handleDocumentClick);
      window.addEventListener("popstate", render);
      render();
    },
    navigate,
  };
}
