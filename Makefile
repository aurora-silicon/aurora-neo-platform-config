PREFIX ?= /usr
DESTDIR ?=
NMCONFDIR ?= $(PREFIX)/lib/NetworkManager/conf.d
BINDIR ?= $(PREFIX)/bin
UNITDIR ?= $(PREFIX)/lib/systemd/system

all:

check:
	sh tests/run.sh

install:
	install -d $(DESTDIR)$(NMCONFDIR)
	install -m0644 network/networkmanager.conf $(DESTDIR)$(NMCONFDIR)/80-aurora-neo-mt7932.conf
	install -d $(DESTDIR)$(BINDIR) $(DESTDIR)$(UNITDIR)
	install -m0755 wifi/aurora-wifi-driver $(DESTDIR)$(BINDIR)/aurora-wifi-driver
	sed 's|/usr/bin/|$(BINDIR)/|' wifi/aurora-wifi-driver.service > $(DESTDIR)$(UNITDIR)/aurora-wifi-driver.service
	chmod 0644 $(DESTDIR)$(UNITDIR)/aurora-wifi-driver.service

.PHONY: all check install
