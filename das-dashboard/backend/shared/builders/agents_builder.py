from shared.builders.builder_helpers import _require
from shared.internal.configuration_constants import (
    AGENTS_SCHEMA_VERSION,
    COMMAND_ROUTER_HTTP_API_DEFAULTS,
)
from shared.utils.path_utils import replace_endpoint_port

CONNECTION = ("endpoint", "ports_range")

# Agent: (connection keys, "params" keys), in the key order of the final JSON.
AGENTS = {
    "attention": (("endpoint",), ()),
    "base_proxy": ((), ("orchestration_schema",)),
    "base_query": (
        (),
        (
            "max_answers",
            "max_bundle_size",
            "attention_update",
            "attention_correlation",
            "attention_focus_strictness",
            "unique_assignment_flag",
            "populate_metta_mapping",
            "use_metta_as_query_tokens",
            "allow_incomplete_chain_path",
            "public_key_tokens",
        ),
    ),
    "query": (
        CONNECTION,
        (
            "positive_importance_flag",
            "disregard_importance_flag",
            "unique_value_flag",
            "count_flag",
        ),
    ),
    "link_creation": (
        CONNECTION,
        (
            "max_successful_creation_per_round",
            "max_unproductive_visits_per_round",
            "max_visit_attempts_per_round",
            "max_rounds",
            "link_creation_strength_threshold",
        ),
    ),
    "evolution": (
        CONNECTION,
        ("population_size", "max_generations", "elitism_rate", "selection_rate"),
    ),
    "context": (
        CONNECTION,
        (
            "context",
            "initial_rent_rate",
            "initial_spreading_rate_lowerbound",
            "initial_spreading_rate_upperbound",
            "use_cache",
            "enforce_cache_recreation",
        ),
    ),
    "atomdb": (CONNECTION, ()),
    "command_router": (CONNECTION, ()),
}


class AgentsBuilder:

    def build(self, flat: dict) -> dict:
        agents = {"schema_version": AGENTS_SCHEMA_VERSION}

        for agent_key in AGENTS:
            section = flat.get(f"agents.{agent_key}")
            if section:
                agents[agent_key] = self._build_agent(agent_key, section)

        return agents

    @staticmethod
    def _build_agent(agent_key: str, section: dict) -> dict:
        label = f"agents.{agent_key}"
        connection_keys, param_keys = AGENTS[agent_key]
        _require(section, *connection_keys, *param_keys, label=label)

        agent = {key: section[key] for key in connection_keys}
        if param_keys:
            agent["params"] = {key: section[key] for key in param_keys}

        if agent_key == "base_query":
            # DAS rejects integers here, and JavaScript sends 0.0 as 0.
            strictness = agent["params"]["attention_focus_strictness"]
            agent["params"]["attention_focus_strictness"] = float(strictness)

        if agent_key == "command_router":
            _require(section, "http_api_port", label=label)
            agent["http_api"] = {
                "endpoint": replace_endpoint_port(section["endpoint"], section["http_api_port"]),
                **COMMAND_ROUTER_HTTP_API_DEFAULTS,
            }

        return agent
