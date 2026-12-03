# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

## Obside release check (GitHub Releases)

# Variables:
#   $version (string) - The newer Obside version, for example "161.0.2-1".
obside-update-available = { -brand-short-name } { $version } is available.
obside-update-open-release =
    .label = View release
    .accesskey = V

obside-update-check-enabled =
    .label = Notify me when a new version is released
    .description = Checks the { -brand-short-name } releases page on GitHub once a day. Nothing is downloaded or installed automatically.
obside-update-check-now =
    .label = Check now

# Variables:
#   $version (string) - The newer Obside version.
obside-update-check-available =
    .message = { -brand-short-name } { $version } is available.
obside-update-check-current =
    .message = { -brand-short-name } is up to date.
obside-update-check-error =
    .message = Could not check for a new version. Please try again later.
