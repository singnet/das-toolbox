import { useCallback, useState } from "react"

// What is being typed in a form. It reaches the configuration when Apply is clicked.
export function useDraft(createInitial) {
  const [draft, setDraft] = useState(createInitial)

  // The value can be a function of the previous one, as in React's setState.
  const setField = useCallback((name, value) => {
    setDraft((prev) => ({
      ...prev,
      [name]: typeof value === "function" ? value(prev[name]) : value
    }))
  }, [])

  return [draft, setField, setDraft]
}

export function parseNumber(raw) {
  return raw === "" || raw === undefined ? undefined : Number(raw)
}

export function splitEndpoint(endpoint) {
  const [host, port] = (endpoint || "").split(":")
  return { host, port: parseNumber(port) }
}

export function initAgentForm({ endpoint, ports_range, ...params } = {}) {
  const form = { ...params }

  if (endpoint) {
    const { host, port } = splitEndpoint(endpoint)
    form.endpoint_ip = host
    form.endpoint_port = port
  }

  if (ports_range) {
    const [start, end] = ports_range.split(":").map(Number)
    form.ports_range_start = start
    form.ports_range_end = end
  }

  return form
}

export function buildAgentPayload({
  endpoint_ip,
  endpoint_port,
  ports_range_start,
  ports_range_end,
  ...params
}) {
  return {
    ...(endpoint_ip && { endpoint: `${endpoint_ip}:${endpoint_port}` }),
    ...(ports_range_start && { ports_range: `${ports_range_start}:${ports_range_end}` }),
    ...params
  }
}

export const DATABASE_LABELS = {
  redismongodb: "Redis + MongoDB",
  morkdb: "Mork + MongoDB",
  inmemorydb: "In Memory"
}

// Field prefix and label of the databases of each type.
export const DATABASES = {
  redismongodb: { redis: "Redis", mongo: "MongoDB" },
  morkdb: { mork: "MorkDB", mongo: "MongoDB" },
  inmemorydb: {}
}

const CONNECTION_FIELDS = ["endpoint", "port", "username", "password"]
const CLUSTER_FIELDS = ["cluster", "nodes"]

// The database fields for a type: keeps the current values that still apply, and
// takes the others from the defaults.
export function initDatabaseFields(type, current, defaults, { withCluster = false } = {}) {
  const fields = withCluster ? [...CONNECTION_FIELDS, ...CLUSTER_FIELDS] : CONNECTION_FIELDS

  return Object.fromEntries(
    Object.entries({ ...defaults, ...current }).filter(([key]) => {
      const [database, field] = key.split("_")
      return database in DATABASES[type] && fields.includes(field)
    })
  )
}
