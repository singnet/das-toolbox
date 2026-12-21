import { useEffect, useRef } from "react";
import {
  extractLogLevel,
  formatLogTimestamp,
  resolveLogSourceLabel
} from "./serviceLogs";
import { useServiceLogs } from "./useServiceLogs";
import {
  LogLine,
  LogLineBody,
  LogLineNumber,
  LogMessage,
  LogSource,
  LogsBanner,
  LogsCountLabel,
  LogsEmptyState,
  LogsErrorBar,
  LogsPane,
  LogsStatusChip,
  LogsStatusDot,
  LogsViewerHeader,
  LogsViewerHeaderActions,
  LogsViewerMeta,
  LogsViewerRoot,
  LogsViewerTitle,
  LogsViewerTitleBlock,
  LogTimestamp
} from "./servicelogsviewer.styled";

const STATUS_LABELS = {
  idle: "Idle",
  connecting: "Connecting",
  live: "Live",
  closed: "Closed",
  error: "Error"
};

function statusLabel(status) {
  return STATUS_LABELS[status] || STATUS_LABELS.idle;
}

export function ServiceLogsViewer({
  targetIp,
  serviceName,
  title = "Service logs"
}) {
  const { logs, connectionStatus, streamError, maxItems } = useServiceLogs(
    targetIp,
    serviceName
  );

  const paneRef = useRef(null);
  const stickToBottomRef = useRef(true);

  function handleScroll() {
    const pane = paneRef.current;
    if (!pane) return;

    const distanceFromBottom = pane.scrollHeight - pane.scrollTop - pane.clientHeight;
    stickToBottomRef.current = distanceFromBottom < 40;
  }

  useEffect(() => {
    if (!stickToBottomRef.current) return;

    const pane = paneRef.current;
    if (!pane) return;

    pane.scrollTop = pane.scrollHeight;
  }, [logs]);

  const hostLabel = (targetIp || "").trim();
  const serviceLabel = (serviceName || "").trim();
  const metaLabel = [serviceLabel, hostLabel].filter(Boolean).join(" · ") || "Waiting for a service target";
  const hasTarget = Boolean(hostLabel && serviceLabel);

  return (
    <LogsViewerRoot>
      <LogsViewerHeader>
        <LogsViewerTitleBlock>
          <LogsViewerTitle>{title}</LogsViewerTitle>
          <LogsViewerMeta>{metaLabel}</LogsViewerMeta>
        </LogsViewerTitleBlock>

        <LogsViewerHeaderActions>
          <LogsCountLabel>
            {logs.length} / {maxItems}
          </LogsCountLabel>
          <LogsStatusChip tone={connectionStatus}>
            <LogsStatusDot tone={connectionStatus} />
            {statusLabel(connectionStatus)}
          </LogsStatusChip>
        </LogsViewerHeaderActions>
      </LogsViewerHeader>

      <LogsPane
        ref={paneRef}
        onScroll={handleScroll}
        role="log"
        aria-live="polite"
        aria-relevant="additions"
      >
        <LogsBanner>No previous logs</LogsBanner>

        {!hasTarget ? (
          <LogsEmptyState>Provide targetIp and serviceName to stream logs.</LogsEmptyState>
        ) : logs.length === 0 ? (
          <LogsEmptyState>
            {connectionStatus === "connecting"
              ? "Waiting for log stream..."
              : "Waiting for container logs..."}
          </LogsEmptyState>
        ) : (
          logs.map((entry) => {
            const level = extractLogLevel(entry.message, entry.status);
            const source = resolveLogSourceLabel(entry, serviceLabel);
            const timestamp = formatLogTimestamp(entry.timestamp);

            return (
              <LogLine key={entry.id} level={level}>
                <LogLineNumber>{entry.id}</LogLineNumber>
                <LogLineBody>
                  <LogSource>[{source}]</LogSource>
                  {" "}
                  {timestamp ? (
                    <>
                      <LogTimestamp>{timestamp}</LogTimestamp>
                      {" "}
                    </>
                  ) : null}
                  <LogMessage level={level}>{entry.message}</LogMessage>
                </LogLineBody>
              </LogLine>
            );
          })
        )}
      </LogsPane>

      {streamError ? <LogsErrorBar>{streamError}</LogsErrorBar> : null}
    </LogsViewerRoot>
  );
}

export default ServiceLogsViewer;
