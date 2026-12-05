%if 0%{?fedora}
%global buildforkernels akmod
%global debug_package %{nil}
%global __strip /bin/true
%global __akmods_install true
%endif
Name:           aic8800d80-legacy-mcu1testing-kmod
Version:        1.0.0
Release:        1%{?dist}
Summary:        AIC8800D80 USB Wi-Fi and Bluetooth kernel modules (legacy MCU1)
License:        GPL-2.0-only
URL:            https://github.com/shenmintao/aic8800d80
Source0:        https://github.com/shenmintao/aic8800d80/archive/refs/heads/legacy-mcu1.zip
BuildRequires:  kmodtool
BuildRequires:  unzip
BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  elfutils-libelf-devel
Requires:       akmods
Conflicts:      aic8800d80-kmod

%{?systemd_ordering}
%{expand:%(kmodtool --target %{_target_cpu} --repo fedora --kmodname %{name} %{?buildforkernels:--%{buildforkernels}} %{?kernels:--for-kernels "%{?kernels}"} 2>/dev/null)}

%description
Out-of-tree AIC8800 USB driver for MCU1 hardware revisions.
Includes Wi-Fi support, Bluetooth firmware loading, USB ZLP quirk
support, udev mode-switch rules, and firmware for MCU1 devices.

%package common
Summary:        Firmware and configuration for AIC8800D80
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
Requires:       usb_modeswitch

%description common
Firmware, udev mode-switch rules, and USB modeswitch configuration
for AIC8800D80 wireless adapters.

%prep
%setup -q -c -T
unzip -q %{SOURCE0}

# Enable the kernel request_firmware() API
sed -i 's/^export CONFIG_USE_FW_REQUEST = n/export CONFIG_USE_FW_REQUEST = y/' \
    aic8800d80-legacy-mcu1/drivers/aic8800/Makefile

grep -q '^export CONFIG_USE_FW_REQUEST = y' \
    aic8800d80-legacy-mcu1/drivers/aic8800/Makefile \
    || { echo "ERROR: could not enable CONFIG_USE_FW_REQUEST"; exit 1; }


for kernel_version in %{?kernel_versions}; do
    kver="${kernel_version%%___*}"

    mkdir -p "_kmod_build_${kver}"

    cp -a aic8800d80-legacy-mcu1/drivers/aic8800/. \
        "_kmod_build_${kver}/"
done

%build
for kernel_version in %{?kernel_versions}; do
    kver="${kernel_version%%___*}"
    kdir="${kernel_version##*___}"

    make V=1 %{?_smp_mflags} \
        -C "_kmod_build_${kver}" \
        KVER="${kver}" \
        KDIR="${kdir}"
done

%install
rm -rf %{buildroot}

# Install kernel modules
for kernel_version in %{?kernel_versions}; do
    kver="${kernel_version%%___*}"

    install_dir="%{buildroot}%{kmodinstdir_prefix}${kver}%{kmodinstdir_postfix}"

    mkdir -p "${install_dir}"

    install -m 0644 \
        "_kmod_build_${kver}/aic8800_fdrv/aic8800_fdrv.ko" \
        "${install_dir}/"

    install -m 0644 \
        "_kmod_build_${kver}/aic_load_fw/aic_load_fw.ko" \
        "${install_dir}/"

    install -m 0644 \
        "_kmod_build_${kver}/aic_zlp_quirk/aic_zlp_quirk.ko" \
        "${install_dir}/"
done

%{?akmod_install}

# Install udev rules
install -Dpm0644 \
    aic8800d80-legacy-mcu1/aic.rules \
    %{buildroot}/usr/lib/udev/rules.d/90-aic8800-mode-switch.rules

# Install USB modeswitch configuration
install -Dpm0644 \
    aic8800d80-legacy-mcu1/usb_modeswitch/1111_1111 \
    %{buildroot}/etc/usb_modeswitch.d/1111:1111

# Install firmware
install -d -m 0755 %{buildroot}/usr/lib/firmware

cp -a aic8800d80-legacy-mcu1/fw/aic8800* \
    %{buildroot}/usr/lib/firmware/

%files common
/usr/lib/udev/rules.d/90-aic8800-mode-switch.rules
%config(noreplace) /etc/usb_modeswitch.d/1111:1111
/usr/lib/firmware/aic8800*

%changelog
* Wed Dec 02 2026 AscendXP <maintainer@example.com> - 1.0.0-1
- Initial Fedora COPR akmod packaging
- Add AIC8800 Wi-Fi, Bluetooth firmware loader, and ZLP quirk modules
- Package upstream firmware, udev rules, and USB modeswitch configuration
