import { resolveWsBaseUrl } from "./apiBase";

export function createLogsStream({
  targetIp,
  serviceName,
  onData,
  onOpen,
  onClose,
  onError
}) {
  const params = new URLSearchParams({
    target_ip: targetIp,
    service_name: serviceName
  });

  const socket = new WebSocket(
    `${resolveWsBaseUrl()}/dashboard/services/logs/?${params.toString()}`
  );

  let streamErrorMessage = null;

  socket.onopen = () => {
    onOpen?.();
  };

  socket.onmessage = (event) => {
    try {
      const parsed = JSON.parse(event.data);

      if (parsed?.status === "error" || parsed?.errors || parsed?.error) {
        streamErrorMessage = parsed.message || parsed.errors || parsed.error || "Log stream error.";
      }

      onData?.(parsed);
    } catch (err) {
      onError?.({
        type: "parse",
        message: err.message,
        raw: event.data
      });
    }
  };

  socket.onerror = (event) => {
    if (streamErrorMessage) return;
    onError?.({
      type: "transport",
      message: "WebSocket transport error.",
      raw: event
    });
  };

  socket.onclose = (event) => {
    onClose?.({
      code: event.code,
      reason: streamErrorMessage || event.reason || "Log stream closed.",
      wasClean: event.wasClean,
      isStreamError: !!streamErrorMessage
    });
  };

  return {
    close: () => {
      socket.close();
    }
  };
}
