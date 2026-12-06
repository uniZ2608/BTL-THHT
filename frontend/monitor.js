(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const names = {academic: "Academic API", finance: "Finance API"};
  const failures = {timeout: "Quá thời gian chờ", unavailable: "Không kết nối được", http_error: "Phản hồi lỗi", invalid_response: "JSON không hợp lệ", invalid_contract: "Dữ liệu không đúng cấu trúc"};
  const date = value => new Date(value).toLocaleString("vi-VN");
  function showDetail(trace) {
    const box = el("div", "trace-box");
    box.append(el("h4", "", `Mã yêu cầu: ${trace.id}`));
    const steps = [{service: "portal", status: trace.portal_status, duration_ms: trace.duration_ms}, ...trace.steps];
    steps.forEach(step => {
      const row = el("div", "trace-step");
      const title = step.service === "portal" ? "Portal · kết quả tổng hợp" : names[step.service];
      row.append(el("strong", "", title), el("span", "", `${step.failure ? failures[step.failure] || step.failure : `HTTP ${step.status}`} · ${step.duration_ms} ms`));
      box.append(row);
    });
    if (!trace.steps.some(s => s.service === "finance")) box.append(el("p", "caption", "Finance không được gọi trong yêu cầu này."));
    byId("trace-detail").replaceChildren(box);
  }
  async function health() {
    const list = byId("health-list");
    try {
      const response = await fetch("/api/integration/health");
      if (!response.ok) throw new Error();
      const data = await response.json();
      list.replaceChildren();
      for (const key of ["academic", "finance"]) {
        const service = data.services[key];
        const row = el("div", "health-row");
        const label = el("div", "health-name");
        label.append(el("strong", "", names[key]), el("small", "", `${service.duration_ms} ms · kiểm tra /health`));
        row.append(el("div", "health-icon", key === "academic" ? "AC" : "FI"), label,
          el("span", service.available ? "health-state" : "health-state offline", service.available ? "● Hoạt động" : "● Không phản hồi"));
        list.append(row);
      }
      byId("health-time").textContent = `Kiểm tra lúc ${date(data.checked_at)}. Không đảm bảo mọi chức năng hoạt động.`;
    } catch {
      list.replaceChildren(el("p", "muted", "Không thể kiểm tra kết nối. Vui lòng thử lại."));
    }
  }
  async function traces() {
    const list = byId("trace-list");
    try {
      const response = await fetch("/api/integration/traces");
      if (!response.ok) throw new Error();
      const data = await response.json();
      list.replaceChildren();
      if (!data.traces.length) list.append(el("p", "muted", "Chưa có yêu cầu nào. Hãy thử tra cứu sinh viên."));
      data.traces.forEach(trace => {
        const row = el("button", "trace-row"); row.type = "button";
        const left = el("span");
        left.append(el("strong", "", trace.student_id), el("small", "", `${date(trace.created_at)} · ${trace.id.slice(0, 8)}`));
        const failed = trace.portal_status >= 400 || trace.steps.some(step => step.failure);
        const right = el("span", "trace-meta");
        right.append(el("span", failed ? "health-state offline" : "health-state", failed ? "Có lỗi" : "Thành công"), el("small", "", `${trace.duration_ms} ms · Xem chi tiết →`));
        row.append(left, right); row.addEventListener("click", () => showDetail(trace)); list.append(row);
      });
    } catch {
      list.replaceChildren(el("p", "muted", "Không thể tải nhật ký tích hợp."));
    }
  }
  function refresh() { health(); traces(); }
  byId("refresh-monitor").addEventListener("click", refresh);
  window.addEventListener("portal-search-complete", traces);
  refresh();
})();
