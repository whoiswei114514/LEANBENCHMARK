export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

let adminToken = "";

export function setAdminToken(value) {
  adminToken = value.trim();
  if (typeof window !== "undefined") window.dispatchEvent(new Event("leanbenchmark:credentials-changed"));
}

export function hasAdminToken() {
  return Boolean(adminToken);
}

export async function api(path, { body, method = "GET", signal } = {}) {
  const multipart = typeof FormData !== "undefined" && body instanceof FormData;
  let response;
  try {
    response = await fetch(path, {
      method,
      signal,
      credentials: "same-origin",
      cache: "no-store",
      headers: {
        ...(body !== undefined && !multipart ? { "Content-Type": "application/json" } : {}),
        ...(adminToken ? { "X-Admin-Token": adminToken } : {}),
      },
      body: body === undefined ? undefined : multipart ? body : JSON.stringify(body),
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("Cannot reach the benchmark server. Check the connection and retry.");
  }
  const text = await response.text();
  let data;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    throw new ApiError(
      response.ok ? "The server returned an invalid response." : `Request failed (${response.status}).`,
      response.status,
    );
  }
  if (!response.ok) {
    const detail = typeof data?.detail === "string" ? data.detail
      : Array.isArray(data?.detail) ? data.detail.map((item) => {
        const field = (item.loc || []).filter((part) => part !== "body").join(".");
        return `${field ? `${field}: ` : ""}${item.msg || "Invalid value"}`;
      }).join("; ")
        : `Request failed (${response.status}).`;
    throw new ApiError(detail, response.status);
  }
  return data;
}

export function settingsPayload(form) {
  const connection = (role) => ({
    base_url: form[role].base_url.trim(),
    model_id: form[role].model_id.trim(),
    ...(form[role].api_key.trim() ? { api_key: form[role].api_key.trim() } : {}),
  });
  return {
    solver: connection("solver"),
    reviewer: connection("reviewer"),
    daily_enabled: form.daily_enabled,
    daily_hour_utc: Number(form.daily_hour_utc),
    daily_per_tier: Number(form.daily_per_tier ?? 5),
    arxiv_daily_limit: Number(form.arxiv_daily_limit ?? 20),
  };
}

export async function downloadJson(path, filename) {
  const data = await api(path);
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function taskQuery(tier, status) {
  const query = new URLSearchParams();
  if (tier) query.set("tier", tier);
  if (status) query.set("status", status);
  return `/api/tasks${query.size ? `?${query}` : ""}`;
}
