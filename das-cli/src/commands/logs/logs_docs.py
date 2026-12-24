HELP_LOGS = """
NAME

    logs - Manage container logs

SYNOPSIS

    das-cli logs <service>

DESCRIPTION

    Displays logs for services managed by the DAS CLI.
    These logs provide insight into operations, errors, and runtime behavior.

COMMANDS

    das-cli logs mongodb                    Logs from the MongoDB database
    das-cli logs redis                      Logs from the Redis cache
    das-cli logs attention-broker           Logs from the Attention Broker service
    das-cli logs query-agent                Logs from the Query Agent service
    das-cli logs link-creation-agent        Logs from the Link Creation Agent service
    das-cli logs evolution-agent            Logs from the Evolution Agent service
    das-cli logs context-broker             Logs from the Context Broker service
    das-cli logs morkdb                     Logs from the MorkDB service
    das-cli logs command-router             Logs from the Command Router service

    When atomdb.type is remotedb and more than one local persistence exists,
    logs uses the first matching persistence from db_start_targets.

EXAMPLES

    Display logs from MongoDB:

        das-cli logs mongodb

    Display logs from Redis:

        das-cli logs redis

    Display logs from the Attention Broker service:

        das-cli logs attention-broker

    Display logs from the Query Agent service:

        das-cli logs query-agent

    Display logs from the Link Creation Agent service:

        das-cli logs link-creation-agent

    Display logs from the Evolution Agent service:

        das-cli logs evolution-agent

    Display logs from the Context Broker service:

        das-cli logs context-broker

"""

SHORT_HELP_LOGS = "Manage container logs."
