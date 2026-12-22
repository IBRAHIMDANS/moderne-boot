Name:           moderne-boot
Version:        1.0.1
Release:        1%{?dist}
Summary:        Modern boot theme for GRUB, Plymouth and rEFInd, with a settings manager
License:        MIT
URL:            https://github.com/IBRAHIMDANS/moderne-boot
Source0:        %{url}/releases/download/v%{version}/moderne-boot
Source1:        %{url}/releases/download/v%{version}/moderne-boot-%{version}.tar.gz
BuildArch:      noarch
%global app_id  io.github.ibrahimdans.ModerneBoot
Requires:       python3 >= 3.9
Requires:       grub2-tools
# The boot entry filter runs awk: declare it instead of relying on the base install.
Requires:       /usr/bin/awk
Recommends:     newt
Recommends:     python3-gobject
Recommends:     gtk4
Recommends:     libadwaita
Recommends:     os-prober
Recommends:     ImageMagick

%description
Four styles plus a high contrast one, accent colors, fonts, short and hidden entries, a theme switch
in the GRUB menu, imported community themes and a settings manager (terminal and GTK).

%prep
%setup -q -T -b 1 -n moderne-boot-%{version}

%install
install -Dm755 %{SOURCE0} %{buildroot}%{_bindir}/moderne-boot
install -Dm644 packaging/moderne-boot.1 %{buildroot}%{_mandir}/man1/moderne-boot.1
install -Dm644 src/moderne_boot/app.desktop %{buildroot}%{_datadir}/applications/%{app_id}.desktop
install -Dm644 packaging/%{app_id}.metainfo.xml %{buildroot}%{_metainfodir}/%{app_id}.metainfo.xml
install -Dm644 src/moderne_boot/icon.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/%{app_id}.svg
%{buildroot}%{_bindir}/moderne-boot completion bash | install -Dm644 /dev/stdin %{buildroot}%{_datadir}/bash-completion/completions/moderne-boot
%{buildroot}%{_bindir}/moderne-boot completion zsh | install -Dm644 /dev/stdin %{buildroot}%{_datadir}/zsh/site-functions/_moderne-boot

%post
%{_bindir}/moderne-boot remove-archive-copy || :

%preun
if [ "$1" = 0 ] && [ -f /etc/moderne-boot.conf ]; then
  %{_bindir}/moderne-boot uninstall || :
fi

%files
%license LICENSE
%{_bindir}/moderne-boot
%{_mandir}/man1/moderne-boot.1*
%{_datadir}/applications/%{app_id}.desktop
%{_metainfodir}/%{app_id}.metainfo.xml
%{_datadir}/icons/hicolor/scalable/apps/%{app_id}.svg
%{_datadir}/bash-completion/completions/moderne-boot
%{_datadir}/zsh/site-functions/_moderne-boot

%changelog
* Mon Dec 22 2026 Ibrahima DANSOKO <25392908+IBRAHIMDANS@users.noreply.github.com> - 1.0.1-1
- Remove the archive copy on install, declare awk

* Sun Dec 21 2026 Ibrahima DANSOKO <25392908+IBRAHIMDANS@users.noreply.github.com> - 1.0.0-1
- First package
