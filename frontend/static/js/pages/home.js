import { loadTemplate } from "../services/template.js";


export function HomePage() {
  return loadTemplate("/static/pages/home.html");
}
