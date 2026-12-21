import { useEffect, useRef, useState } from "react";
import { createLogsStream } from "../../../api/LogsStreamService";
import { appendLogItem, MAX_LOG_ITEMS, normalizeLogEvent } from "./serviceLogs";

function resolveTarget(targetIp, serviceName) {
  return {
    host: (targetIp || "").trim(),
    service: (serviceName || "").trim()
  };
}

function targetKey(host, service) {
  return `${host}\0${service}`;
}

function initialStatus(host, service) {
  return host && service ? "connecting" : "idle";
}

export function useServiceLogs(targetIp, serviceName) {
  const { host, service } = resolveTarget(targetIp, serviceName);
  const currentKey = targetKey(host, service);

  const [activeKey, setActiveKey] = useState(currentKey);
  const [logs, setLogs] = useState([]);
  const [connectionStatus, setConnectionStatus] = useState(() => initialStatus(host, service));
  const [streamError, setStreamError] = useState(null);

  const sequenceRef = useRef(0);
  const intentionalCloseRef = useRef(false);

  if (activeKey !== currentKey) {
    setActiveKey(currentKey);
    setLogs([]);
    setStreamError(null);
    setConnectionStatus(initialStatus(host, service));
  }

  useEffect(() => {
    sequenceRef.current = 0;
    intentionalCloseRef.current = false;

    if (!host || !service) {
      return undefined;
    }

    let active = true;

    const stream = createLogsStream({
      targetIp: host,
      serviceName: service,
      onOpen: () => {
        if (!active) return;
        setConnectionStatus("live");
      },
      onData: (payload) => {
        if (!active) return;

        sequenceRef.current += 1;
        const entry = normalizeLogEvent(payload, sequenceRef.current);

        setLogs((previous) => appendLogItem(previous, entry, MAX_LOG_ITEMS));

        if (entry.status === "error") {
          setStreamError(entry.message || "Log stream error.");
          setConnectionStatus("error");
        }
      },
      onError: (error) => {
        if (!active) return;
        setStreamError(error.message);
        setConnectionStatus("error");
      },
      onClose: (event) => {
        if (!active) return;

        if (intentionalCloseRef.current) {
          setConnectionStatus("closed");
          return;
        }

        if (event.isStreamError) {
          setStreamError((current) => current || event.reason);
          setConnectionStatus("error");
          return;
        }

        setConnectionStatus((current) => (current === "error" ? current : "closed"));
      }
    });

    return () => {
      active = false;
      intentionalCloseRef.current = true;
      stream.close();
    };
  }, [host, service]);

  return {
    logs,
    connectionStatus,
    streamError,
    maxItems: MAX_LOG_ITEMS
  };
}
