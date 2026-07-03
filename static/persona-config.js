const PERSONA_QUESTIONS = {
  internal: [
    "What is the current guarantee fee structure under CGS-I?",
    "How many Member Lending Institutions does CGTMSE have?",
    "Summarize the changes in the most recent circular",
    "What is CGTMSE's claim settlement track record?",
    "Compare CGS-I and CGS-II coverage percentages",
    "What is the NPA rate trend over the last few years?",
  ],
  mli: [
    "What is the guarantee fee for a 50 lakh loan under CGS-I?",
    "What documents are needed for MLI registration under CGS-II?",
    "What is the claim lodgement process and timeline?",
    "Which NBFCs are registered as MLIs under CGS-II?",
    "What is the extent of guarantee cover for my portfolio?",
    "How is the Annual Guarantee Fee (AGF) calculated?",
  ],
  sales: [
    "How do I pitch CGS-II vs CGS-I to a prospective NBFC?",
    "What's the key differentiator of CGSCL for co-lending partners?",
    "What guarantee coverage can I promise a women-owned business?",
    "Give me a one-line summary of every scheme we offer",
    "What objections come up about guarantee fees, and how do I answer them?",
    "Which scheme fits a small manufacturer looking for a ₹2 Cr loan?",
  ],
  customer: [
    "Can my small business get a loan guarantee without collateral?",
    "What is CGTMSE and how does it help me get a loan?",
    "Is there extra support if I'm a woman entrepreneur?",
    "Which banks can offer me a CGTMSE-backed loan?",
    "Do I need to pay anything extra for this guarantee?",
    "What documents do I need to apply?",
  ],
};

document.addEventListener("DOMContentLoaded", () => {
  // Persona switcher dropdown
  const switcher = document.querySelector(".persona-switcher");
  if (switcher) {
    const btn = switcher.querySelector(".persona-switcher-btn");
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      switcher.classList.toggle("open");
    });
    document.addEventListener("click", () => switcher.classList.remove("open"));
  }

  // Dark mode toggle (low priority, best-effort)
  const themeBtn = document.getElementById("theme-toggle-btn");
  if (themeBtn) {
    const apply = (mode) => {
      document.body.classList.toggle("theme-dark", mode === "dark");
      themeBtn.textContent = mode === "dark" ? "☀" : "☽";
      localStorage.setItem("cg-theme", mode);
    };
    themeBtn.addEventListener("click", () => {
      const next = document.body.classList.contains("theme-dark") ? "light" : "dark";
      apply(next);
    });
    apply(localStorage.getItem("cg-theme") || "light");
  }
});
