const templateCache = new Map();


export async function loadTemplate(path) {
  if (!templateCache.has(path)) {
    templateCache.set(path, fetchTemplate(path));
  }

  const html = await templateCache.get(path);
  const template = document.createElement("template");
  template.innerHTML = html.trim();
  return template.content.firstElementChild;
}


async function fetchTemplate(path) {
  const response = await fetch(path);

  if (!response.ok) {
    throw new Error("화면을 불러오지 못했습니다.");
  }

  return response.text();
}

