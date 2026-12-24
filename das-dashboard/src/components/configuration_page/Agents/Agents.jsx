import { AgentPanel } from "./AgentPanel"
import { AGENT_GROUPS, getAgentByKey } from "./agentRegistry"
import {
  AgentsLayout,
  AgentNav,
  AgentNavGroupLabel,
  AgentNavItem
} from "./Agents.styled"

export function AgentsForm({ activeAgent, onAgentChange }) {
  const selectedAgent = activeAgent || "query"

  return (
    <AgentsLayout>
      <AgentNav>
        {AGENT_GROUPS.map((group) => (
          <div key={group.label}>
            <AgentNavGroupLabel>{group.label}</AgentNavGroupLabel>
            {group.items.map((item) => (
              <AgentNavItem
                key={item.key}
                active={selectedAgent === item.key}
                onClick={() => onAgentChange(item.key)}
              >
                {item.label}
              </AgentNavItem>
            ))}
          </div>
        ))}
      </AgentNav>

      <AgentPanel key={selectedAgent} agent={getAgentByKey(selectedAgent)} />
    </AgentsLayout>
  )
}
