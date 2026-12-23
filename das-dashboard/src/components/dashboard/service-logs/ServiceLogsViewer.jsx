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
  LogsEmptyState,
  LogsErrorBar,
  LogsPane,
  LogsViewerHeader,
  LogsViewerHint,
  LogsViewerMeta,
  LogsViewerRoot,
  LogsViewerTitle,
  LogsViewerTitleBlock,
  LogTimestamp
} from "./servicelogsviewer.styled";

export function ServiceLogsViewer({
  targetIp,
  serviceName,
  title = "Service logs"
}) {
  const { logs, streamError, maxItems, connectionStatus } = useServiceLogs(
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
  const hasTarget = Boolean(hostLabel && serviceLabel);

  return (
    <LogsViewerRoot>
      <LogsViewerHeader>
        <LogsViewerTitleBlock>
          <LogsViewerTitle>{title}</LogsViewerTitle>
          <LogsViewerMeta>{hostLabel || "Waiting for a service target"}</LogsViewerMeta>
        </LogsViewerTitleBlock>
        <LogsViewerHint>
          Showing last {maxItems} lines of container logs
        </LogsViewerHint>
      </LogsViewerHeader>

      <LogsPane
        ref={paneRef}
        onScroll={handleScroll}
        role="log"
        aria-live="polite"
        aria-relevant="additions"
      >
        {!hasTarget ? (
          <LogsEmptyState>Provide targetIp and serviceName to stream logs.</LogsEmptyState>
        ) : logs.length === 0 ? (
          <LogsEmptyState>
            {connectionStatus === "closed"
              ? "Log stream closed. Close and reopen this dialog to reconnect."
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
      {!streamError && connectionStatus === "closed" && logs.length > 0 ? (
        <LogsErrorBar>Log stream closed. Close and reopen this dialog to reconnect.</LogsErrorBar>
      ) : null}
    </LogsViewerRoot>
  );
}

export default ServiceLogsViewer;
