import { Box, Typography } from "@mui/material"
import { useConfig } from "../../global_providers/ConfigurationProvider"
import { useToast } from "../../global_providers/ToastProvider"
import { SaveButton } from "../Agents/Agents.styled"
import { ConfigTextField } from "../ConfigFields"
import { splitEndpoint, useDraft } from "../configFormUtils"
import { ConfigForm } from "../ConfigForm"
import { portField } from "../formValidation"

export function EnvironmentForm() {
  const { config, updateField } = useConfig()
  const { showToast } = useToast()
  const [jupyter, setField] = useDraft(() => splitEndpoint(config.environment?.jupyter_endpoint))

  const handleSave = () => {
    updateField("environment", { jupyter_endpoint: `${jupyter.host}:${jupyter.port}` })
    showToast({ message: "Environment settings applied", severity: "success" })
  }

  return (
    <ConfigForm onSubmit={handleSave}>
      <Box sx={{ display: "flex", flexDirection: "column", gap: 2 }}>
        <Typography variant="h6">Environment Configuration</Typography>

        <ConfigTextField
          values={jupyter}
          onChange={setField}
          name="port"
          label="Jupyter Notebook Port"
          type="number"
          {...portField}
        />

        <SaveButton variant="contained" color="success" type="submit">
          Apply environment settings
        </SaveButton>
      </Box>
    </ConfigForm>
  )
}
