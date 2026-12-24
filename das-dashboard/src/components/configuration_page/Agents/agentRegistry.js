import {
  elitismRateField,
  field,
  idField,
  initialRentField,
  numberField,
  selectionRateField,
  spreadLowerField,
  spreadUpperField
} from "../formValidation"

const number = (name, label, rules = numberField) => ({ name, label, type: "number", ...rules })

/*
 * Each agent describes its own panel:
 *   fields, sliders, switches: the request parameters
 *   connection: false          no IP address and ports
 *   portRange: false           no port range
 *   httpApi: true              has an HTTP API port
 */
export const AGENT_GROUPS = [
  {
    label: "Agents",
    items: [
      {
        key: "base_query",
        label: "Base Query",
        connection: false,
        fields: [
          number("max_answers", "Max Answers"),
          number("max_bundle_size", "Max Bundle Size"),
          number("attention_update", "Attention Update"),
          number("attention_correlation", "Attention Correlation")
        ],
        sliders: [
          { name: "attention_focus_strictness", label: "Attention Focus Strictness" }
        ],
        switches: [
          { name: "unique_assignment_flag", label: "Unique Assignment" },
          { name: "populate_metta_mapping", label: "Metta Mapping" },
          { name: "use_metta_as_query_tokens", label: "Use Metta Tokens" },
          { name: "allow_incomplete_chain_path", label: "Allow Incomplete Chain Path" }
        ]
      },
      {
        key: "query",
        label: "Query Agent",
        switches: [
          { name: "positive_importance_flag", label: "Positive Importance" },
          { name: "disregard_importance_flag", label: "Disregard Importance" },
          { name: "unique_value_flag", label: "Unique Value Flag" },
          { name: "count_flag", label: "Count Flag" }
        ]
      },
      {
        key: "link_creation",
        label: "Link Creation Agent",
        fields: [
          number("max_successful_creation_per_round", "Max Successful Creation per Round"),
          number("max_unproductive_visits_per_round", "Max Unproductive Visits per Round"),
          number("max_visit_attempts_per_round", "Max Visit Attempts per Round"),
          number("max_rounds", "Max Rounds"),
          number(
            "link_creation_strength_threshold",
            "Link Creation Strength Threshold",
            field({ min: 0, step: 0.01 })
          )
        ]
      },
      {
        key: "evolution",
        label: "Evolution Agent",
        fields: [
          number("population_size", "Population Size"),
          number("max_generations", "Max Generations"),
          number("elitism_rate", "Elitism Rate", elitismRateField),
          number("selection_rate", "Selection Rate", selectionRateField)
        ]
      },
      { key: "command_router", label: "Command Router", httpApi: true }
    ]
  },
  {
    label: "Brokers",
    items: [
      { key: "attention", label: "Attention Broker", portRange: false },
      {
        key: "context",
        label: "Context Broker",
        fields: [
          { name: "context", label: "Context Name", ...idField },
          number("initial_rent_rate", "Initial Rent Rate", initialRentField),
          number("initial_spreading_rate_lowerbound", "Spread Lowerbound", spreadLowerField),
          number("initial_spreading_rate_upperbound", "Spread Upperbound", spreadUpperField)
        ],
        switches: [
          { name: "use_cache", label: "Use Cache" },
          { name: "enforce_cache_recreation", label: "Force Cache Reset" }
        ]
      },
      { key: "atomdb", label: "AtomDB Broker" }
    ]
  }
]

const ALL_AGENTS = AGENT_GROUPS.flatMap((group) => group.items)

export function getAgentByKey(key) {
  return ALL_AGENTS.find((item) => item.key === key)
}
