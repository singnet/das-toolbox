import { Checkbox } from "@mui/material"
import { Fragment } from "react"
import { credentialPasswordField, credentialUsernameField, disableAutofillField } from "../../../utils/credentialFieldProps"
import { ConfigSwitch, ConfigTextField } from "../ConfigFields"
import { DATABASES } from "../configFormUtils"
import { portField } from "../formValidation"
import { CheckboxContainer, ClusterGridContainer, GridSpan3, GridSpan6, GridSpan9 } from "./AtomDBStyled"
import { ClusterForm } from "./ClusterForm"

// Mork has no cluster mode.
const CLUSTER_LABELS = { redis: "Redis Cluster", mongo: "Mongo Cluster" }

// Used by the AtomDB, by remote peers and by the adapter backend.
export function DatabaseFields({ type, values, onChange, withCluster = false }) {
  const databases = Object.entries(DATABASES[type] ?? {})
  const form = { values, onChange }

  if (!databases.length) {
    return null
  }

  const clusters = withCluster ? Object.keys(CLUSTER_LABELS).filter((prefix) => prefix in DATABASES[type]) : []

  return (
    <>
      {databases.map(([prefix, label]) => (
        <Fragment key={prefix}>
          <GridSpan9>
            <ConfigTextField {...form} name={`${prefix}_endpoint`} label={`${label} Endpoint`} {...disableAutofillField} />
          </GridSpan9>
          <GridSpan3>
            <ConfigTextField {...form} name={`${prefix}_port`} label={`${label} Port`} type="number" {...portField} />
          </GridSpan3>
        </Fragment>
      ))}

      <GridSpan6>
        <ConfigTextField {...form} name="mongo_username" label="MongoDB Username" {...credentialUsernameField} />
      </GridSpan6>
      <GridSpan6>
        <ConfigTextField {...form} name="mongo_password" label="MongoDB Password" {...credentialPasswordField} />
      </GridSpan6>

      {clusters.length > 0 && (
        <>
          <CheckboxContainer>
            {clusters.map((prefix) => (
              <ConfigSwitch key={prefix} {...form} name={`${prefix}_cluster`} label={CLUSTER_LABELS[prefix]} control={Checkbox} size="small" />
            ))}
          </CheckboxContainer>
          <ClusterGridContainer>
            {clusters.filter((prefix) => values[`${prefix}_cluster`]).map((prefix) => (
              <ClusterForm
                key={prefix}
                type={prefix}
                initialNodes={values[`${prefix}_nodes`]}
                onChange={(nodes) => onChange(`${prefix}_nodes`, nodes)}
              />
            ))}
          </ClusterGridContainer>
        </>
      )}
    </>
  )
}
