#!/bin/sh
#
# Obside overlay: everything Obside adds on top of a LibreWolf-patched tree.
#
# Run from inside the source dir, after scripts/patch.sh has finished (patch.sh
# calls this as its last step). Keeping Obside's steps here, instead of editing
# LibreWolf's own scripts, keeps future LibreWolf rebases to a plain file copy.
#
set -eu

if command -v gpatch >/dev/null 2>&1; then
  patch_cmd=gpatch
else
  patch_cmd=patch
fi

# Bundled extensions (packaged by patches/obside-bundled-extensions.patch)
mkdir -p lw/extensions
cp -v ../settings/distribution/extensions/*.xpi lw/extensions/

# The big Obside UI/feature patch
"$patch_cmd" -p1 -i ../patches/obside-customizations.patch

# patch.sh rewrote hardcoded "Firefox" to "LibreWolf"; make it "Obside"
find . -path '*/appstrings.properties' -exec sed -i 's/LibreWolf/Obside/g' {} \;
