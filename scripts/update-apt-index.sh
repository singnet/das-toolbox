#!/bin/bash
# Add .deb files to an existing APT Packages index and sign Release.
# Reads apt-state/Packages. Writes only the index files under apt-state/dists
# and apt-state/upload-manifest. Does not copy or delete repository debs.

set -euo pipefail

if [ "$#" -ne 2 ]; then
    echo "Usage: $0 <deb-directory> <state-directory>" >&2
    exit 1
fi

deb_dir=$1
state_dir=$2
codename=${APT_CODENAME:-stable}
packages_rel="main/binary-amd64/Packages"
packages_gz_rel="main/binary-amd64/Packages.gz"
index_dir="${state_dir}/dists/${codename}/main/binary-amd64"
release_dir="${state_dir}/dists/${codename}"

if [ -z "${APT_GPG_PRIVATE_KEY:-}" ]; then
    echo "APT_GPG_PRIVATE_KEY is required." >&2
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

packages_file="${state_dir}/Packages"
if [ ! -f "$packages_file" ]; then
    : > "$packages_file"
fi

updated_packages=$(mktemp)
cp "$packages_file" "$updated_packages"

for deb in "${debs[@]}"; do
    filename="pool/main/d/das-toolbox/$(basename "$deb")"

    stanza_dir=$(mktemp -d)
    cp "$deb" "${stanza_dir}/"
    stanza=$(
        cd "$stanza_dir"
        apt-ftparchive packages .
    )
    rm -rf "$stanza_dir"
    stanza=$(printf '%s\n' "$stanza" | awk -v filename="$filename" '
        /^Filename: / { print "Filename: " filename; next }
        { print }
    ')

    printf '%s\n\n' "$stanza" >> "$updated_packages"
    printf '%s\t%s\n' "$deb" "$filename"
done > "${state_dir}/upload-manifest"

mkdir -p "$index_dir" "$release_dir"
cp "$updated_packages" "${index_dir}/Packages"
if [ -s "${index_dir}/Packages" ] && [ -n "$(tail -c 1 "${index_dir}/Packages")" ]; then
    printf '\n' >> "${index_dir}/Packages"
fi
gzip -n -c "${index_dir}/Packages" > "${index_dir}/Packages.gz"
rm -f "$updated_packages"

hash_line() {
    local command="$1"
    local file="$2"
    local relative="$3"
    local sum size

    sum=$("$command" "$file" | awk '{ print $1 }')
    size=$(stat -c '%s' "$file")
    printf ' %s %s %s\n' "$sum" "$size" "$relative"
}

release_file="${release_dir}/Release"
cat > "$release_file" <<EOF
Origin: DAS Toolbox
Label: DAS Toolbox
Suite: ${codename}
Codename: ${codename}
Architectures: amd64
Components: main
Date: $(LC_ALL=C date -Ru)
EOF
{
    printf 'MD5Sum:\n'
    hash_line md5sum "${index_dir}/Packages" "$packages_rel"
    hash_line md5sum "${index_dir}/Packages.gz" "$packages_gz_rel"
    printf 'SHA1:\n'
    hash_line sha1sum "${index_dir}/Packages" "$packages_rel"
    hash_line sha1sum "${index_dir}/Packages.gz" "$packages_gz_rel"
    printf 'SHA256:\n'
    hash_line sha256sum "${index_dir}/Packages" "$packages_rel"
    hash_line sha256sum "${index_dir}/Packages.gz" "$packages_gz_rel"
} >> "$release_file"

sign_release() {
    if [ -n "${APT_GPG_PASSPHRASE:-}" ]; then
        gpg --batch --yes --pinentry-mode loopback --passphrase-fd 3 \
            --local-user "$fingerprint" "$@" 3<<< "$APT_GPG_PASSPHRASE"
    else
        gpg --batch --yes --pinentry-mode loopback \
            --local-user "$fingerprint" "$@"
    fi
}

sign_release --clearsign --output "${release_dir}/InRelease" "$release_file"
sign_release --detach-sign --output "${release_dir}/Release.gpg" "$release_file"
