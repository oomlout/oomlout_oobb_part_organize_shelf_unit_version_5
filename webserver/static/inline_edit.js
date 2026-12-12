(() => {
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
  let pendingUpdates = Promise.resolve();

  function updateManualYaml(text) {
    const yaml = document.querySelector("[data-manual-yaml]");
    const empty = document.querySelector("[data-manual-empty]");
    if (yaml) {
      yaml.textContent = text;
      yaml.hidden = !text;
    }
    if (empty) {
      empty.hidden = Boolean(text);
    }
  }

  for (const field of document.querySelectorAll("[data-inline-field]")) {
    const view = field.querySelector("[data-inline-view]");
    const display = field.querySelector("[data-inline-value]");
    const editor = field.querySelector("[data-inline-editor]");
    const input = field.querySelector("[data-inline-input]");
    const saveButton = field.querySelector("[data-inline-save]");
    const cancelButton = field.querySelector("[data-inline-cancel]");
    const feedback = field.querySelector("[data-inline-status]");
    const isSwitch = field.dataset.control === "boolean";
    const isSelect = field.dataset.control === "select";
    let saving = false;

    function showStatus(message, state = "") {
      feedback.textContent = message;
      feedback.dataset.state = state;
    }

    function finish() {
      view.hidden = false;
      view.focus();
      editor.hidden = true;
    }

    function setSaving(active) {
      saving = active;
      editor.setAttribute("aria-busy", String(active));
      input.disabled = active;
      saveButton.disabled = active;
      cancelButton.disabled = active;
    }

    view.addEventListener("click", () => {
      if (isSwitch) {
        input.checked = field.dataset.value === "true";
      } else {
        input.value = field.dataset.value;
      }
      delete input.dataset.changed;
      input.removeAttribute("aria-invalid");
      showStatus("");
      editor.hidden = false;
      view.hidden = true;
      input.focus();
      if (input.type === "text") {
        input.select();
      }
    });

    cancelButton.addEventListener("click", () => {
      showStatus("");
      finish();
    });

    function save() {
      if (saving || !input.reportValidity()) {
        return;
      }
      const value = isSwitch ? input.checked : input.value;
      const original = field.dataset.value;
      if (String(value) === original || (value === "" && original && !input.dataset.changed)) {
        showStatus("");
        finish();
        return;
      }

      showStatus("Saving…");
      input.removeAttribute("aria-invalid");
      setSaving(true);
      pendingUpdates = pendingUpdates.then(async () => {
        try {
          const response = await fetch(field.dataset.endpoint, {
            method: "PATCH",
            headers: {
              "Content-Type": "application/json",
              "Accept": "application/json",
              "X-CSRF-Token": csrfToken,
            },
            body: JSON.stringify({ field: field.dataset.field, value }),
          });
          const result = await response.json();
          if (!response.ok) {
            throw new Error(result.error || "Could not save this value.");
          }
          field.dataset.value = result.value;
          display.toggleAttribute("data-empty", !result.value);
          if (!result.value) {
            display.textContent = field.dataset.emptyLabel;
          } else if (isSwitch) {
            display.textContent = result.value === "true" ? "On" : "Off";
          } else if (isSelect) {
            display.textContent = Array.from(input.options).find((option) => option.value === result.value)?.label || result.value;
          } else {
            display.textContent = result.value;
          }
          display.title = display.textContent;
          view.setAttribute("aria-label", field.dataset.editLabel + " — " + display.textContent);
          updateManualYaml(result.manual_yaml);
          showStatus("Saved", "saved");
          if (editor.contains(document.activeElement) || document.activeElement === document.body) {
            finish();
          } else {
            view.hidden = false;
            editor.hidden = true;
          }
        } catch (error) {
          const message = error instanceof SyntaxError ? "Could not save this value." : error.message;
          showStatus(message, "error");
          input.setAttribute("aria-invalid", "true");
          if (document.activeElement === document.body) {
            input.disabled = false;
            input.focus();
          }
        } finally {
          setSaving(false);
        }
      });
    }

    saveButton.addEventListener("click", save);
    input.addEventListener("input", () => {
      input.dataset.changed = "true";
      input.removeAttribute("aria-invalid");
      showStatus("");
    });
    editor.addEventListener("keydown", (event) => {
      if (event.isComposing || saving) {
        return;
      }
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        cancelButton.click();
      } else if (event.key === "Enter" && event.target === input && !event.shiftKey) {
        event.preventDefault();
        save();
      }
    });
  }
})();

