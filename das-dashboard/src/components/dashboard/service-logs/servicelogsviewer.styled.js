import { styled } from "@mui/material/styles";
import { Box, Typography } from "@mui/material";
import { palette } from "../../../pages/setup_das/SetupDasStyled";

export const LogsViewerRoot = styled(Box)({
  display: "flex",
  flexDirection: "column",
  width: "100%",
  minHeight: 280,
  height: "100%",
  backgroundColor: palette.surface,
  border: `1px solid ${palette.borderSubtle}`,
  borderRadius: 12,
  boxShadow: palette.shadow,
  overflow: "hidden",
  boxSizing: "border-box"
});

export const LogsViewerHeader = styled(Box)({
  display: "flex",
  alignItems: "center",
  justifyContent: "space-between",
  gap: 12,
  flexWrap: "wrap",
  flexShrink: 0,
  padding: "12px 16px",
  borderBottom: `1px solid ${palette.borderSubtle}`,
  backgroundColor: palette.surfaceMuted,
  boxSizing: "border-box"
});

export const LogsViewerTitleBlock = styled(Box)({
  display: "flex",
  flexDirection: "column",
  gap: 2,
  minWidth: 0
});

export const LogsViewerTitle = styled(Typography)({
  fontSize: 14,
  fontWeight: 600,
  color: palette.textPrimary,
  letterSpacing: "-0.01em"
});

export const LogsViewerMeta = styled(Typography)({
  fontSize: 12,
  color: palette.textSecondary,
  overflow: "hidden",
  textOverflow: "ellipsis",
  whiteSpace: "nowrap"
});

export const LogsViewerHeaderActions = styled(Box)({
  display: "flex",
  alignItems: "center",
  gap: 10,
  flexShrink: 0
});

export const LogsStatusChip = styled(Box, {
  shouldForwardProp: (prop) => prop !== "tone"
})(({ tone }) => {
  const tones = {
    idle: { color: palette.textMuted, background: palette.surface, border: palette.border },
    connecting: { color: palette.accent, background: palette.accentLight, border: palette.accentMuted },
    live: { color: "#15803d", background: "rgba(51, 230, 34, 0.12)", border: "rgba(51, 230, 34, 0.35)" },
    closed: { color: palette.textSecondary, background: palette.surface, border: palette.border },
    error: { color: palette.danger, background: "rgba(220, 38, 38, 0.08)", border: "rgba(220, 38, 38, 0.25)" }
  };
  const current = tones[tone] || tones.idle;

  return {
    display: "inline-flex",
    alignItems: "center",
    gap: 6,
    padding: "3px 8px",
    borderRadius: 999,
    border: `1px solid ${current.border}`,
    backgroundColor: current.background,
    color: current.color,
    fontSize: 11,
    fontWeight: 600,
    letterSpacing: "0.04em",
    textTransform: "uppercase"
  };
});

export const LogsStatusDot = styled("span", {
  shouldForwardProp: (prop) => prop !== "tone"
})(({ tone }) => {
  const colors = {
    idle: palette.textMuted,
    connecting: palette.accent,
    live: palette.success,
    closed: palette.textMuted,
    error: palette.danger
  };

  return {
    width: 7,
    height: 7,
    borderRadius: "50%",
    backgroundColor: colors[tone] || colors.idle,
    boxShadow: tone === "live" ? `0 0 0 3px rgba(51, 230, 34, 0.18)` : "none"
  };
});

export const LogsCountLabel = styled(Typography)({
  fontSize: 12,
  color: palette.textMuted,
  fontVariantNumeric: "tabular-nums"
});

export const LogsPane = styled(Box)({
  flex: 1,
  minHeight: 0,
  overflow: "auto",
  backgroundColor: palette.surfaceMuted,
  fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
  fontSize: 12,
  lineHeight: 1.55,
  boxSizing: "border-box"
});

export const LogsBanner = styled(Typography)({
  padding: "10px 16px 4px",
  fontSize: 12,
  fontWeight: 600,
  color: palette.textMuted,
  fontFamily: "inherit",
  textAlign: "center"
});

export const LogsEmptyState = styled(Box)({
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  minHeight: 180,
  padding: 24,
  color: palette.textMuted,
  fontSize: 13,
  fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
});

export const LogLine = styled(Box, {
  shouldForwardProp: (prop) => prop !== "level"
})(({ level }) => ({
  display: "grid",
  gridTemplateColumns: "44px minmax(0, 1fr)",
  gap: 10,
  padding: "2px 12px 2px 8px",
  backgroundColor: level === "error" ? "rgba(220, 38, 38, 0.06)" : "transparent",
  "&:hover": {
    backgroundColor: level === "error" ? "rgba(220, 38, 38, 0.1)" : palette.accentLight
  }
}));

export const LogLineNumber = styled("span")({
  color: palette.textMuted,
  textAlign: "right",
  userSelect: "none",
  fontVariantNumeric: "tabular-nums",
  paddingTop: 1
});

export const LogLineBody = styled(Box)({
  minWidth: 0,
  whiteSpace: "pre-wrap",
  wordBreak: "break-word",
  color: palette.textPrimary
});

export const LogSource = styled("span")({
  color: palette.accent,
  fontWeight: 600,
  marginRight: 8
});

export const LogTimestamp = styled("span")({
  color: palette.textSecondary,
  marginRight: 8
});

export const LogMessage = styled("span", {
  shouldForwardProp: (prop) => prop !== "level"
})(({ level }) => {
  const colors = {
    debug: palette.textSecondary,
    info: palette.textPrimary,
    warning: "#b45309",
    error: palette.danger
  };

  return {
    color: colors[level] || colors.info
  };
});

export const LogsErrorBar = styled(Box)({
  flexShrink: 0,
  padding: "8px 16px",
  borderTop: `1px solid rgba(220, 38, 38, 0.18)`,
  backgroundColor: "rgba(220, 38, 38, 0.06)",
  color: palette.danger,
  fontSize: 12
});
