import { useConfig } from "../../global_providers/ConfigurationProvider"
import { useToast } from "../../global_providers/ToastProvider"
import { SaveButton } from "../Agents/Agents.styled"
import { ConfigSelect } from "../ConfigFields"
import { DATABASE_LABELS, useDraft } from "../configFormUtils"
import { ConfigForm } from "../ConfigForm"
import { AdapterDBFields } from "./AdapterDB/AdapterDB"
import { ActionButtonContainer, AtomDBConnectionForm, AtomDBFormBox } from "./AtomDBStyled"
import { DatabaseFields } from "./DatabaseFields"
import { RemoteDBFields } from "./RemoteDB/RemoteDB"

const ATOMDB_TYPES = {
  ...DATABASE_LABELS,
  remotedb: "Remote DB (Multi-Peer)",
  adapterdb: "AdapterDB"
}

export default function AtomDBForm() {
  const { config, updateField, getAtomdbSection } = useConfig()
  const { showToast } = useToast()
  const [draft, setField, setDraft] = useDraft(() => config.atomdb || {})
  const type = draft.atomdb_type

  const handleSave = () => {
    updateField("atomdb", draft)
    showToast({ message: "AtomDB settings applied", severity: "success" })
  }

  return (
    <AtomDBFormBox>
      <ConfigSelect
        name="atomdb_type"
        label="Database Type"
        size="medium"
        options={ATOMDB_TYPES}
        values={draft}
        onChange={(_, nextType) => setDraft(getAtomdbSection(nextType))}
      />

      <AtomDBConnectionForm key={type}>
        <ConfigForm onSubmit={handleSave}>
          <DatabaseFields type={type} values={draft} onChange={setField} withCluster />
          {type === "remotedb" && <RemoteDBFields values={draft} onChange={setField} />}
          {type === "adapterdb" && <AdapterDBFields values={draft} onChange={setField} />}

          <ActionButtonContainer>
            <SaveButton variant="contained" color="success" type="submit">
              Apply AtomDB settings
            </SaveButton>
          </ActionButtonContainer>
        </ConfigForm>
      </AtomDBConnectionForm>
    </AtomDBFormBox>
  )
}
