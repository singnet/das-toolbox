#!/usr/local/bin/bats

load 'libs/bats-support/load'
load 'libs/bats-assert/load'
load 'libs/utils'
load 'libs/errors'

setup_file() {
    use_config "simple"
    das-cli db start
}

teardown_file() {
    das-cli db stop || true
}

setup() {
    use_config "simple"
    restore_database=0

     chmod +r "$test_fixtures_dir/metta/animals.metta"
}

teardown() {
    chmod +r "$test_fixtures_dir/metta/animals.metta" 2>/dev/null || true

    if [ "${restore_database:-0}" -eq 1 ]; then
        das-cli db start
    fi
}

@test "Checking if MeTTa Check command is disabled" {
    use_missing_config_path

    run das-cli metta check "$test_fixtures_dir/metta/animals.metta"

    assert_failure
    assert_output --partial "The 'metta check' command is currently disabled until an update is released. If you need to load a MeTTa database, you can still use 'metta load'."

}

@test "Checking MeTTa file syntax with unset configuration file" {
    skip "Metta check is currently disabled until updated."
    use_missing_config_path

    run das-cli metta check "$test_fixtures_dir/metta/animals.metta"

    assert_output --partial "$FILE_NOT_FOUND_ERROR"
}

@test "Checking syntax of a valid MeTTa file" {
    skip "Metta check is currently disabled until updated."
    local metta_file_path="$test_fixtures_dir/metta/animals.metta"

    run das-cli metta check "$metta_file_path"

    assert_line --partial "$metta_file_path"
    assert_line --partial "Checking syntax for ${metta_file_path}... OK"
    assert_output --partial "MeTTa syntax check passed for '${metta_file_path}'."
}

@test "Checking syntax of an invalid MeTTa file" {
    skip "Metta check is currently disabled until updated."

    local metta_file_path="$test_fixtures_dir/metta/invalid.metta"

    run das-cli metta check "$metta_file_path"

    assert_failure 1
    assert_line --partial "Checking syntax for ${metta_file_path}... FAILED"
    assert_output --partial "MeTTa syntax check failed for '${metta_file_path}'."
}

@test "Checking syntax of multiple MeTTa files" {
    skip "Metta check is currently disabled until updated."

    local metta_file_path="$test_fixtures_dir/metta/"
    local animals_file_path="${metta_file_path}animals.metta"
    local invalid_file_path="${metta_file_path}invalid.metta"

    run das-cli metta check "$metta_file_path"

    assert_failure 1
    assert_line --partial "MeTTa syntax check failed for '${metta_file_path}'."
    assert_line --partial "Checking syntax for ${animals_file_path}... OK"
    assert_line --partial "Checking syntax for ${invalid_file_path}... FAILED"
    assert_output --partial "MeTTa syntax check failed for '${metta_file_path}'."
}

@test "Checking MeTTa file with invalid path" {
    skip "Metta check is currently disabled until updated."

    run das-cli metta check "/invalid/path"
    assert_failure
}

@test "Checking MeTTa file command without path" {
    skip "Metta check is currently disabled until updated."

    run das-cli metta check
    assert_failure
}

@test "Loading MeTTa file with unset configuration file" {
    use_missing_config_path

    run das-cli metta load "$test_fixtures_dir/metta/animals.metta"

    assert_output --partial "$FILE_NOT_FOUND_ERROR"
}

@test "Loading a MeTTa file with a relative path" {
    local metta_file_path="$(realpath --relative-to="$BATS_TEST_DIRNAME/../.." "$test_fixtures_dir/metta/animals.metta")"

    run das-cli metta load "$metta_file_path"

    assert_failure
    assert_line --partial "The path must be absolute."
}

@test "Loading an invalid MeTTa file" {
    skip "Metta check is currently disabled and db_loader's default behavior is to ignore invalid metta syntax"

    local metta_file_path="$test_fixtures_dir/metta/invalid.metta"

    run das-cli metta load "$metta_file_path"

    assert_failure 1
    assert_line --partial "Loading metta file"
    assert_line --partial "$metta_file_path"
    assert_output --partial "MeTTa load failed"
    assert_output --partial "contains invalid MeTTa syntax."
}

@test "Loading a valid MeTTa file" {
    local metta_file_path="$test_fixtures_dir/metta/animals.metta"

    run das-cli metta load "$metta_file_path"

    assert_line --partial "is running on port"
    assert_line --partial "Loading metta file"
    assert_line --partial "$metta_file_path"
    assert_line --partial "Done loading ${metta_file_path}."
    assert_output --partial "MeTTa loaded successfully from '${metta_file_path}'."

    assert_success
}

@test "Loading directory with MeTTa files" {
    local metta_file_path="$test_fixtures_dir/metta"

    run das-cli metta load "$metta_file_path"

    assert_success 
    assert_line --partial "Loading metta file"
    assert_line --partial "animals.metta"
    assert_line --partial "invalid.metta"
}

@test "Trying to load a MeTTa file with an invalid path" {
    run das-cli metta load "/invalid/path"
    assert_failure
}

@test "Trying to run the load command with a path" {
    run das-cli metta load
    assert_failure
}

@test "Loading MeTTa file before db has being started" {
    local metta_file_path="$test_fixtures_dir/metta/animals.metta"

    restore_database=1
    das-cli db stop

    run das-cli metta load "$metta_file_path"

    assert_failure 1
    assert_line --partial "is not running on port"
    assert_line --partial "Please use 'db start'"
}

@test "Loading a MeTTa file without read permission" {
    local metta_file_path="$test_fixtures_dir/metta/animals.metta"

    chmod a-r "$metta_file_path"

    run das-cli metta load "$metta_file_path"

    assert_failure 1
    assert_line --partial "does not have correct permissions."

    chmod a+r "$metta_file_path"
}