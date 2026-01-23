const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function apiCall(endpoint, body = null) {
    const init = {
        method: body ? "POST" : "GET",
        headers: { "Content-Type": "application/json" },
    };
    if (body) init.body = JSON.stringify(body);
    const res = await fetch(`${API_BASE}${endpoint}`, init);
    if (!res.ok) throw new Error(`HTTP ${res.status} at ${endpoint}`);
    return res.json();
}