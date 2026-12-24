import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState
} from "react"
import { getConfigDefaults } from "../../api/ConfigAPI"

const ConfigContext = createContext(null)

// AtomDB fields that no form edits. They stay the same when the database type changes.
const ATOMDB_FIXED_FIELDS = ["atomdb_uid", "composite_type_enabled"]

export function ConfigurationProvider({ children }) {
  const [config, setConfig] = useState({})
  const [atomdbTemplates, setAtomdbTemplates] = useState({})
  const [configSeed, setConfigSeed] = useState(0)

  const applyLoadedConfiguration = useCallback((flat) => {
    setConfig(flat)
    setConfigSeed((seed) => seed + 1)
  }, [])

  const applyDefaults = useCallback((response) => {
    setAtomdbTemplates(response.atomdb_templates || {})
    applyLoadedConfiguration(response.content || {})
  }, [applyLoadedConfiguration])

  useEffect(() => {
    getConfigDefaults().then(applyDefaults).catch(console.error)
  }, [applyDefaults])

  const resetConfiguration = useCallback(async () => {
    applyDefaults(await getConfigDefaults({ factory: true }))
  }, [applyDefaults])

  const updateField = useCallback((fieldName, value) => {
    setConfig((prev) => ({
      ...prev,
      [fieldName]: value
    }))
  }, [])

  // The current AtomDB settings, or the defaults when another type is asked for.
  const getAtomdbSection = (type) => {
    const current = config.atomdb || {}
    if (current.atomdb_type === type) {
      return current
    }

    const fixedFields = Object.entries(current).filter(([key]) => ATOMDB_FIXED_FIELDS.includes(key))
    return { ...atomdbTemplates[type], ...Object.fromEntries(fixedFields), atomdb_type: type }
  }

  return (
    <ConfigContext.Provider
      value={{
        config,
        configSeed,
        updateField,
        getAtomdbSection,
        applyLoadedConfiguration,
        resetConfiguration
      }}
    >
      {children}
    </ConfigContext.Provider>
  )
}

export function useConfig() {
  const context = useContext(ConfigContext)
  if (!context) {
    throw new Error("useConfig must be used within ConfigurationProvider")
  }
  return context
}
