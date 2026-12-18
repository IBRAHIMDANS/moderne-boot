# Security policy

moderne-boot runs as root to change the boot menu, so security reports are welcome.

## Reporting a vulnerability

Please do not open a public issue. Use the private form instead:
**Security → Report a vulnerability** on the
[GitHub repository](https://github.com/IBRAHIMDANS/moderne-boot/security/advisories/new).

Include the version (`moderne-boot --version` or the package version), the distribution, and the
steps to reproduce. You should get an answer within a week.

## Supported versions

Only the latest release receives fixes.

## Scope

In scope: anything that lets a user without admin rights, a shared `mb1:` code or an imported theme
run code as root, read files they cannot read, or change the boot menu.

Out of scope: limits of GRUB itself. A GRUB password does not stop someone from booting a USB stick;
use disk encryption and Secure Boot for that.
