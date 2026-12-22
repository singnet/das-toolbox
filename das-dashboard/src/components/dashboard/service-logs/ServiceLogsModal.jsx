import CloseIcon from "@mui/icons-material/Close";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  IconButton
} from "@mui/material";
import { palette } from "../../../pages/setup_das/SetupDasStyled";
import ServiceLogsViewer from "./ServiceLogsViewer";

export function ServiceLogsModal({
  open,
  onClose,
  targetIp,
  serviceName,
  serviceLabel
}) {
  return (
    <Dialog
      open={open}
      onClose={onClose}
      fullWidth
      maxWidth="lg"
      slotProps={{
        paper: {
          sx: {
            borderRadius: 2,
            overflow: "hidden",
            backgroundColor: palette.background
          }
        }
      }}
    >
      <DialogTitle
        sx={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 2,
          pr: 1.5,
          fontSize: 16,
          fontWeight: 600,
          color: palette.textPrimary,
          backgroundColor: palette.surface
        }}
      >
        Service activity
        <IconButton aria-label="Close" onClick={onClose} size="small">
          <CloseIcon fontSize="small" />
        </IconButton>
      </DialogTitle>

      <DialogContent
        sx={{
          p: 2,
          height: "70vh",
          backgroundColor: palette.background
        }}
      >
        {open ? (
          <ServiceLogsViewer
            targetIp={targetIp}
            serviceName={serviceName}
            title={serviceLabel || "Service logs"}
          />
        ) : null}
      </DialogContent>
    </Dialog>
  );
}

export default ServiceLogsModal;
