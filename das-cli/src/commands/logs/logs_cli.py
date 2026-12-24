from injector import inject

from common import (
    CommandArgument,
    CommandGroup,
    CommandOption,
    IntRange,
    StdoutSeverity,
    StdoutStatus,
)
from common.container_manager.agents.generic_agent_containers import (
    AtomDbBrokerContainerManager,
    AttentionBrokerContainerManager,
    CommandRouterContainerManager,
    ContextBrokerContainerManager,
    EvolutionAgentContainerManager,
    LCAContainerManager,
    MongoDbContainerManager,
    MorkDbContainerManager,
    QueryAgentContainerManager,
    RedisContainerManager,
)
from common.container_manager.agents.jupyter_notebook_container_manager import (
    JupyterNotebookContainerManager,
)
from common.container_manager.dbms.database_adapter_container_manager import (
    DatabaseAdapterContainerManager,
)
from common.container_manager.metta.database_loader_container_manager import (
    DatabaseLoaderContainerManager,
)
from common.container_manager.vault_container_manager import VaultContainerManager
from common.docker.container_manager import ContainerManager
from common.service_response import ServiceResponse

from .logs_docs import (
    HELP_LOGS,
    SHORT_HELP_LOGS,
)

CLI_COMMAND_NAME = "logs"
SERVICE_ALIASES = {
    "ab": "attention-broker",
    "qa": "query-agent",
    "query": "query-agent",
    "query-engine": "query-agent",
    "lca": "link-creation-agent",
    "ea": "evolution-agent",
    "eb": "evolution-agent",
    "con": "context-broker",
    "context": "context-broker",
    "cb": "context-broker",
    "db": "mongodb",
}


class LogsCli(CommandGroup):

    name = "logs"
    short_help = SHORT_HELP_LOGS
    help = HELP_LOGS

    params = [
        CommandArgument(
            ["service_name"],
            required=True,
            type=str,
        ),
        CommandOption(
            ["--follow", "-f"],
            is_flag=True,
            help="Follow log output in real-time.",
            default=False,
            required=False,
            type=bool,
        ),
        CommandOption(
            ["--tail"],
            type=IntRange(min=1),
            help="Number of lines to show from the end of the logs.",
            default=100,
            show_default=True,
            required=False,
        ),
    ]

    @inject
    def __init__(
        self,
        attention_broker: AttentionBrokerContainerManager,
        atomdb_broker: AtomDbBrokerContainerManager,
        context_broker: ContextBrokerContainerManager,
        evolution_agent: EvolutionAgentContainerManager,
        link_creation_agent: LCAContainerManager,
        query_agent: QueryAgentContainerManager,
        mongodb: MongoDbContainerManager,
        redis: RedisContainerManager,
        morkdb: MorkDbContainerManager,
        command_router: CommandRouterContainerManager,
        vault: VaultContainerManager,
        jupyter_notebook: JupyterNotebookContainerManager,
        database_adapter: DatabaseAdapterContainerManager,
        metta: DatabaseLoaderContainerManager,
    ) -> None:
        super().__init__()
        self.override_group_command()
        self.group.allow_interspersed_args = True
        self.group.subcommand_metavar = ""
        self.available_containers: dict[str, ContainerManager] = {
            "attention-broker": attention_broker,
            "atomdb-broker": atomdb_broker,
            "context-broker": context_broker,
            "evolution-agent": evolution_agent,
            "link-creation-agent": link_creation_agent,
            "query-agent": query_agent,
            "mongodb": mongodb,
            "redis": redis,
            "morkdb": morkdb,
            "command-router": command_router,
            "vault": vault,
            "jupyter-notebook": jupyter_notebook,
            "database-adapter": database_adapter,
            "metta": metta,
        }

    def run(self, service_name: str, follow: bool, tail: int):
        service_name = SERVICE_ALIASES.get(service_name, service_name)
        container: ContainerManager | None = self.available_containers.get(service_name, None)

        if container is None:
            self.stdout(
                ServiceResponse(
                    service=CLI_COMMAND_NAME,
                    action="logs",
                    status=StdoutStatus.ERROR,
                    message="The specified service could not be found, cannot fetch container logs.",
                    error="Service not found, cannot fetch the container's logs.",
                ),
                StdoutSeverity.ERROR,
            )
            return

        container_logs = container.logs(follow=follow, tail=tail)
        try:
            for chunk in container_logs:
                self._emit_log_chunk(service_name, container, chunk)
        except KeyboardInterrupt:
            self.stdout(
                ServiceResponse(
                    service=service_name,
                    action=CLI_COMMAND_NAME,
                    status=StdoutStatus.INFO,
                    message="Interrupted. Exiting...",
                ),
                severity=StdoutSeverity.ERROR,
            )
        finally:
            container_logs.close()

    def _emit_log_chunk(self, service_name: str, container: ContainerManager, chunk: str) -> None:
        self.stdout(
            ServiceResponse(
                service=service_name,
                action=CLI_COMMAND_NAME,
                status=StdoutStatus.INFO,
                message=chunk,
                container=container.get_container(),
            ),
            new_line=False,
        )
