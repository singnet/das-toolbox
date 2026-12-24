import {
  Box,
  Button,
  Checkbox,
  Divider,
  FormControl,
  FormControlLabel,
  Radio,
  RadioGroup,
  TextField,
  Typography
} from "@mui/material"
import { useRef, useState } from "react"
import { extractApiError } from "../../../../api/APIUtils"
import { saveContextMapping } from "../../../../api/ConfigAPI"
import { credentialPasswordField, credentialUsernameField, disableAutofillField } from "../../../../utils/credentialFieldProps"
import { useConfig } from "../../../global_providers/ConfigurationProvider"
import { useToast } from "../../../global_providers/ToastProvider"
import { ConfigSelect, ConfigSwitch, ConfigTextField } from "../../ConfigFields"
import { DATABASE_LABELS, initDatabaseFields } from "../../configFormUtils"
import { pathField, portField } from "../../formValidation"
import {
  CheckboxContainer,
  GridSpan12,
  GridSpan3,
  GridSpan4,
  GridSpan5,
  GridSpan9,
  SectionTitle
} from "../AtomDBStyled"
import { DatabaseFields } from "../DatabaseFields"
import { MANAGED_CONTEXT_MAPPING_PATH } from "./adapterConstants"

function Title({ children }) {
  return (
    <SectionTitle>
      <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>{children}</Typography>
    </SectionTitle>
  )
}

function ContextMapping({ values, onChange }) {
  const { showToast } = useToast()
  const [content, setContent] = useState("")
  const fileInputRef = useRef(null)

  // Pasted content always goes to the file managed by the server.
  const usesPath = values.context_mapping_path !== MANAGED_CONTEXT_MAPPING_PATH

  const handleLoadFile = async (event) => {
    const input = event.target
    const file = input.files?.[0]
    if (!file) {
      return
    }

    try {
      setContent(await file.text())
      showToast({ message: "File loaded into editor. Click Save to upload.", severity: "info" })
    } catch (error) {
      console.error(error)
      showToast({ message: "Failed to read file", severity: "error" })
    } finally {
      input.value = ""
    }
  }

  const handleSave = async () => {
    try {
      await saveContextMapping(usesPath ? { path: values.context_mapping_path } : { content })
      showToast({ message: "Context mapping saved", severity: "success" })
    } catch (error) {
      console.error(error)
      const { message, details, severity } = extractApiError(error, "Failed to save context mapping")
      showToast({ message, severity, details })
    }
  }

  return (
    <>
      <GridSpan12>
        <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", mb: 1 }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
            Context Mapping
          </Typography>
          <Button variant="contained" size="small" onClick={handleSave}>
            Save
          </Button>
        </Box>

        <FormControl sx={{ mb: 1 }}>
          <RadioGroup
            row
            value={usesPath ? "path" : "content"}
            onChange={({ target }) =>
              onChange("context_mapping_path", target.value === "path" ? "" : MANAGED_CONTEXT_MAPPING_PATH)
            }
          >
            <FormControlLabel value="content" control={<Radio size="small" />} label="Paste content" />
            <FormControlLabel value="path" control={<Radio size="small" />} label="Use file path" />
          </RadioGroup>
          <Typography variant="subtitle2" sx={{ fontWeight: 100 }}>
            File path mode is recommended if you are going to use the configuration outside the web environment, otherwise use 'content' mode and the server will handle paths automatically.
          </Typography>
        </FormControl>

        {usesPath ? (
          <ConfigTextField
            values={values}
            onChange={onChange}
            name="context_mapping_path"
            label="Context Mapping File Path"
            {...pathField}
          />
        ) : (
          <>
            <Box sx={{ display: "flex", justifyContent: "flex-start", mb: 1 }}>
              <Button variant="outlined" size="small" onClick={() => fileInputRef.current?.click()}>
                Load from file
              </Button>
              <input ref={fileInputRef} type="file" accept=".sql" hidden onChange={handleLoadFile} />
            </Box>
            <TextField
              fullWidth
              multiline
              minRows={8}
              placeholder="Paste or type the context mapping content here"
              size="small"
              value={content}
              onChange={({ target }) => setContent(target.value)}
            />
          </>
        )}
      </GridSpan12>

      {usesPath && (
        <GridSpan12>
          <ConfigTextField
            values={values}
            onChange={onChange}
            name="export_metta_output_dir"
            label="MeTTa Output Path"
            required={false}
            {...pathField}
          />
        </GridSpan12>
      )}
    </>
  )
}

export function AdapterDBFields({ values, onChange }) {
  const { getAtomdbSection } = useConfig()
  const form = { values, onChange }
  const backend = values.atomdb_backend || {}

  const setBackendType = (type) => {
    onChange("atomdb_backend", (current) => ({
      type,
      ...initDatabaseFields(type, current, getAtomdbSection(type), { withCluster: true })
    }))
  }

  return (
    <>
      <Title>Adapter Connection</Title>
      <GridSpan4>
        <ConfigSelect {...form} name="adapter_type" label="Adapter Type" options={{ postgres: "PostgreSQL" }} />
      </GridSpan4>
      <GridSpan5>
        <ConfigTextField {...form} name="adapter_endpoint" label="Adapter Endpoint" {...disableAutofillField} />
      </GridSpan5>
      <GridSpan3>
        <ConfigTextField {...form} name="adapter_port" label="Adapter Port" type="number" {...portField} />
      </GridSpan3>

      <Title>Database Credentials</Title>
      <GridSpan9>
        <ConfigTextField {...form} name="db_host" label="Database Host" {...disableAutofillField} />
      </GridSpan9>
      <GridSpan3>
        <ConfigTextField {...form} name="db_port" label="Database Port" type="number" {...portField} />
      </GridSpan3>
      <GridSpan4>
        <ConfigTextField {...form} name="db_name" label="Database Name" {...disableAutofillField} />
      </GridSpan4>
      <GridSpan4>
        <ConfigTextField {...form} name="db_username" label="Username" {...credentialUsernameField} />
      </GridSpan4>
      <GridSpan4>
        <ConfigTextField {...form} name="db_password" label="Password" {...credentialPasswordField} />
      </GridSpan4>

      <ContextMapping {...form} />

      <CheckboxContainer>
        <ConfigSwitch {...form} name="export_metta_enabled" label="Export MeTTa on Mapping" control={Checkbox} size="small" />
        <ConfigSwitch {...form} name="persistence_reuse_mongodb" label="Reuse MongoDB Persistence" control={Checkbox} size="small" />
      </CheckboxContainer>

      <GridSpan12>
        <Divider sx={{ my: 1 }} />
      </GridSpan12>

      <Title>AtomDB Backend</Title>
      <GridSpan12>
        <ConfigSelect
          name="type"
          label="Backend Type"
          options={DATABASE_LABELS}
          values={backend}
          onChange={(_, type) => setBackendType(type)}
        />
      </GridSpan12>
      <DatabaseFields
        key={backend.type}
        type={backend.type}
        values={backend}
        onChange={(name, value) => onChange("atomdb_backend", (current) => ({ ...current, [name]: value }))}
        withCluster
      />
    </>
  )
}
