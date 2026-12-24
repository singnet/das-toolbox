import { useState } from "react";
import { Table, TableHead, TableRow, TableBody } from "@mui/material";
import { useDashboardContext } from "../../../global_providers/DashboardContextProvider";
import { useServerTabMetricsContext } from "../../../global_providers/ServerTabMetricsProvider";
import { stopService, restartService, startService } from "../../../../api/ServicesAPI";
import { extractApiError } from "../../../../api/APIUtils";
import { AgentRow } from "./AgentRow";
import { EmptyContent } from "./EmptyContent";
import { TableContainer, HeaderCell } from "./servicestable.styled";
import { ServerInfoHeader } from "./ServerInfoHeader";
import { useToast } from "../../../global_providers/ToastProvider";
import { serviceDisplayName, serviceRowKey } from "../../../../utils/serviceRows";
import ServiceLogsModal from "../../service-logs/ServiceLogsModal";

export function AgentTable({ machine }) {
  const { showToast } = useToast();

  const { currentMachine, currentService, setCurrentService } = useDashboardContext();
  const { hostServices } = useServerTabMetricsContext();
  const [logsTarget, setLogsTarget] = useState(null);
  const duplicateLogLabels = new Set(
    hostServices
      .map((service) => service.service_command_label)
      .filter((label, index, labels) => label && labels.indexOf(label) !== index)
  );

  const getStatusColor = (status) => {
    if (status === "running") return "success";
    if (status === "offline") return "default";
    return "error";
  };
  const getHealthStatusColor = (health) => (health === "healthy" ? "success" : "error");

  function handleSelect(serviceKey) {
    setCurrentService((current) => (current === serviceKey ? null : serviceKey));
  }

  function handleViewActivity(agent) {
    setLogsTarget({
      serviceName: agent.service_command_label,
      serviceLabel: serviceDisplayName(agent)
    });
  }

  function handleCloseLogs() {
    setLogsTarget(null);
  }

  async function handleAction(actionType, serviceKey) {
    const host = currentMachine?.serverIp || "localhost";

    try {
      if (actionType.toLowerCase() === "start") {
        showToast({ message: `Starting service ${serviceKey}...`, severity: "warning" });
        await startService(serviceKey, host);
        showToast({ message: `Service ${serviceKey} started successfully!`, severity: "success" });
        return;
      }

      if (actionType.toLowerCase() === "stop") {
        showToast({ message: `Stopping service ${serviceKey}...`, severity: "warning" });
        await stopService(serviceKey, host);
        showToast({ message: `Service ${serviceKey} stopped successfully!`, severity: "success" });
        return;
      }

      if (actionType.toLowerCase() === "restart") {
        showToast({ message: `Restarting service ${serviceKey}...`, severity: "info" });
        await restartService(serviceKey, host);
        showToast({ message: `Service ${serviceKey} restarted successfully!`, severity: "success" });
      }
    } catch (error) {
      console.error("Error while executing action:", error);
      const { message, details, severity } = extractApiError(
        error,
        `Failed to ${actionType.toLowerCase()} service ${serviceKey}.`
      );
      showToast({ message, severity, details });
    }
  }

  if (!machine) return null;

  return (
    <>
      <ServerInfoHeader />
      <TableContainer elevation={1}>
        <Table>
          <TableHead>
            <TableRow>
              <HeaderCell>Service Name</HeaderCell>
              <HeaderCell>Image</HeaderCell>
              <HeaderCell>Port</HeaderCell>
              <HeaderCell>Age</HeaderCell>
              <HeaderCell>CPU (container %)</HeaderCell>
              <HeaderCell>Memory (GB)</HeaderCell>
              <HeaderCell>Status</HeaderCell>
              <HeaderCell>Health</HeaderCell>
              <HeaderCell align="center">Actions</HeaderCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {hostServices.length === 0 ? (
              <EmptyContent />
            ) : (
              hostServices.map((service) => (
                <AgentRow
                  key={serviceRowKey(service)}
                  agent={service}
                  selected={currentService === serviceRowKey(service)}
                  handleSelect={handleSelect}
                  onAction={handleAction}
                  onViewActivity={handleViewActivity}
                  activityDisabled={duplicateLogLabels.has(service.service_command_label)}
                  getStatusColor={getStatusColor}
                  getHealthStatusColor={getHealthStatusColor}
                />
              ))
            )}
          </TableBody>
        </Table>
      </TableContainer>

      <ServiceLogsModal
        open={Boolean(logsTarget)}
        onClose={handleCloseLogs}
        targetIp={currentMachine?.serverIp || "localhost"}
        serviceName={logsTarget?.serviceName}
        serviceLabel={logsTarget?.serviceLabel}
      />
    </>
  );
}
