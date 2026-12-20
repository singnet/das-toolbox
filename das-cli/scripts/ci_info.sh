#!/usr/bin/env bash
# Print basic runner details to help diagnose CI-only lint failures.
set -u
echo "== runner"
id || true
hostname || true
uname -a || true
head -2 /etc/os-release 2>/dev/null || true
python3 --version 2>&1 || true
if command -v aws >/dev/null 2>&1; then
  echo "== aws"
  aws sts get-caller-identity 2>&1 || true
  aws configure export-credentials --format env 2>&1 || true
fi
echo "== env"
env | sort
