#!/usr/local/bin/bats

load 'libs/bats-support/load'
load 'libs/bats-assert/load'
load 'libs/utils'
load 'libs/docker'

QUERY_SIMILARITY_HUMAN='LINK_TEMPLATE Expression 3 NODE Symbol Similarity NODE Symbol "human" VARIABLE S'
STACK_CONTAINERS=(das-cli-authorization-admin das-command-router-40008 das-query-engine-40002 das-attention-broker-40001 das-cli-redis-40020 das-cli-mongodb-40021)

print_diagnostics() {
    local container
    echo '---- protected query diagnostics ----' >&2
    if [[ -f "$das_config_file" ]]; then
        jq '{atomdb: {uid: .atomdb.uid, public_keys: .atomdb.public_keys}, agents: {base_query: .agents.base_query, query: .agents.query}}' "$das_config_file" >&2 || true
    fi
    if [[ -n "${test_state_dir:-}" ]]; then
        for diagnostic in "$test_state_dir/query.json" "$test_state_dir/query.stderr"; do
            [[ ! -f "$diagnostic" ]] || tail -n 200 "$diagnostic" >&2
        done
    fi
    for container in "${STACK_CONTAINERS[@]}"; do
        echo "---- $container ----" >&2
        docker logs --tail 200 "$container" >&2 2>&1 || true
    done
}

query_completed() {
    jq -e -s '
        any(.[]; .status == "completed") and
        (last | .status == "success") and
        all(.[]; .status != "error" and .status != "aborted")
    ' "$test_state_dir/query.json" >/dev/null
}

query_authorized() {
    query_completed && jq -e -s '
        [.[] | select(.type == "chunk") | .data[]? | .. | strings] |
        any(.[]; contains("chimp"))
    ' "$test_state_dir/query.json" >/dev/null
}

query_without_results() {
    query_completed && jq -e -s '
        [.[] | select(.type == "chunk") | .data[]?] | length == 0
    ' "$test_state_dir/query.json" >/dev/null
}

execute_query() {
    timeout 30 das-cli query run "$QUERY_SIMILARITY_HUMAN" --output-format json "$@" \
        >"$test_state_dir/query.json" 2>"$test_state_dir/query.stderr"
}

execute_query_from_test_directory() {
    (cd "$test_state_dir" && execute_query "$@")
}

wait_for_authorized_query() {
    local deadline=$((SECONDS + 180))
    while ((SECONDS < deadline)); do
        if execute_query --public-key "$test_state_dir/valid.pub" && query_authorized; then
            return 0
        fi
        sleep 2
    done
    print_diagnostics
    return 1
}

grant_primary_key() {
    local image
    local public_key="${1:-$(<"$test_state_dir/valid.pub")}"
    cp "$das_config_file" "$test_state_dir/admin.json" || return 1
    image="$(docker container inspect --format '{{.Image}}' das-attention-broker-40001)" || return 1
    run_authorization_admin "$image" "$test_state_dir/admin.json" \
        grant --public-key "$public_key" --full-access
}

setup() {
    skip "query-engine with protected seems to be under updates in this version, skip."

    test_state_dir="$(mktemp -d /tmp/das-cli-protected-atomdb.XXXXXX)" || return 1
    if [[ -f "$das_config_file" ]]; then
        cp -p "$das_config_file" "$test_state_dir/original-config.json" || return 1
    fi
    if [[ -f "$das_env_file" ]]; then
        cp -p "$das_env_file" "$test_state_dir/original.env" || return 1
    fi
    configuration_saved=1
    use_config simple || return 1
    printf '%s\n' valid_primary_key >"$test_state_dir/valid.pub" || return 1
    fallback_key_file="$(mktemp "$das_config_dir/query-key.XXXXXX")" || return 1
    fallback_key_name="${fallback_key_file##*/}"
    printf '%s\n' valid_primary_key >"$fallback_key_file" || return 1
    stack_owned=1
    stop_simple_stack --prune || return 1
    local port
    for port in 40001 40002 40008 40009 40020 40021; do
        if lsof -iTCP:"$port" -sTCP:LISTEN -t >/dev/null 2>&1; then
            echo "Port $port is occupied by a process outside the test stack." >&2
            return 1
        fi
    done
    set_config '.agents.base_query.params.populate_metta_mapping' true || return 1
    run timeout 180 das-cli attention-broker start
    assert_success
    run timeout 180 das-cli db start
    assert_success
    run timeout 180 das-cli metta load "$test_fixtures_dir/metta/animals.metta"
    assert_success
    run grant_primary_key
    assert_success
    assert_output --partial 'Admin finished successfully.'
    run timeout 180 das-cli query-agent start --port-range 12000:12100
    assert_success
    run timeout 180 das-cli command-router start
    assert_success
    wait_for_authorized_query
}

teardown() {
    local cleanup_status=0
    if [[ "${stack_owned:-}" == 1 ]]; then
        [[ "${BATS_TEST_COMPLETED:-}" == 1 ]] || print_diagnostics
        stop_simple_stack --prune || cleanup_status=1
    fi
    if [[ "${configuration_saved:-}" == 1 ]]; then
        if [[ -f "$test_state_dir/original-config.json" ]]; then
            cp -p "$test_state_dir/original-config.json" "$das_config_file" || cleanup_status=1
        else
            rm -f "$das_config_file" || cleanup_status=1
        fi
        if [[ -f "$test_state_dir/original.env" ]]; then
            cp -p "$test_state_dir/original.env" "$das_env_file" || cleanup_status=1
        else
            rm -f "$das_env_file" || cleanup_status=1
        fi
    fi
    [[ -z "${fallback_key_file:-}" ]] || rm -f "$fallback_key_file" || cleanup_status=1
    [[ -z "${test_state_dir:-}" ]] || rm -rf "$test_state_dir" || cleanup_status=1
    return "$cleanup_status"
}

@test "Protected query accepts an SSH key with spaces and a comment" {
    run ssh-keygen -q -t ed25519 -N '' -C 'dashboard user@computer' -f "$test_state_dir/ssh-key"
    assert_success

    local key_type
    local encoded_key
    local comment
    read -r key_type encoded_key comment < "$test_state_dir/ssh-key.pub"
    [[ "$comment" == 'dashboard user@computer' ]]
    run grant_primary_key "$encoded_key"
    assert_success
    assert_output --partial 'Admin finished successfully.'

    run execute_query --public-key "$test_state_dir/ssh-key.pub"
    assert_success
    run query_authorized
    assert_success
}

@test "Protected query accepts opaque tokens and UUIDs" {
    local public_key
    for public_key in 550e8400-e29b-41d4-a716-446655440000 api-token_123+/=; do
        printf '%s\n' "$public_key" > "$test_state_dir/token.pub"
        run grant_primary_key "$public_key"
        assert_success
        assert_output --partial 'Admin finished successfully.'

        run execute_query --public-key "$test_state_dir/token.pub"
        assert_success
        run query_authorized
        assert_success
    done
}

@test "Protected query rejects a file containing multiple keys" {
    printf '%s\n' first_token second_token > "$test_state_dir/multiple.pub"
    run execute_query --public-key "$test_state_dir/multiple.pub"
    assert_failure
    run grep -F 'single non-empty token' "$test_state_dir/query.stderr"
    assert_success
}

@test "Protected query reads a public key from an absolute path" {
    run execute_query --public-key "$test_state_dir/valid.pub"
    assert_success
    run query_authorized
    assert_success
}

@test "Protected query reads a public key from a relative path" {
    run execute_query_from_test_directory --public-key ./valid.pub
    assert_success
    run query_authorized
    assert_success
}

@test "Protected query falls back to ~/.das only for a bare file name" {
    run execute_query_from_test_directory --public-key "$fallback_key_name"
    assert_success
    run query_authorized
    assert_success
}

@test "Protected query does not replace an unauthorized file with the ~/.das key" {
    printf '%s\n' invalid_key >"$test_state_dir/$fallback_key_name"
    run execute_query_from_test_directory --public-key "$fallback_key_name"
    assert_success
    run query_without_results
    assert_success

    run execute_query --public-key "$test_state_dir/valid.pub"
    assert_success
    run query_authorized
    assert_success
}

@test "Protected query does not fall back for a missing absolute path" {
    run execute_query --public-key "$test_state_dir/$fallback_key_name"
    assert_failure
    run grep -F 'Public key file not found' "$test_state_dir/query.stderr"
    assert_success
}

@test "Protected query does not fall back for a missing explicit relative path" {
    run execute_query_from_test_directory --public-key "./$fallback_key_name"
    assert_failure
    run grep -F 'Public key file not found' "$test_state_dir/query.stderr"
    assert_success
}

@test "Protected query fails when a bare file name is missing in both locations" {
    rm -f "$fallback_key_file"
    run execute_query_from_test_directory --public-key "$fallback_key_name"
    assert_failure
    run grep -F 'Public key file not found' "$test_state_dir/query.stderr"
    assert_success
}

@test "Protected query does not fall back for an existing empty key file" {
    printf '' >"$test_state_dir/$fallback_key_name"
    run execute_query_from_test_directory --public-key "$fallback_key_name"
    assert_failure
    run grep -F 'single non-empty token' "$test_state_dir/query.stderr"
    assert_success
}

@test "Protected query ignores config keys when no CLI key is provided" {
    set_config '.atomdb.public_keys' '["valid_primary_key"]'
    set_config '.agents.base_query.params.public_key_tokens' '"local valid_primary_key"'
    set_config '.agents.query.params.public_key_tokens' '"local valid_primary_key"'
    run execute_query
    assert_success
    run query_without_results
    assert_success

    run execute_query --public-key "$test_state_dir/valid.pub"
    assert_success
    run query_authorized
    assert_success
}