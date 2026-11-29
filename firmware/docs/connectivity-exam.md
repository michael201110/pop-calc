# Connectivity and restricted-mode foundation

Espressif [ESP-Hosted-MCU](https://github.com/espressif/esp-hosted-mcu) is the preferred future P4↔C6 radio transport. The module already reserves P4GPIO14–19 for SDIO,GPIO6 handshake andGPIO54 C6 reset; actual slave firmware/version, handshake/reset sequencing, power domain and supported transport configuration must match the delivered module. Never instantiate a second C6 or use these GPIOs for unrelated keys. The saved official README is under hardware/validation/phase8/. No hosted dependency or C6 firmware was flashed in this phase.

Radio packets, system control and future compute jobs have separate API classes. Unavailable transport returns UNAVAILABLE; restricted mode denies requests; compute requests always return BLOCKED. Adding offload needs framing/version/length/timeouts/cancellation, independent queues and benchmarks including serialisation/transfer/scheduling. C6 numerical capability and radio scheduling do not justify promising faster mathematics. Current code performs no network communication.

## First boot on a new board

A new board starts in restricted recovery until its first mode record is installed. After confirming the silicon and bench power on a new Rev3 unit, build the separate headless commissioning image from the checkout root.

    python firmware/tools/build_idf.py rev3 --first-unit-commissioning

The verified build archive includes the app, bootloader and manifest for an ESP32-P4 v3.1–v3.99 with 16 MB flash. [Rev3 commissioning image](../validation/target-images/popcalc-rev3-commissioning.zip)

Install that image on the new unit with its default NVS partition intact, and open its USB Serial/JTAG console. Enter `commission virgin normal` once and look for `First-unit commissioning: OK`. The command requires an erased NVS partition at boot and at the time of the write, a successful ESP-IDF NVS check, and an absent mode namespace. It reports success only after a separate read confirms the initial normal record. The commissioning image preserves a nonblank partition without running NVS recovery.

Install the normal or qualified Focus application with the same partition table, preserving NVS across the upload. On the following boot the application reads the normal record. Use the commissioning image only on the bench under the builder's physical control. A non-OK result needs storage inspection. Preserve the partition so that an existing exam lock or storage fault remains observable. [Target build profiles](build.md)

## Exam lock and D50

On the physical keypad, open **SET**, select **Start exam lock**, then press **=** twice as two separate presses. The prompt between the presses makes the session change explicit. The firmware cancels pending work, clears the current user workspace, blocks camera and photo access, disables session saves, and locks symbolic algebra, calculus and exact tools. Exam-session calculations still work. Pressing any other key cancels the confirmation prompt.

The running application stays restricted when it cannot commit or reread the lock record. On restart the device reads the record before loading user data. A confirmed record restores the lock. An unavailable or invalid record selects restricted recovery and leaves the indicator dark. A failed write can leave a previous valid record in place. In that case the current session displays the failure, and the indicator stays dark.

The physical indicator is an opt-in for bring-up on the matching PCB and Waveshare module. The ESP-IDF build must have the primary and secondary consoles disabled, with the pop!calc serial diagnostics off. In menuconfig, select **pop!calc engineering gates → Enable verified software-lock indicator on D50** after the hardware checks. The [exam-indicator defaults overlay](../sdkconfig.exam-indicator) sets these choices for an isolated build directory. After bench qualification use the physical keyboard and the qualified Focus panel profile for entry. Two green flashes every two seconds mean the running application has confirmed the saved lock, drained pre-lock work and read back low on the module C6 reset line. The LCD keeps **EXAM LOCK** visible, including during Shift or Alpha. If the repeated flashes are missing, use the indicator as unverified. GPIO readback checks the electrical output state. Light-guide visibility depends on the assembled unit. [D50 hardware and acceptance checks](../../hardware/docs/exam-mode-hardware.md)

The application has no ordinary exam-lock exit. The first-unit bench command cannot change an existing lock. Full flash erasure destroys the evidence that a board was previously commissioned, so examination deployment would need a controlled provisioning and firmware recovery procedure. The P4 and C6 share power, and ESP-IDF console settings leave boot and debug access as separate security surfaces. Hardware isolation, secure boot, anti-rollback and independent examination-authority evaluation remain release gates. See the [exam threat model](../../docs/phase27-exam-threat-model.md).
