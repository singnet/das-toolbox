import { TextField } from "@mui/material"
import { useConfig } from "../../global_providers/ConfigurationProvider"
import { useToast } from "../../global_providers/ToastProvider"
import { buildAgentPayload, initAgentForm, useDraft } from "../configFormUtils"
import { ConfigSlider, ConfigSwitch, ConfigTextField } from "../ConfigFields"
import { ConfigForm } from "../ConfigForm"
import { ipv4Field, portField } from "../formValidation"
import {
  AgentContent,
  AgentContentHeader,
  AgentTitle,
  ConfigSection,
  ConfigSectionTitle,
  FieldGrid,
  SaveButton,
  SwitchGrid
} from "./Agents.styled"

export function AgentPanel({ agent }) {
  const { label, connection = true, portRange = true, httpApi, fields = [], sliders = [], switches = [] } = agent
  const sectionKey = `agents.${agent.key}`

  const { config, updateField } = useConfig()
  const { showToast } = useToast()
  const [draft, setField] = useDraft(() => initAgentForm(config[sectionKey]))
  const form = { values: draft, onChange: setField }

  const handleSave = () => {
    updateField(sectionKey, buildAgentPayload(draft))
    showToast({ message: `${label} settings applied`, severity: "success" })
  }

  return (
    <AgentContent>
      <AgentContentHeader>
        <AgentTitle>{label}</AgentTitle>
      </AgentContentHeader>

      <ConfigForm onSubmit={handleSave}>
        {connection && (
          <ConfigSection>
            <ConfigSectionTitle>Connection</ConfigSectionTitle>
            <FieldGrid>
              <ConfigTextField {...form} name="endpoint_ip" label="IP Address" {...ipv4Field} />
              <ConfigTextField {...form} name="endpoint_port" label="Port" type="number" {...portField} />
              {portRange && (
                <>
                  <ConfigTextField {...form} name="ports_range_start" label="Port range start" type="number" {...portField} />
                  <ConfigTextField {...form} name="ports_range_end" label="Port range end" type="number" {...portField} />
                </>
              )}
              {httpApi && (
                <>
                  <TextField
                    label="HTTP API endpoint"
                    fullWidth
                    size="small"
                    value={draft.endpoint_ip ?? ""}
                    slotProps={{ input: { readOnly: true } }}
                    helperText="Uses the same host as the connection above"
                  />
                  <ConfigTextField {...form} name="http_api_port" label="HTTP API port" type="number" {...portField} />
                </>
              )}
            </FieldGrid>
          </ConfigSection>
        )}

        {(fields.length > 0 || switches.length > 0) && (
          <ConfigSection>
            <ConfigSectionTitle>Default values for request parameters</ConfigSectionTitle>
            <FieldGrid>
              {fields.map((field) => <ConfigTextField key={field.name} {...form} {...field} />)}
              {sliders.map((slider) => <ConfigSlider key={slider.name} {...form} {...slider} />)}
            </FieldGrid>
            <SwitchGrid sx={{ mt: fields.length ? 2 : 0 }}>
              {switches.map((item) => <ConfigSwitch key={item.name} {...form} {...item} />)}
            </SwitchGrid>
          </ConfigSection>
        )}

        <SaveButton variant="contained" color="success" type="submit">
          Apply {label} settings
        </SaveButton>
      </ConfigForm>
    </AgentContent>
  )
}
