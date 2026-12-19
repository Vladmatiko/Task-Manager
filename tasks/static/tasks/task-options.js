for (const section of document.querySelectorAll("[data-task-option]")) {
  const button = section.querySelector("button");
  const input = section.querySelector("input");
  const feedback = section.querySelector("[data-option-feedback]");
  const form = section.closest("form");
  const fieldName = section.dataset.select;
  const group = form.querySelector(`[data-option-group="${fieldName}"]`);
  const select = form.querySelector(`select[name="${fieldName}"]`);

  function selectOption(result) {
    const value = String(result.id);
    if (group) {
      let checkbox = Array.from(group.querySelectorAll("input")).find(item => item.value === value);
      if (!checkbox) {
        const label = document.createElement("label");
        label.className = "choice-tile";
        checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.name = fieldName;
        checkbox.value = value;
        const caption = document.createElement("span");
        caption.textContent = result.name;
        label.append(checkbox, caption);
        group.querySelector(".choice-empty")?.remove();
        group.append(label);
      }
      checkbox.checked = true;
      return;
    }
    let option = Array.from(select.options).find(item => item.value === value);
    if (!option) {
      option = new Option(result.name, value);
      select.add(option);
    }
    option.selected = true;
  }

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

      selectOption(result);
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
