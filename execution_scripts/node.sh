# SPDX-License-Identifier: MPL-2.0
# Source from the repository root before starting Studio or packaging photos.
major=$(cat .nvmrc)
node_bin=node
if [ "$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || true)" != "$major" ]; then
  node_bin="$HOME/.local/share/s2d/node$major/node_modules/node-linux-x64/bin/node"
  if [ ! -x "$node_bin" ] || [ "$("$node_bin" -p 'process.versions.node.split(".")[0]')" != "$major" ]; then
    echo "S2D Studio requires Node.js $major. Run 'nvm install && nvm use' from the repository root or install Node.js $major on PATH." >&2
    exit 1
  fi
fi
