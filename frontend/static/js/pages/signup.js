import { signup } from "../services/api.js";
import { handleFormSubmit } from "../services/form.js";
import { loadTemplate } from "../services/template.js";


export async function SignupPage({ navigate } = {}) {
  const section = await loadTemplate("/static/pages/signup.html");
  const form = section.querySelector("[data-signup-form]");
  const message = section.querySelector("[data-message]");

  handleFormSubmit(form, async (formData) => {
    message.className = "message";
    message.textContent = "가입을 처리하고 있습니다.";

    try {
      const user = await signup({
        name: formData.get("name"),
        email: formData.get("email"),
        password: formData.get("password"),
      });

      navigate?.(`/login?registered=1&email=${encodeURIComponent(user.email)}`);
    } catch (error) {
      message.className = "message error";
      message.textContent = error.message;
    }
  });

  return section;
}
