# Firmware release (ESP32 over-the-air updates)

Sources retrieved 2026-12-11: ESP-IDF Programming Guide, *Over The Air
Updates (OTA)*, v6.1
(https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32c2/api-reference/system/ota.html);
its factory-partition and anti-rollback lines rechecked 2026-12-14.
Recheck a deciding fact against the source when it is older than the release
and against the ESP-IDF version the project uses.

## Find

- `sdkconfig` or `sdkconfig.defaults`: `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`,
  `CONFIG_BOOTLOADER_APP_ANTI_ROLLBACK`, `CONFIG_BOOTLOADER_APP_SECURE_VERSION`.
- The partition table: two OTA app partitions (`ota_0`, `ota_1`) and
  `otadata`.
- Where the firmware calls `esp_ota_mark_app_valid_cancel_rollback()`, and
  what it checks first.
- How devices get updates: your own server, a cloud OTA service, or a manual
  flash; and how devices are grouped.

## Stages

- A bench device, then one small group of real devices, then the fleet in
  growing groups. Stop between groups and read device reports.

## Way back

- With app rollback enabled, a new image boots in a pending-verify state. If
  it calls `esp_ota_mark_app_invalid_rollback_and_reboot()`, or the device
  resets, crashes or loses power before the image is marked valid, the
  bootloader returns to the previous app.
- Once the image calls `esp_ota_mark_app_valid_cancel_rollback()`, it stays,
  even if it is buggy later. Mark valid only after a self-test that covers what
  the release changed (network join, sensor read, the OTA path itself).
- After that point the only way back is stopping the campaign and shipping a
  higher version built from the last good code.
- Only OTA partitions take part in rollback; the factory partition is not
  rolled back.

## Traps

- Anti-rollback: the bootloader refuses an app whose `secure_version` is lower
  than the value in eFuse, and the eFuse value rises when a new app is
  confirmed. The eFuse field is small and its size depends on the chip (the
  ESP32-C2 page cited above gives 4 bits), so each raise spends one of a
  limited number of steps. Check the page for the project's own chip, and
  raise it only for security fixes. With anti-rollback, the partition table
  must have no factory or test partition: neither is supported in that
  scheme.
- A one-way configuration or NVS migration that the previous image cannot
  read: rollback then boots into broken settings.
- A new image that breaks the OTA client itself leaves devices unable to get
  the fix; test the update path from the new image before the fleet.
- Devices offline during the campaign update later, sometimes after the fix.

## Watch

Per-group counts of devices that report the new version, rollback events,
boot loops and resets, and the device's own health signal. Many fleets have
no telemetry; then the watch is a bench soak test plus support reports, and
the plan says so.
