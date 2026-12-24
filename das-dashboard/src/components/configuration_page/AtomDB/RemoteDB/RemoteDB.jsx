import { Button, Divider, IconButton, TextField, Typography } from "@mui/material"
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutline"
import { useConfig } from "../../../global_providers/ConfigurationProvider"
import { ConfigSelect } from "../../ConfigFields"
import { DATABASE_LABELS, initDatabaseFields } from "../../configFormUtils"
import { GridSpan12, PeerCard, PeerHeaderContainer } from "../AtomDBStyled"
import { DatabaseFields } from "../DatabaseFields"

export function RemoteDBFields({ values, onChange }) {
  const { getAtomdbSection } = useConfig()
  const peers = values.remote_peers || []

  const setPeers = (update) => onChange("remote_peers", (prev = []) => update(prev))

  const updatePeer = (index, update) => {
    setPeers((prev) => prev.map((peer, i) => (i === index ? { ...peer, ...update(peer) } : peer)))
  }

  // Replaces the database fields of a peer, or of its local persistence, with those of another type.
  const withType = (type, { uid, context, local_persistence, ...current }) => ({
    ...(uid && { uid }),
    ...(context && { context }),
    type,
    ...initDatabaseFields(type, current, getAtomdbSection(type)),
    ...(local_persistence && { local_persistence })
  })

  const addPeer = () => {
    let number = peers.length + 1
    while (peers.some((peer) => peer.uid === `peer${number}`)) {
      number += 1
    }

    const uid = `peer${number}`
    const context = `remotedb_${uid}_`
    const local_persistence = { type: "inmemorydb", context: `${context}local_` }
    setPeers((prev) => [...prev, withType("redismongodb", { uid, context, local_persistence })])
  }

  const setPeerType = (index, type) => {
    setPeers((prev) => prev.map((peer, i) => (i === index ? withType(type, peer) : peer)))
  }

  const setLocalType = (index, type) => {
    updatePeer(index, ({ context, local_persistence: local }) => ({
      local_persistence: withType(type, { ...local, context: local?.context || `${context || ""}local_` })
    }))
  }

  return (
    <>
      <GridSpan12>
        <Typography variant="subtitle1" sx={{ fontWeight: "bold" }}>
          Remote Peers List
        </Typography>
      </GridSpan12>

      {peers.map((peer, index) => (
        <PeerCard key={peer.uid} variant="outlined">
          <PeerHeaderContainer>
            <TextField label="Peer UID" size="small" value={peer.uid} disabled sx={{ width: "200px" }} />

            <ConfigSelect
              name="type"
              label="Main Connection"
              sx={{ width: "250px" }}
              options={DATABASE_LABELS}
              values={peer}
              onChange={(_, type) => setPeerType(index, type)}
            />

            <IconButton
              size="small"
              color="error"
              aria-label="Remove peer"
              onClick={() => setPeers((prev) => prev.filter((_, i) => i !== index))}
            >
              <DeleteOutlineIcon fontSize="small" />
            </IconButton>
          </PeerHeaderContainer>

          <DatabaseFields
            type={peer.type}
            values={peer}
            onChange={(name, value) => updatePeer(index, () => ({ [name]: value }))}
          />

          <GridSpan12>
            <Divider sx={{ my: 1 }} />
          </GridSpan12>

          <GridSpan12>
            <Typography variant="caption" sx={{ fontWeight: 600, display: "block", mb: 1 }}>
              Local Persistence Type
            </Typography>
            <ConfigSelect
              name="type"
              options={DATABASE_LABELS}
              values={peer.local_persistence}
              onChange={(_, type) => setLocalType(index, type)}
            />
          </GridSpan12>

          <DatabaseFields
            type={peer.local_persistence.type}
            values={peer.local_persistence}
            onChange={(name, value) =>
              updatePeer(index, (current) => ({
                local_persistence: { ...current.local_persistence, [name]: value }
              }))
            }
          />
        </PeerCard>
      ))}

      <GridSpan12>
        <Button variant="outlined" onClick={addPeer} fullWidth>
          + Add Peer
        </Button>
      </GridSpan12>
    </>
  )
}
