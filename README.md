# aurora-neo-platform-config

Platform configuration for the Apple MacBook Neo (J700) running an Aurora
Silicon kernel. The package keeps the permanent Wi-Fi address for scans and
connections on the `mt7932-fullmac` driver.

## Radio

The kernel brings the MT7932 Wi-Fi and Bluetooth functions up: the board device
tree enables the radio bootstrap, udev loads the drivers, and cfg80211 reads
`regulatory.db`. Firmware and per-unit calibration are required and are not
included in this package.

NetworkManager leaves interfaces named `awdl*` to the AWDL controller even
without an AirDrop package installed. The station and AWDL interface share
a driver, so only the interface name selects this policy. The kernel still
needs to keep the station's name and alternative names separate from AWDL.

The regulatory domain comes from wireless-regdb's `setregdomain`: set
`COUNTRY=XX` in `/etc/sysconfig/regdomain`, or leave it unset to derive the
country from the time zone.

## The optional Wi-Fi driver

`aurora-wifi-driver softmac` chooses the experimental `mt7932-softmac` driver
from the next restart on, `aurora-wifi-driver default` goes back, and
`aurora-wifi-driver status` says what is in use. Nothing of it runs unless
somebody asks for it. The Mac always starts with the normal driver. The other
one takes over later, with a ticket in `/etc/aurora-wifi-driver.next` that is
deleted before. After a hang, a crash or a power cut the next start therefore
keeps the normal driver.

## Install

Install the Fedora RPM, or run `make install` as root. The package installs
`/usr/lib/NetworkManager/conf.d/80-aurora-neo-mt7932.conf`,
`/usr/bin/aurora-wifi-driver` and its service, which stays disabled. Reboot to apply
the configuration. Place local overrides under `/etc/NetworkManager/conf.d/`.

Upgrading the RPM removes the old trackpad override. If you installed it
manually, remove `/usr/share/libinput/60-aurora-neo-j700.quirks` to use
the shared Apple trackpad settings.

System sleep, lid and power-button settings follow the distribution and the
user's configuration.

## Build

```sh
make check
make install DESTDIR=/tmp/root
rpmbuild -ba aurora-neo-platform-config.spec
```

For an RPM build, put a source archive named
`aurora-neo-platform-config-0.1.0.tar.gz` in the RPM `SOURCES` directory, with a
matching top-level directory.

## License

MIT, see `LICENSE`.
