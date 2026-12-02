#!/usr/bin/env bash
# Prepara o gerador de quiz neon num Linux (rotina na nuvem).
# As fontes vem do registro do npm (pacotes @fontsource, licenca OFL), porque a rede da nuvem bloqueia o GitHub raw.
set -e
cd "$(dirname "$0")"
python3 -m pip install -q -r requirements.txt
mkdir -p fontes

baixar() {  # pacote arquivo
  [ -s "fontes/$2" ] && return 0
  tmp=$(mktemp -d)
  url=$(curl -s "https://registry.npmjs.org/$1/latest" | python3 -c "import sys,json;print(json.load(sys.stdin)['dist']['tarball'])" 2>/dev/null || true)
  if [ -n "$url" ]; then
    curl -sL "$url" | tar -xz -C "$tmp"
  else
    (cd "$tmp" && npm pack "$1" --silent >/dev/null && tar -xzf ./*.tgz)
  fi
  cp "$tmp/package/files/$2" "fontes/$2"
  rm -rf "$tmp"
}
baixar @fontsource/anton anton-latin-400-normal.woff
baixar @fontsource/barlow-semi-condensed barlow-semi-condensed-latin-700-normal.woff
python3 -c "import nucleo, imageio_ffmpeg; print('ok, ffmpeg em', imageio_ffmpeg.get_ffmpeg_exe())"
