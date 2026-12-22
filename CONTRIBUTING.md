# Contributing

Bug reports and pull requests are welcome at
[github.com/eseifert/syshealth-notify](https://github.com/eseifert/syshealth-notify/issues).

## Reporting a missed or false alarm

Include:

- the kernel message in question, as printed by `dmesg`
- the kernel version (`uname -r`), distribution and desktop
- the output of `syshealth-notify --replay FILE` for a saved `dmesg` output with that message

Reports and kernel logs can contain file names, serial numbers and host names. Remove what you do
not want to publish.

## Changing the code

- Run `make check` before you open a pull request. The tests need only Python.
- Add new kernel messages to `RULES` together with a test case in `ClassifyTest`. For a false alarm,
  add the message to `test_not_reported`.
- Keep the texts in `MESSAGES` to one or two short sentences without technical terms: what happened
  and what to do. Technical details belong in the report.
- Keep the tool small: one file, no root, and no dependency besides dbus-python.
- Do not start other programs or read the journal in the monitor. Both can fail together with the
  disk that the monitor should report.
- If you change the ebuild in `packaging/gentoo`, test it with `ebuild FILE clean test install`.
