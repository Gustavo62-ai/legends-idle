#!/bin/bash
# vcpkg x-script: baixa arquivos; tarballs do GitHub sao recriados via git (codeload bloqueado no proxy)
url="$1"; sha="$2"; dst="$3"
if [[ "$url" =~ ^https://github.com/([^/]+)/([^/]+)/archive/(refs/(tags|heads)/)?(.+)\.(tar\.gz|zip)$ ]]; then
  o=${BASH_REMATCH[1]}; r=${BASH_REMATCH[2]}; ref=${BASH_REMATCH[5]}; fmt=${BASH_REMATCH[6]}
  cache=${VCPKG_GITCACHE:-$HOME/.gitcache}/${o}__${r}
  [ -d "$cache" ] || git clone -q --bare --filter=blob:none "https://github.com/$o/$r.git" "$cache" || exit 1
  git -C "$cache" rev-parse -q --verify "$ref^{commit}" >/dev/null || git -C "$cache" fetch -q origin "$ref" "+refs/tags/*:refs/tags/*" || git -C "$cache" fetch -q origin "$ref"
  rv=$ref; git -C "$cache" rev-parse -q --verify "$ref^{commit}" >/dev/null || rv=FETCH_HEAD
  for pre in "$r-$ref" "$r-${ref#v}"; do
    if [ "$fmt" = "zip" ]; then git -C "$cache" archive --format=zip --prefix="$pre/" "$rv" > "$dst"
    else git -C "$cache" -c tar.tar.gz.command='gzip -cn' archive --format=tar.gz --prefix="$pre/" "$rv" > "$dst"; fi
    got=$(sha512sum "$dst" | cut -d' ' -f1)
    [ "$got" = "$sha" ] && exit 0
  done
  echo "sha mismatch for $url" >&2; exit 1
fi
if [[ "$url" =~ ^https://github.com/([^/]+)/([^/]+)/(commit|pull/[0-9]+/commits)/([0-9a-f]{7,40})\.(patch|diff) ]]; then
  o=${BASH_REMATCH[1]}; r=${BASH_REMATCH[2]}; c=${BASH_REMATCH[4]}; kind=${BASH_REMATCH[5]}
  cache=${VCPKG_GITCACHE:-$HOME/.gitcache}/${o}__${r}
  [ -d "$cache" ] || git clone -q --bare --filter=blob:none "https://github.com/$o/$r.git" "$cache" || exit 1
  git -C "$cache" cat-file -e "$c^{commit}" 2>/dev/null || git -C "$cache" fetch -q origin "$c" || exit 1
  if [ "$kind" = patch ]; then git -C "$cache" format-patch -1 --stdout --full-index --no-signature "$c" > "$dst"
  else git -C "$cache" diff --full-index "$c^" "$c" > "$dst"; fi
  [ "$(sha512sum "$dst" | cut -d' ' -f1)" = "$sha" ] && exit 0
  echo "sha mismatch $url" >&2; exit 1
fi
# GitLab (freedesktop etc.): recria o tarball a partir de um espelho git acessível
if [[ "$url" =~ ^https://(gitlab\.[^/]+)/(.+)/([^/]+)/-/archive/([^/]+)/([^/]+)\.tar\.gz$ ]]; then
  host=${BASH_REMATCH[1]}; o=${BASH_REMATCH[2]}; r=${BASH_REMATCH[3]}; ref=${BASH_REMATCH[4]}; pre=${BASH_REMATCH[5]}
  for mirror in "https://github.com/$o/$r.git" "https://gitlab.com/$o/$r.git"; do
    cache=${VCPKG_GITCACHE:-$HOME/.gitcache}/gl_${o//\//_}__${r}
    [ -d "$cache" ] || git clone -q --bare --filter=blob:none "$mirror" "$cache" 2>/dev/null || { rm -rf "$cache"; continue; }
    git -C "$cache" rev-parse -q --verify "$ref^{commit}" >/dev/null || git -C "$cache" fetch -q origin "$ref" 2>/dev/null || continue
    git -C "$cache" -c tar.tar.gz.command='gzip -cn' archive --format=tar.gz --prefix="$pre/" "$ref" > "$dst"
    [ "$(sha512sum "$dst" | cut -d' ' -f1)" = "$sha" ] && exit 0
  done
fi
# Arquivos de origem que o Ubuntu guarda idênticos (tarballs .orig)
try_url() { curl -fsSL "$1" -o "$dst" 2>/dev/null && [ "$(sha512sum "$dst" | cut -d' ' -f1)" = "$sha" ]; }
fname=${url##*/}
if [[ "$fname" =~ ^([A-Za-z0-9+.-]+)-([0-9][0-9A-Za-z.]*)\.(tar\.(gz|xz|bz2)|tgz)$ ]]; then
  pkg=${BASH_REMATCH[1]}; ver=${BASH_REMATCH[2]}; ext=${BASH_REMATCH[3]}
  first=${pkg:0:1}; [[ "$pkg" == lib* ]] && first=${pkg:0:4}
  for comp in main universe; do
    try_url "http://archive.ubuntu.com/ubuntu/pool/$comp/$first/$pkg/${pkg}_${ver}.orig.$ext" && exit 0
  done
fi
case "$url" in
  https://www.boost.org/LICENSE_1_0.txt|https://boost.org/LICENSE_1_0.txt) url=https://raw.githubusercontent.com/boostorg/boost/master/LICENSE_1_0.txt;;
esac
curl -fsSL "$url" -o "$dst" || exit 1
[ -z "$sha" ] || [ "$(sha512sum "$dst" | cut -d' ' -f1)" = "$sha" ] || { echo "sha mismatch $url" >&2; exit 1; }
