# syshealth-notify

Shows a desktop notification when a filesystem becomes read-only or the kernel reports filesystem,
disk, hardware or internal errors. Without it, you often only notice when programs fail to save.

> **Changes can no longer be saved**
>
> The system has stopped writing to a disk, usually to protect your data after an error. New changes
> to files on it will be lost. Save open work to a USB stick or network drive and back up important
> files before you restart the computer.
>
> Technical details: /dev/nvme0n1p3 on / became read-only\
> Full report: /run/user/1000/syshealth-notify/report-20260101-120000.txt (deleted on restart, copy
> it to a USB stick first)

The text is meant for everyone, the report for whoever investigates the problem. It contains the
kernel messages, the kernel version, the state of all disk filesystems and their error counters.

## What it watches

| Source | Detects |
| --- | --- |
| `/proc/self/mountinfo` | a disk filesystem became read-only |
| `/sys/fs/btrfs`, `/sys/fs/ext4` | error counters increased, also since the last session |
| `/dev/kmsg` | kernel messages about filesystem, I/O, hardware (MCE) and kernel errors |

It does not use the systemd journal: if the root filesystem fails, journald often cannot store the
messages that explain why. It is a single Python script that runs in your session without root.

It does not check SMART values, free space or crashed programs. KDE Plasma covers those with
`plasma-disks`, the free space notifier and DrKonqi.

## Installation

Requirements: Linux, Python 3.9 or newer, dbus-python (`dev-python/dbus-python` on Gentoo,
`python3-dbus` on Debian, Ubuntu and Fedora, `python-dbus` on Arch) and a desktop that implements
`org.freedesktop.Notifications`, such as KDE Plasma, GNOME or Xfce. Developed on KDE Plasma 6, other
desktops are untested.

```sh
make install PREFIX=$HOME/.local
systemctl --user daemon-reload
systemctl --user enable --now syshealth-notify.service
~/.local/bin/syshealth-notify --test
```

The service starts with `graphical-session.target`. If your desktop does not use that target, add
`syshealth-notify` to its autostart programs instead.

To remove it:

```sh
systemctl --user disable --now syshealth-notify.service
make uninstall PREFIX=$HOME/.local
```

### Access to kernel messages

Some distributions set `kernel.dmesg_restrict=1`. Kernel messages are not monitored then, and the
service logs a warning. Read-only filesystems and error counters are still detected. To allow all
local users to read kernel messages, set `kernel.dmesg_restrict=0` in `/etc/sysctl.d/`.

## Usage

```
syshealth-notify                  run the monitor
syshealth-notify --test           send a sample notification
syshealth-notify --dry-run        print instead of notifying
syshealth-notify --replay FILE    show which lines of a saved dmesg output would notify
syshealth-notify --ignore REGEX   ignore matching kernel messages (can be repeated)
```

Reports are written to `$XDG_RUNTIME_DIR/syshealth-notify` (in RAM) and copied to
`~/.local/state/syshealth-notify` if the disk still accepts it. They can contain file names and
hardware details, so read them before you share them.

## Limitations

- A filesystem that you remount read-only yourself is reported, too.
- If a disk disappears completely, the notification may fail, because the desktop needs it as well.
- Nothing is shown when nobody is logged in. Kernel messages of the current boot and increased error
  counters are reported at the next login.

## Development

`make check` runs the tests. Rules and texts are in `RULES` and `MESSAGES` at the top of the script.

## License

MIT
