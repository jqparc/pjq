import { loadTemplate } from "../services/template.js";


export function NotFoundPage() {
  return loadTemplate("/static/pages/not-found.html");
}
