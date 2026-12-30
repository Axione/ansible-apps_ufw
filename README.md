# ansible-apps_ufw

[![Galaxy Role](https://img.shields.io/badge/galaxy-apps_ufw-purple?style=flat)](https://galaxy.ansible.com/lotusnoir/apps_ufw)
[![Version](https://img.shields.io/github/release/lotusnoir/ansible-apps_ufw.svg)](https://github.com/lotusnoir/ansible-apps_ufw/releases/latest)
[![GitHub repo size](https://img.shields.io/github/repo-size/lotusnoir/ansible-apps_ufw?color=orange&style=flat)](https://galaxy.ansible.com/lotusnoir/apps_ufw)
[![downloads](https://img.shields.io/ansible/role/d/lotusnoir/apps_ufw)](https://galaxy.ansible.com/lotusnoir/apps_ufw)
[![License](https://img.shields.io/badge/license-Apache--2.0-brightgreen?style=flat)](https://opensource.org/licenses/Apache-2.0)

<!-- START doctoc generated TOC please keep comment here to allow auto update -->
<!-- DON'T EDIT THIS SECTION, INSTEAD RE-RUN doctoc TO UPDATE -->

<!-- END doctoc generated TOC please keep comment here to allow auto update -->

## Description

Installs UFW (Uncomplicated Firewall), from EPEL on RedHat family, configures it (`/etc/default/ufw`, `before.rules`, `after.rules`), applies a list of rules and enables the firewall.

The rules are applied before the firewall is enabled. **An SSH rule must be in `ufw_rules`**: without any rule, the role fails instead of enabling a firewall which would block every incoming connection.

## Requirements

- `community.general` collection (`ufw` and `modprobe` modules). On EL8 hosts (Python 3.6), use a version which still supports it: 12.x does not.

## Supported platforms

| OS | Versions |
|----|----------|
| Ubuntu | jammy, noble, resolute |
| Debian | bullseye, bookworm, trixie |
| Rocky | 8, 9, 10 |
| OracleLinux | 8, 9, 10 |
| RedHat | 8, 9, 10 |

## Benchmark

Mean time spent in the role during its CI tests, in a container. The second run has nothing to change.

| Distribution | First run | Second run | Tests |
|--------------|----------:|-----------:|------:|
| debian11 | 47.8 s | 25.3 s | 1 |
| debian12 | 59.9 s | 32.3 s | 1 |
| debian13 | 30.5 s | 12.9 s | 1 |
| oraclelinux10 | 289.6 s | 9.3 s | 1 |
| oraclelinux8 | 56.0 s | 10.9 s | 1 |
| oraclelinux9 | 69.6 s | 10.6 s | 1 |
| redhat10 | 42.1 s | 8.8 s | 1 |
| redhat8 | 39.9 s | 9.0 s | 1 |
| redhat9 | 31.9 s | 7.8 s | 1 |
| rocky10 | 57.5 s | 9.4 s | 1 |
| rocky8 | 45.6 s | 10.0 s | 1 |
| rocky9 | 47.3 s | 9.1 s | 1 |
| ubuntu22 | 26.2 s | 6.8 s | 1 |
| ubuntu24 | 16.4 s | 10.4 s | 1 |
| ubuntu26 | 55.9 s | 38.3 s | 1 |
| **Mean** | **61.1 s** | **14.1 s** | 15 |

## Role variables

See [variables](/defaults/main.yml) for the full list with raw defaults.

### Source of the files

| Variable | Default | Description |
|----------|---------|--------------|
| `ufw_epel_release_url` | official URL | RedHat family: epel-release package, URL or path on the host. |
| `ufw_epel_key_url` | official URL | RedHat family: key of EPEL. |

### Install

| Variable | Default | Description |
|----------|---------|--------------|
| `ufw_install_repo` | `true` | RedHat-family only: whether to bootstrap the EPEL repository (GPG key + epel-release package) before installing ufw, since UFW is not available in RedHat-family's base repositories. |

### Rules

| Variable | Default | Description |
|----------|---------|--------------|
| `ufw_rules` | `[]` | List of rule dicts, applied in order, with the options of `community.general.ufw` (comment, delete, direction, from_ip, from_port, insert, interface, interface_in, interface_out, log, name, proto, route, rule, to_ip, to_port, ...). An unknown key is an error (ignored when `ufw_rules_batch` is false). |
| `ufw_rules_batch` | `true` | Apply the whole list in one task, with the `ufw_apply` module of the role. `false`: one task for each rule, with `community.general.ufw`. |
| `ufw_remove_package_rules` | `true` | RedHat family: remove the rules shipped by the EPEL package (`allow SSH` from anywhere, `allow to 224.0.0.251 app mDNS`, and its IPv6 equivalent) once `ufw_rules` is applied. Nothing is removed when `ufw_rules` is empty; the SSH rule is kept, with a message, when no rule of the list clearly opens the port 22 (a rule on the loopback or with `to_ip` does not count, and with `IPV6: "yes"` a rule must also cover IPv6); a profile used in the list is kept. |

### Manage config

| Variable | Default | Description |
|----------|---------|--------------|
| `ufw_start_service` | `true` | Enable the firewall once the rules are applied. |
| `ufw_manage_config` | `true` | Whether to template ufw_config into ufw_config_file at all — if false, the role installs/enables UFW and applies rules but leaves /etc/default/ufw untouched. |
| `ufw_config_file` | `/etc/default/ufw` | Destination path for the main UFW defaults file. |
| `ufw_config` | see defaults (dict) | Content of /etc/default/ufw: IPV6 (no), DEFAULT_INPUT_POLICY (DROP), DEFAULT_OUTPUT_POLICY (ACCEPT), DEFAULT_FORWARD_POLICY (DROP), DEFAULT_APPLICATION_POLICY (SKIP), MANAGE_BUILTINS (no), IPT_SYSCTL (/etc/ufw/sysctl.conf), IPT_MODULES (empty). |
| `ufw_sysctl` | `{}` | Kernel parameters set by ufw, for example `net/ipv4/conf/all/log_martians: 1`. Only the listed keys are changed. |
| `ufw_sysctl_file` | `/etc/ufw/sysctl.conf` | File of these parameters, the one of `IPT_SYSCTL` in `ufw_config`. |

### Before/after rules

| Variable | Default | Description |
|----------|---------|--------------|
| `ufw_docker` | `false` | Filter the published ports of Docker with the `ufw route` rules (`DOCKER-USER` chain in `after.rules`): connections coming from outside of the private networks are then blocked unless allowed. |
| `ufw_icmp_check_disable` | `false` | Accept every ICMP type, and no longer drop packets of an invalid state. |
| `ufw_before_rules` | `[]` | Extra raw rule lines inserted into the templated before.rules file. |
| `ufw_before_nat_rules` | `[]` | Extra raw rule lines inserted into the NAT table section of the templated before.rules file. |
| `ufw_after_rules` | `[]` | Extra raw rule lines inserted into the templated after.rules file. |

### Notes

> By default, the rules are applied in one task by the `ufw_apply` module of the role (`library/`). `community.general.ufw` runs the same ufw commands, but takes about one second for each rule: set `ufw_rules_batch: false` to go back to it.
>
> The rules of `ufw_before_nat_rules` go to dedicated chains (`ufw-nat-PREROUTING`, `ufw-nat-POSTROUTING`, `ufw-nat-OUTPUT`), emptied at each `ufw reload`. `/etc/ufw/before.init` sends the traffic to them. The rules added by a previous version of the role stay in the kernel until the next reboot.
>
> With `IPV6: "no"` (default), UFW blocks all IPv6 traffic, except on the loopback: on a host reached over IPv6, set it to `"yes"` first.
>
> ufw sets the parameters of `/etc/ufw/sysctl.conf` at each start and reload, over those of `/etc/sysctl.d`: the file of the package disables `log_martians`, whatever a hardening role has set. Use `ufw_sysctl` to change it. A key removed from the variable keeps its last value in the file.
>
> A rule removed from `ufw_rules` is not removed from the host: keep it with `delete: true`.
>
> Set the default policies with `ufw_config`, not with a `default` entry in `ufw_rules`: both write to `/etc/default/ufw`.
>
> `before.rules` and `after.rules` are always managed, even when `ufw_manage_config` is false. `before6.rules` and `after6.rules` are not.
>
> On RedHat family, starting `ufw.service` stops `firewalld` (systemd conflict), but the role does not disable it: disable it to avoid a conflict at boot.
>
> On RedHat and Rocky 10, `kernel-modules-extra` is installed for the running kernel, and the netfilter modules are loaded (skipped in containers).
>
> In check mode, the configuration is skipped as long as the package is not installed.
>

## Generated files layout

```text
{{ ufw_config_file }}
/etc/ufw/before.rules
/etc/ufw/after.rules
/etc/ufw/sysctl.conf    (keys of ufw_sysctl)

```

## Tags

| Tag | Scope |
|-----|-------|
| `always` | Entire role — no granular tags defined in this role. |

## Handlers

| Handler | Description |
|---------|--------------|
| `Reload ufw` | Reloads the firewall when `/etc/default/ufw`, `before.rules`, `after.rules` or `sysctl.conf` changes. |
| `Restart ufw` | Restarts the ufw systemd service — notified when the service is (re)started/enabled on RedHat-family hosts. |

## Examples

Allow SSH from anywhere and all traffic from localhost, keep the rest denied by default.

```yaml
---
- hosts: apps_ufw
  become: true
  become_method: sudo
  gather_facts: true
  roles:
    - role: ansible-apps_ufw # or lotusnoir.base.apps_ufw
  vars:
    ufw_rules:
      - { from_ip: "127.0.0.1/8", rule: allow, comment: "Allow localhost" }
      - { from_ip: "0.0.0.0/0", to_port: 22, proto: "tcp", rule: "allow", comment: "bastion / ssh" }
```

Enable Docker-compatible before/after rules so UFW coexists correctly with Docker's own iptables chains.

```yaml
---
- hosts: apps_ufw
  become: true
  become_method: sudo
  gather_facts: true
  roles:
    - role: ansible-apps_ufw # or lotusnoir.base.apps_ufw
  vars:
    ufw_docker: true
    ufw_rules:
      - { from_ip: "0.0.0.0/0", to_port: 22, proto: "tcp", rule: "allow", comment: "ssh" }
```

## License

This project is licensed under Apache License. See [LICENSE](/LICENSE) for more details.

## Author Information

- [Philippe LEAL](https://github.com/lotusnoir)
