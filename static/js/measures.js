// Slider live display (fallback for browsers where oninput doesn't fire inline)
document.addEventListener("DOMContentLoaded", () => {
  const slider = document.getElementById("correctness-slider");
  const display = document.getElementById("correctness-val");
  if (slider && display) {
    slider.addEventListener("input", () => {
      display.textContent = slider.value + "%";
    });
  }

  // Highlight selected choice option
  document.querySelectorAll(".choice-option input[type='radio']").forEach((radio) => {
    radio.addEventListener("change", () => {
      document.querySelectorAll(".choice-option").forEach((el) => {
        el.style.borderColor = "";
        el.style.background = "";
      });
      if (radio.checked) {
        const parent = radio.closest(".choice-option");
        parent.style.borderColor = "var(--color-primary)";
        parent.style.background = "#eff6ff";
      }
    });
  });
});
