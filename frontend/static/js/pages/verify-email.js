import { verifyEmail } from "../services/api.js";
import { loadTemplate } from "../services/template.js";


export async function VerifyEmailPage({ navigate, searchParams } = {}) {
  const section = await loadTemplate("/static/pages/verify-email.html");
  const message = section.querySelector("[data-message]");
  const token = searchParams?.get("token");

  if (!token) {
    message.className = "message error";
    message.textContent = "인증 토큰이 없습니다.";
    return section;
  }

  try {
    await verifyEmail({ token });
    navigate?.("/login?verified=1");
  } catch (error) {
    message.className = "message error";
    message.textContent = error.message;
  }

  return section;
}
