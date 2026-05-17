import { requestPasswordReset } from "../services/api.js";
import { handleFormSubmit } from "../services/form.js";
import { loadTemplate } from "../services/template.js";


export async function ForgotPasswordPage() {
  const section = await loadTemplate("/static/pages/forgot-password.html");
  const form = section.querySelector("[data-forgot-password-form]");
  const message = section.querySelector("[data-message]");

  handleFormSubmit(form, async (formData) => {
    message.className = "message";
    message.textContent = "요청을 처리하고 있습니다.";

    try {
      await requestPasswordReset({ email: formData.get("email") });
      message.className = "message success";
      message.textContent = "계정이 존재하면 재설정 이메일이 발송됩니다.";
    } catch (error) {
      message.className = "message error";
      message.textContent = error.message;
    }
  });

  return section;
}
