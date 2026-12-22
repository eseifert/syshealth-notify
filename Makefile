PREFIX ?= /usr/local
BINDIR ?= $(PREFIX)/bin
UNITDIR ?= $(PREFIX)/share/systemd/user

.PHONY: check install uninstall

check:
	python3 tests/test_syshealth_notify.py

install:
	install -Dm755 syshealth-notify $(DESTDIR)$(BINDIR)/syshealth-notify
	install -d $(DESTDIR)$(UNITDIR)
	sed 's|@BINDIR@|$(BINDIR)|' syshealth-notify.service.in > $(DESTDIR)$(UNITDIR)/syshealth-notify.service
	chmod 644 $(DESTDIR)$(UNITDIR)/syshealth-notify.service

uninstall:
	rm -f $(DESTDIR)$(BINDIR)/syshealth-notify $(DESTDIR)$(UNITDIR)/syshealth-notify.service
