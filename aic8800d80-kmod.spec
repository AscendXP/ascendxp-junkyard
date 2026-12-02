
%if 0%{?fedora}
%global buildforkernels akmod
%global debug_package %{nil}
%global __akmods_install true
%endif

Name:           aic8800d80-kmod
Version:        1.0.0
Release:        1%{?dist}
Summary:        AIC8800D80 Wi-Fi and Bluetooth kernel modules

License:        GPL-2.0-only
URL:            https://github.com/shenmintao/aic8800d80
Source0:        https://github.com/shenmintao/aic8800d80/archive/refs/heads/main.zip

BuildRequires:  kmodtool
BuildRequires:  unzip
BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  elfutils-libelf-devel

Requires:       akmods

%{expand:%(kmodtool --target %{_target_cpu} --repo fedora --kmodname %{name} %{?buildforkernels:--%{buildforkernels}} %{?kernels:--for-kernels "%{?kernels}"} 2>/dev/null)}

%description
AIC8800D80 Wi-Fi and Bluetooth kernel modules for Fedora.
Provides the aic8800_fdrv, aic_load_fw, and aic_zlp_quirk modules.

%prep
%{?kmodtool_check}

%setup -q -c -T

unzip -q %{SOURCE0}

for kernel_version in %{?kernel_versions}; do
    kver="${kernel_version%%___*}"

    mkdir -p "_kmod_build_${kver}"

    cp -a aic8800d80-main/drivers/aic8800/. \
        "_kmod_build_${kver}/"
done

%build
for kernel_version in %{?kernel_versions}; do
    kver="${kernel_version%%___*}"
    kdir="${kernel_version##*___}"

    make %{?_smp_mflags} \
        -C "_kmod_build_${kver}" \
        KVER="${kver}" \
        KDIR="${kdir}"
done

%install
rm -rf %{buildroot}

for kernel_version in %{?kernel_versions}; do
    kver="${kernel_version%%___*}"

    install_dir="%{buildroot}%{kmodinstdir_prefix}${kver}%{kmodinstdir_postfix}"

    mkdir -p "${install_dir}"

    install -m 0755 \
        "_kmod_build_${kver}/aic8800_fdrv/aic8800_fdrv.ko" \
        "${install_dir}/"

    install -m 0755 \
        "_kmod_build_${kver}/aic_load_fw/aic_load_fw.ko" \
        "${install_dir}/"

    install -m 0755 \
        "_kmod_build_${kver}/aic_zlp_quirk/aic_zlp_quirk.ko" \
        "${install_dir}/"
done

%{?akmod_install}
