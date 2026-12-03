# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

## Obside release check (GitHub Releases)

# Variables:
#   $version (string) - The newer Obside version, for example "161.0.2-1".
obside-update-available = { -brand-short-name } { $version } sürümü çıktı.
obside-update-open-release =
    .label = Sürümü görüntüle
    .accesskey = S

obside-update-check-enabled =
    .label = Yeni sürüm çıktığında bana haber ver
    .description = { -brand-short-name } sürümler sayfasını GitHub üzerinde günde bir kez kontrol eder. Hiçbir şey otomatik olarak indirilmez veya kurulmaz.
obside-update-check-now =
    .label = Şimdi kontrol et

# Variables:
#   $version (string) - The newer Obside version.
obside-update-check-available =
    .message = { -brand-short-name } { $version } sürümü çıktı.
obside-update-check-current =
    .message = { -brand-short-name } güncel.
obside-update-check-error =
    .message = Yeni sürüm kontrol edilemedi. Lütfen daha sonra tekrar deneyin.
