#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
RUNTIME_DIR="${SKILL_DIR}/.runtime"
BIN_DIR="${RUNTIME_DIR}/node_modules/.bin"
VERSION_FILE="${RUNTIME_DIR}/deps-version.txt"
EXPECTED_VERSION="1"

mkdir -p "${RUNTIME_DIR}"

if [[ -x "${BIN_DIR}/qmd" && -x "${BIN_DIR}/marp" && -f "${VERSION_FILE}" ]]; then
  if [[ "$(cat "${VERSION_FILE}")" == "${EXPECTED_VERSION}" ]]; then
    echo "Dependencies already installed."
    echo "qmd=${BIN_DIR}/qmd"
    echo "marp=${BIN_DIR}/marp"
    exit 0
  fi
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "npm is required to install qmd and marp-cli." >&2
  echo "This Codex environment currently exposes node without npm, so install a full Node.js toolchain first if you want qmd/Marp support." >&2
  exit 1
fi

cd "${RUNTIME_DIR}"

if [[ ! -f package.json ]]; then
  printf '%s\n' '{"private":true}' > package.json
fi

npm install @tobilu/qmd @marp-team/marp-cli
printf '%s\n' "${EXPECTED_VERSION}" > "${VERSION_FILE}"

echo "Dependencies installed."
echo "qmd=${BIN_DIR}/qmd"
echo "marp=${BIN_DIR}/marp"
