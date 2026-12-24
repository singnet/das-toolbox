export const MAX_LOG_ITEMS = 500;

const LOG_LEVEL_PATTERN = /\|\s*(DEBUG|INFO|WARN(?:ING)?|ERROR|CRITICAL|FATAL)\s*\|/i;

export function appendLogItem(items, item, maxItems = MAX_LOG_ITEMS) {
  if (items.length >= maxItems) {
    return [...items.slice(1), item];
  }

  return [...items, item];
}

export function normalizeLogEvent(payload, sequence) {
  if (!payload || typeof payload !== "object") {
    return {
      id: sequence,
      service: "",
      status: "info",
      message: payload == null ? "" : String(payload),
      timestamp: "",
      containerName: "",
      action: ""
    };
  }

  const container = payload.details?.container;

  return {
    id: sequence,
    service: payload.service ? String(payload.service) : "",
    status: payload.status ? String(payload.status).trim().toLowerCase() : "info",
    message: payload.message == null ? "" : String(payload.message),
    timestamp: payload.timestamp ? String(payload.timestamp) : "",
    containerName: container?.name ? String(container.name) : "",
    action: payload.action ? String(payload.action) : ""
  };
}

export function formatLogTimestamp(value) {
  if (!value) return "";
  return String(value).replace("T", " ").replace(/Z$/, "");
}

export function extractLogLevel(message, status) {
  if (status === "error") return "error";

  const match = String(message || "").match(LOG_LEVEL_PATTERN);
  if (!match) {
    return status === "warning" ? "warning" : "info";
  }

  const level = match[1].toLowerCase();
  if (level.startsWith("warn")) return "warning";
  if (level === "critical" || level === "fatal" || level === "error") return "error";
  if (level === "debug") return "debug";
  return "info";
}

export function resolveLogSourceLabel(entry, fallbackServiceName) {
  if (entry.containerName) return entry.containerName;
  if (entry.service) return entry.service;
  if (fallbackServiceName) return fallbackServiceName;
  return "container";
}
