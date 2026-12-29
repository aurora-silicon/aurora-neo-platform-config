Name:           aurora-neo-platform-config
Version:        0.1.0
Release:        7%{?dist}
Summary:        Platform configuration for the Apple MacBook Neo (J700)
License:        MIT
URL:            https://github.com/aurora-silicon/aurora-neo-platform-config
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  make
Recommends:     NetworkManager-wifi

%description
NetworkManager configuration for the MacBook Neo (J700): keeps the Wi-Fi
station address fixed on mt7932-fullmac and leaves AWDL interfaces to
their controller.
Firmware and per-unit calibration are not included.

%prep
%autosetup

%build

%install
%make_install PREFIX=%{_prefix}

%check
sh tests/run.sh

%files
%license LICENSE
%doc README.md
%{_prefix}/lib/NetworkManager/conf.d/80-aurora-neo-mt7932.conf
%{_bindir}/aurora-wifi-driver
%{_prefix}/lib/systemd/system/aurora-wifi-driver.service

%changelog
* Mon Dec 14 2026 Erik Bourget <erik@ebourget.net> - 0.1.0-7
- Use the shared Apple trackpad palm policy.

* Sat Dec 12 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 0.1.0-6
- Leave AWDL interfaces unmanaged in NetworkManager.

* Mon Oct 19 2026 LiamRay11 <228416644+LiamRay11@users.noreply.github.com> - 0.1.0-5
- Add the J700 trackpad libinput quirk: palms come from the kernel's
  MT_TOOL_PALM, so size-based palm detection is turned off.

* Sun Oct 11 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.1.0-4
- Keep only the NetworkManager Wi-Fi address policy.
