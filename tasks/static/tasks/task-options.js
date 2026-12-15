for (const section of document.querySelectorAll("[data-task-option]")) {
  const button = section.querySelector("button");
  const input = section.querySelector("input");
  const feedback = section.querySelector("[data-option-feedback]");
  const form = section.closest("form");
  const select = form.elements.namedItem(section.dataset.select);

  async function addOption() {
    button.disabled = true;
    feedback.textContent = "";
    try {
      const response = await fetch(section.dataset.url, {
        method: "POST",
        headers: {"X-CSRFToken": form.elements.csrfmiddlewaretoken.value},
        body: new URLSearchParams({name: input.value}),
      });

      if (response.status !== 400 && !response.ok) {
        throw new Error("Could not add this option. Check that you are signed in.");
      }

      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.error);
      }

      const value = String(result.id);
      let option = Array.from(select.options).find(item => item.value === value);
      if (!option) {
        option = new Option(result.name, value);
        select.add(option);
      }
      option.selected = true;
      input.value = "";
      feedback.textContent = result.name + " selected.";
    } catch (error) {
      feedback.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  }

  button.addEventListener("click", addOption);
  input.addEventListener("keydown", event => {
    if (event.key === "Enter") {
      event.preventDefault();
      if (!button.disabled) addOption();
    }
  });
}
