import { login, resendVerification } from "../services/api.js";
import { handleFormSubmit, runWithButtonLock } from "../services/form.js";
import { loadTemplate } from "../services/template.js";


export async function LoginPage({ navigate, onAuthChange, searchParams } = {}) {
  const section = await loadTemplate("/static/pages/login.html");
  const form = section.querySelector("[data-login-form]");
  const message = section.querySelector("[data-message]");
  const emailInput = form.querySelector("input[name='email']");
  const resendButton = section.querySelector("[data-resend-verification]");

  if (searchParams?.get("email")) {
    emailInput.value = searchParams.get("email");
  }

  if (searchParams?.get("registered") === "1") {
    message.className = "message success";
    message.textContent = "가입이 완료되었습니다. 이메일 인증 후 로그인하세요.";
  }

  if (searchParams?.get("verified") === "1") {
    message.className = "message success";
    message.textContent = "이메일 인증이 완료되었습니다. 로그인할 수 있습니다.";
  }

  if (searchParams?.get("reset") === "1") {
    message.className = "message success";
    message.textContent = "비밀번호가 변경되었습니다. 새 비밀번호로 로그인하세요.";
  }

  if (searchParams?.get("changed") === "1") {
    message.className = "message success";
    message.textContent = "비밀번호가 변경되었습니다. 다시 로그인하세요.";
  }

  handleFormSubmit(form, async (formData) => {
    message.className = "message";
    message.textContent = "로그인 중입니다.";

    try {
      const result = await login({
        email: formData.get("email"),
        password: formData.get("password"),
      });

      onAuthChange?.(result.user);
      navigate?.("/");
    } catch (error) {
      message.className = "message error";
      message.textContent = error.message;
    }
  });

  resendButton.addEventListener("click", async () => {
    await runWithButtonLock(resendButton, async () => {
      message.className = "message";
      message.textContent = "인증 메일을 요청하고 있습니다.";

      try {
        await resendVerification({ email: emailInput.value });
        message.className = "message success";
        message.textContent = "계정에 인증이 필요하면 이메일이 발송됩니다.";
      } catch (error) {
        message.className = "message error";
        message.textContent = error.message;
      }
    });
  });

  return section;
}
