import { changePassword } from "../services/api.js";
import { handleFormSubmit } from "../services/form.js";
import { loadTemplate } from "../services/template.js";


export async function ChangePasswordPage({ navigate } = {}) {
  const section = await loadTemplate("/static/pages/change-password.html");
  const form = section.querySelector("[data-change-password-form]");
  const message = section.querySelector("[data-message]");

  handleFormSubmit(form, async (formData) => {
    message.className = "message";
    message.textContent = "비밀번호를 변경하고 있습니다.";

    try {
      await changePassword({
        currentPassword: formData.get("currentPassword"),
        newPassword: formData.get("newPassword"),
      });
      navigate?.("/login?changed=1");
    } catch (error) {
      message.className = "message error";
      message.textContent = error.message;
    }
  });

  return section;
}
