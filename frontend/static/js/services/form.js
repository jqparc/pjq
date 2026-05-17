export function handleFormSubmit(form, handler) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (form.dataset.submitting === "true") return;

    setSubmitting(form, true);
    try {
      await handler(new FormData(form), event);
    } finally {
      setSubmitting(form, false);
    }
  });
}


export async function runWithButtonLock(button, handler) {
  if (button.disabled) return;

  button.disabled = true;
  try {
    await handler();
  } finally {
    button.disabled = false;
  }
}


function setSubmitting(form, isSubmitting) {
  form.dataset.submitting = String(isSubmitting);

  for (const control of form.querySelectorAll("button, input[type='submit']")) {
    control.disabled = isSubmitting;
  }
}
