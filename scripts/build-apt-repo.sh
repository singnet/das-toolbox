#!/bin/bash
# Build a signed APT repository from .deb files.
# The output directory is the HTTP root: dists/, pool/, das-toolbox.gpg, setup.sh.

set -euo pipefail

if [ "$#" -ne 2 ]; then
    echo "Usage: $0 <deb-directory> <output-directory>" >&2
    exit 1
fi

deb_dir=$1
output_dir=$2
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

declare -A architectures=()
for deb in "${debs[@]}"; do
    architecture=$(dpkg-deb -f "$deb" Architecture)
    architectures["$architecture"]=1
done
architecture_list="${!architectures[*]}"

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

rm -rf "$output_dir"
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

reprepro -b "$output_dir" includedeb "$codename" "${debs[@]}"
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

rm -rf "$output_dir/db" "$output_dir/conf"

echo "APT repository written to $output_dir"
echo "Codename: $codename"
echo "Architectures: $architecture_list"
echo "Packages:"
printf '  %s\n' "${debs[@]}"
