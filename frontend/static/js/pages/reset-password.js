import { confirmPasswordReset } from "../services/api.js";
import { handleFormSubmit } from "../services/form.js";
import { loadTemplate } from "../services/template.js";


export async function ResetPasswordPage({ navigate, searchParams } = {}) {
  const section = await loadTemplate("/static/pages/reset-password.html");
  const form = section.querySelector("[data-reset-password-form]");
  const message = section.querySelector("[data-message]");
  const token = searchParams?.get("token");

  if (!token) {
    form.hidden = true;
    message.className = "message error";
    message.textContent = "재설정 토큰이 없습니다.";
    return section;
  }

  handleFormSubmit(form, async (formData) => {
    message.className = "message";
    message.textContent = "비밀번호를 변경하고 있습니다.";

    try {
      await confirmPasswordReset({
        token,
        password: formData.get("password"),
      });
      navigate?.("/login?reset=1");
    } catch (error) {
      message.className = "message error";
      message.textContent = error.message;
    }
  });

  return section;
}
