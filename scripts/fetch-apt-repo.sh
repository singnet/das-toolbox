#!/bin/bash
# Download the APT repository already published at APT_REPO_URL.
# The destination is the prior state for scripts/build-apt-repo.sh.
# A missing repository leaves the destination empty so the first publication
# can start a new index.

set -euo pipefail

if [ "$#" -ne 2 ]; then
    echo "Usage: $0 <repository-url> <destination>" >&2
    exit 1
fi

repo_url=$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')
repo_url=${repo_url%/}
dest=$2
codename=${APT_CODENAME:-stable}

rm -rf "$dest"
mkdir -p "$dest"

release_file=$(mktemp)
if ! curl -fsSL "${repo_url}/dists/${codename}/Release" -o "$release_file"; then
    echo "No published repository at ${repo_url}; this run starts the index."
    rm -f "$release_file"
    exit 0
fi

mkdir -p "${dest}/dists/${codename}"
mv "$release_file" "${dest}/dists/${codename}/Release"

is_safe_relative_path() {
    case "$1" in
        ""|/*|*..*)
            return 1
            ;;
    esac
}

download_relative() {
    local relative="$1"

    if ! is_safe_relative_path "$relative"; then
        echo "Skipping unsafe repository path: ${relative}" >&2
        return 0
    fi

    mkdir -p "${dest}/$(dirname "$relative")"
    curl -fsSL "${repo_url}/${relative}" -o "${dest}/${relative}"
}

awk '
    /^SHA256:/ { in_sums = 1; next }
    in_sums && /^[A-Za-z0-9]+:/ { in_sums = 0 }
    in_sums && NF >= 3 { print $3 }
' "${dest}/dists/${codename}/Release" | while IFS= read -r relative; do
    download_relative "dists/${codename}/${relative}"
done

find "${dest}/dists" -type f -name Packages | while IFS= read -r packages_file; do
    awk '/^Filename: / { print $2 }' "$packages_file" | while IFS= read -r relative; do
        download_relative "$relative"
    done
done

for relative in \
    db/checksums.db \
    db/contents.cache.db \
    db/packages.db \
    db/references.db \
    db/release.caches.db \
    db/version \
    conf/distributions \
    conf/options
do
    mkdir -p "${dest}/$(dirname "$relative")"
    if ! curl -fsSL "${repo_url}/${relative}" -o "${dest}/${relative}"; then
        rm -f "${dest}/${relative}"
    fi
done

if [ -f "${dest}/db/packages.db" ]; then
    echo "Downloaded published repository state into ${dest}"
else
    echo "Published repository has no reprepro database. Pool packages were downloaded and will be indexed again."
fi
