#!/bin/bash
# Build an APT Repo.
#
# Every version already present in the prior repository stays in the index.
# Debs passed to this run are added. Publishing the same package version again
# replaces only that version. The output keeps the reprepro database and pool
# so the next publication can continue from this state.
#
# The output directory is the HTTP root: dists/, pool/, db/, conf/,
# das-toolbox.gpg, setup.sh.

set -euo pipefail

if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
    echo "Usage: $0 <deb-directory> <output-directory> [prior-repository]" >&2
    exit 1
fi

deb_dir=$1
output_dir=$2
prior_dir=${3:-}
codename=${APT_CODENAME:-stable}
if [ -z "${APT_REPO_URL:-}" ]; then
    echo "APT_REPO_URL is required." >&2
    exit 1
fi
repo_url=$(printf '%s' "$APT_REPO_URL" | tr '[:upper:]' '[:lower:]')
repo_url=${repo_url%/}

if [ -z "${APT_GPG_PRIVATE_KEY:-}" ]; then
    echo "APT_GPG_PRIVATE_KEY is required to sign the repository." >&2
    exit 1
fi

if [ ! -d "$deb_dir" ]; then
    echo "Package directory not found: $deb_dir" >&2
    exit 1
fi

mapfile -t debs < <(find "$deb_dir" -type f -name '*.deb' | sort)
if [ "${#debs[@]}" -eq 0 ]; then
    echo "No .deb package found in $deb_dir" >&2
    exit 1
fi

gpg_home=$(mktemp -d)
chmod 700 "$gpg_home"
cleanup() {
    rm -rf "$gpg_home"
}
trap cleanup EXIT

export GNUPGHOME="$gpg_home"
cat > "$GNUPGHOME/gpg.conf" <<'EOF'
batch
no-tty
pinentry-mode loopback
EOF
cat > "$GNUPGHOME/gpg-agent.conf" <<'EOF'
allow-loopback-pinentry
default-cache-ttl 600
max-cache-ttl 600
EOF

key_file=$(mktemp)
chmod 600 "$key_file"
printf '%s\n' "$APT_GPG_PRIVATE_KEY" > "$key_file"
if [ -n "${APT_GPG_PASSPHRASE:-}" ]; then
    gpg --batch --yes --pinentry-mode loopback --passphrase-fd 3 --import "$key_file" 3<<< "$APT_GPG_PASSPHRASE"
else
    gpg --batch --yes --import "$key_file"
fi
rm -f "$key_file"

fingerprint=$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1 == "fpr" { print $10; exit }')
if [ -z "$fingerprint" ]; then
    echo "No secret key found in APT_GPG_PRIVATE_KEY." >&2
    exit 1
fi

if [ -n "${APT_GPG_PASSPHRASE:-}" ]; then
    printf 'sign' | gpg --batch --yes --pinentry-mode loopback --passphrase-fd 3 \
        --local-user "$fingerprint" --sign --output /dev/null 3<<< "$APT_GPG_PASSPHRASE"
fi

has_prior_database=0
if [ -n "$prior_dir" ] && [ -f "${prior_dir}/db/packages.db" ]; then
    has_prior_database=1
fi

rm -rf "$output_dir"
mkdir -p "$output_dir"
if [ -n "$prior_dir" ] && [ -d "$prior_dir" ]; then
    cp -a "${prior_dir}/." "$output_dir/"
fi

declare -A architectures=()
declare -A debs_to_add=()

remember_architecture() {
    local deb="$1"
    local architecture

    architecture=$(dpkg-deb -f "$deb" Architecture)
    architectures["$architecture"]=1
}

if [ -d "${output_dir}/pool" ]; then
    while IFS= read -r -d '' existing_deb; do
        remember_architecture "$existing_deb"
        if [ "$has_prior_database" -eq 0 ]; then
            package_name=$(dpkg-deb -f "$existing_deb" Package)
            package_version=$(dpkg-deb -f "$existing_deb" Version)
            debs_to_add["${package_name}|${package_version}"]=$existing_deb
        fi
    done < <(find "${output_dir}/pool" -type f -name '*.deb' -print0)
fi

for deb in "${debs[@]}"; do
    remember_architecture "$deb"
    package_name=$(dpkg-deb -f "$deb" Package)
    package_version=$(dpkg-deb -f "$deb" Version)
    debs_to_add["${package_name}|${package_version}"]=$deb
done

if [ "${#architectures[@]}" -eq 0 ]; then
    echo "No package architectures found." >&2
    exit 1
fi
architecture_list="${!architectures[*]}"

if [ "$has_prior_database" -eq 0 ]; then
    rm -rf "${output_dir}/dists" "${output_dir}/db"
fi

mkdir -p "$output_dir/conf"
cat > "$output_dir/conf/distributions" <<EOF
Origin: DAS Toolbox
Label: DAS Toolbox
Codename: ${codename}
Architectures: ${architecture_list}
Components: main
SignWith: ${fingerprint}
EOF
cat > "$output_dir/conf/options" <<'EOF'
verbose
EOF

version_is_published() {
    local package_name="$1"
    local package_version="$2"
    local listed

    listed=$(reprepro -b "$output_dir" list "$codename" "$package_name" 2>/dev/null || true)
    printf '%s\n' "$listed" | awk -v version="$package_version" '$NF == version { found = 1 } END { exit found ? 0 : 1 }'
}

for package_key in "${!debs_to_add[@]}"; do
    deb=${debs_to_add[$package_key]}
    package_name=${package_key%%|*}
    package_version=${package_key#*|}

    if [ "$has_prior_database" -eq 1 ] && version_is_published "$package_name" "$package_version"; then
        reprepro -b "$output_dir" remove "$codename" "$package_name" "$package_version"
    fi

    reprepro -b "$output_dir" includedeb "$codename" "$deb"
done

gpg --batch --export "$fingerprint" > "$output_dir/das-toolbox.gpg"
: > "$output_dir/.nojekyll"

cat > "$output_dir/setup.sh" <<EOF
#!/bin/bash
set -euo pipefail

repo_url="${repo_url}"
keyring=/usr/share/keyrings/das-toolbox.gpg

install -d /usr/share/keyrings
wget -qO "\$keyring" "\${repo_url}/das-toolbox.gpg"
echo "deb [signed-by=\${keyring}] \${repo_url} ${codename} main" > /etc/apt/sources.list.d/das-toolbox.list
apt-get update
EOF
chmod 755 "$output_dir/setup.sh"

echo "APT repository written to $output_dir"
echo "Codename: $codename"
echo "Architectures: $architecture_list"
if [ "$has_prior_database" -eq 1 ]; then
    echo "Kept the published reprepro database and added:"
else
    echo "Indexed packages:"
fi
for deb in "${debs_to_add[@]}"; do
    printf '  %s\n' "$deb"
done
