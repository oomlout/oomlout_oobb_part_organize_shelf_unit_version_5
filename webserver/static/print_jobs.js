(() => {
  const activeJobs = new Map();
  const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function show(entry, label, message, state = "") {
    entry.textContent = label + " — " + message;
    entry.dataset.state = state;
  }

  async function follow(job, entry, label) {
    const end = Date.now() + 300000;
    let consecutiveErrors = 0;
    while (Date.now() < end) {
      const { number, state } = job;
      if (state === "failed") {
        show(entry, label, "Job #" + number + " failed. " + (job.error || ""), "error");
        return;
      }
      if (state === "completed") {
        show(entry, label, "Job #" + number + " completed.", "success");
        return;
      }
      show(entry, label, "Job #" + number + (state === "printing" ? " is printing…" : " queued…"));
      await delay(1500);
      try {
        const response = await fetch(job.status_url, { headers: { "Accept": "application/json" }, cache: "no-store" });
        if (response.status === 404) {
          show(entry, label, "Status for job #" + number + " has expired.", "error");
          return;
        }
        if (!response.ok) {
          throw new Error();
        }
        job = { ...(await response.json()), status_url: job.status_url };
        consecutiveErrors = 0;
      } catch {
        consecutiveErrors += 1;
        if (consecutiveErrors >= 3) {
          show(entry, label, "Could not check job #" + number + ". Check the print server before submitting again.", "error");
          return;
        }
      }
    }
    show(entry, label, "Job #" + job.number + " is still pending. Check the print server before submitting again.");
  }

  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || !form.matches("[data-print-action]")) {
      return;
    }
    event.preventDefault();
    const button = form.querySelector("button");
    const feedback = form.closest("[data-print-scope]").querySelector("[data-print-feedback]");
    if (button.getAttribute("aria-disabled") === "true") {
      return;
    }
    const label = form.dataset.printLabel;
    let entry = activeJobs.get(form);
    if (!entry) {
      entry = document.createElement("li");
      activeJobs.set(form, entry);
    }
    feedback.prepend(entry);
    button.setAttribute("aria-disabled", "true");
    show(entry, label, form.hasAttribute("data-print-convert") ? "Converting SVG to PDF…" : "Submitting…");
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "Accept": "application/json" },
        body: new FormData(form),
      });
      const result = await response.json();
      if (!response.ok) {
        show(entry, label, result.error || "The print server rejected the job.", "error");
        return;
      }
      await follow(result, entry, form.closest(".part-card") ? label + " · " + result.source_name : label);
    } catch {
      show(entry, label, "Could not confirm submission. Check the print server before submitting again.", "error");
    } finally {
      button.removeAttribute("aria-disabled");
    }
  });
})();

