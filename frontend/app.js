(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const form = $("search-form");
  let latestRequest = 0;
  let controller = null;
  const show = (id, visible) => $(id).classList.toggle("hidden", !visible);
  const set = (id, value) => { $(id).textContent = value; };
  const money = (value) => `${new Intl.NumberFormat("vi-VN").format(value)} đ`;

  function renderStudent(student) {
    for (const [id, field] of Object.entries({
      "st-id": "student_id", "st-name": "full_name", "st-class": "class_name",
      "st-major": "major", "st-faculty": "faculty", "st-year": "academic_year",
      "st-email": "email", "st-status": "status"
    })) set(id, student[field]);
  }

  function renderFinance(result) {
    const available = result.finance_status === "available" && result.finance;
    show("finance-warning", !available);
    show("finance-content", !!available);
    if (!available) {
      set("finance-warning-message", result.finance_message || "Chưa lấy được thông tin học phí.");
      return;
    }
    const data = result.finance;
    set("fin-total", money(data.total));
    set("fin-paid", money(data.paid));
    set("fin-debt", money(data.debt));
    const body = $("fin-items-body");
    body.replaceChildren();
    for (const item of data.items) {
      const row = document.createElement("tr");
      for (const value of [item.semester, item.name, money(item.amount), money(item.paid), item.status]) {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.appendChild(cell);
      }
      body.appendChild(row);
    }
    show("fin-table-wrapper", data.items.length > 0);
    show("fin-empty-msg", data.items.length === 0);
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const requestNumber = ++latestRequest;
    if (controller) controller.abort();
    controller = new AbortController();
    const code = $("student-id-input").value.trim().toUpperCase();
    show("empty-box", false);
    show("error-box", false);
    show("result-section", false);
    show("loading-box", false);
    if (!/^[A-Z0-9]{4,15}$/.test(code)) {
      set("error-message", "Mã sinh viên cần 4–15 ký tự, chỉ gồm chữ cái A-Z và số 0-9.");
      show("error-box", true);
      return;
    }
    show("loading-box", true);
    try {
      const response = await fetch(`/api/student-overview/${encodeURIComponent(code)}`, { signal: controller.signal });
      const result = await response.json();
      if (requestNumber !== latestRequest) return;
      if (!response.ok) throw new Error(result.message || "Không thể tra cứu thông tin.");
      renderStudent(result.student);
      renderFinance(result);
      show("result-section", true);
    } catch (err) {
      if (requestNumber !== latestRequest || err.name === "AbortError") return;
      set("error-message", err.name === "TypeError" ? "Không thể kết nối đến Portal. Vui lòng thử lại." : (err.message || "Không thể tra cứu thông tin."));
      show("error-box", true);
    } finally {
      if (requestNumber === latestRequest) show("loading-box", false);
      if (typeof window !== "undefined") window.dispatchEvent(new Event("portal-search-complete"));
    }
  });
})();
