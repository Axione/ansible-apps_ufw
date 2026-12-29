"""Apply a list of ufw rules in one task."""

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
module: ufw_apply
short_description: Apply a list of ufw rules in one task
description:
  - Same options and same ufw commands as C(community.general.ufw), for a whole list of rules.
  - In a loop, C(community.general.ufw) costs one connection and five ufw commands for each rule. Here a rule is one
    command, and the state of the firewall is only read before and after the list.
options:
  rules:
    description: Rules, applied in the order of the list. An unknown key is an error.
    type: list
    elements: dict
    required: true
author:
  - lotusnoir
"""

EXAMPLES = r"""
- name: Apply the rules
  ufw_apply:
    rules:
      - {from_ip: 10.0.0.0/8, to_port: 22, proto: tcp, rule: allow, comment: ssh}
"""

RETURN = r"""
applied:
  description: Commands which were not skipped by ufw. The comment of a rule can have been updated.
  returned: always
  type: list
"""

import re

from ansible.module_utils.basic import AnsibleModule

RULE_SPEC = {
    "comment": {"type": "str"},
    "default": {"type": "str", "choices": ["allow", "deny", "reject"]},
    "delete": {"type": "bool", "default": False},
    "direction": {"type": "str", "choices": ["in", "incoming", "out", "outgoing", "routed"]},
    "from_ip": {"type": "str", "default": "any"},
    "from_port": {"type": "str"},
    "insert": {"type": "int"},
    "insert_relative_to": {
        "type": "str",
        "choices": ["zero", "first-ipv4", "last-ipv4", "first-ipv6", "last-ipv6"],
        "default": "zero",
    },
    "interface": {"type": "str"},
    "interface_in": {"type": "str"},
    "interface_out": {"type": "str"},
    "log": {"type": "bool", "default": False},
    "logging": {"type": "str", "choices": ["full", "high", "low", "medium", "off", "on"]},
    "name": {"type": "str"},
    "proto": {"type": "str", "choices": ["ah", "any", "esp", "ipv6", "tcp", "udp", "gre", "igmp", "vrrp"]},
    "route": {"type": "bool", "default": False},
    "rule": {"type": "str", "choices": ["allow", "deny", "limit", "reject"]},
    "to_ip": {"type": "str", "default": "any"},
    "to_port": {"type": "str"},
}

RULES_FILES = [folder + name for folder in ("/lib/ufw/", "/etc/ufw/", "/var/lib/ufw/")
               for name in ("user.rules", "user6.rules")]

# Lines of ufw when there is nothing to do
NOTHING_DONE = ("Skipping", "Could not delete non-existent rule")


class Ufw:
    """Run the ufw commands of a list of rules."""

    def __init__(self, module):
        self.module = module
        self.bin = module.get_bin_path("ufw", True)

    def run(self, args):
        """Run ufw, and stop the module at the first error."""
        rc, out, err = self.module.run_command([self.bin] + args, environ_update={"LANG": "C"})
        if rc != 0:
            self.module.fail_json(msg=(err or out).strip(), command=" ".join(["ufw"] + args))
        return out

    def state(self):
        """Everything a rule can change: status, default policies, logging, and the rules in their order."""
        tuples = []
        for path in RULES_FILES:
            try:
                with open(path, "rb") as content:
                    tuples += [line for line in content if line.startswith(b"### tuple")]
            except (IOError, OSError):
                continue
        return self.run(["status", "verbose"]), tuples

    def insert_position(self, rule):
        """Position of an inserted rule, None to append it."""
        if rule["insert_relative_to"] == "zero":
            return rule["insert"]
        lines = [(re.match(r"^\[ *([0-9]+)\] ", line), "(v6)" in line)
                 for line in self.run(["status", "numbered"]).splitlines()]
        ipv4 = [int(match.group(1)) for match, v6 in lines if match and not v6]
        ipv6 = [int(match.group(1)) for match, v6 in lines if match and v6]
        last = max(ipv4 + ipv6 + [0])
        relative_to = {
            "first-ipv4": 1,
            "last-ipv4": max(ipv4 or [1]),
            "first-ipv6": max(ipv4) + 1 if ipv4 else 1,
            "last-ipv6": last if ipv6 else last + 1,
        }[rule["insert_relative_to"]]
        position = rule["insert"] + relative_to
        # ufw refuses a position after the last rule
        return position if position <= last else None

    def rule_args(self, rule):
        """Arguments of ufw for a rule."""
        args = ["route"] if rule["route"] else []
        if rule["delete"]:
            args.append("delete")
        elif rule["insert"] is not None:
            position = self.insert_position(rule)
            if position is not None:
                args += ["insert", str(position)]
        args.append(rule["rule"])
        if rule["direction"]:
            args.append(rule["direction"])
        for key, words in (("interface", ["on"]), ("interface_in", ["in", "on"]), ("interface_out", ["out", "on"])):
            if rule[key]:
                args += words + [rule[key]]
        if rule["log"]:
            args.append("log")
        for key, word in (("from_ip", "from"), ("from_port", "port"), ("to_ip", "to"), ("to_port", "port"),
                          ("proto", "proto"), ("name", "app"), ("comment", "comment")):
            if rule[key]:
                args += [word, rule[key]]
        return args

    def commands(self, rule):
        """Arguments of each ufw command of an entry of the list."""
        if rule["default"]:
            yield ["default", rule["default"]] + ([rule["direction"]] if rule["direction"] else [])
        if rule["rule"]:
            yield self.rule_args(rule)
        if rule["logging"]:
            yield ["logging", rule["logging"]]

    def would_change(self, args, status):
        """Check mode: whether a command would change something."""
        if args[0] == "logging":
            current = re.search(r"Logging: (?:on \((\w+)\)|(off))", status)
            level = (current.group(1) or current.group(2)) if current else None
            return level in (None, "off") if args[1] == "on" else level != args[1]
        if args[0] == "default":
            direction = args[2] if len(args) > 2 else "incoming"
            current = re.search(r"Default: .*?(\w+) \(" + direction + r"\)", status)
            return current is None or current.group(1) not in (args[1], "disabled")
        return bool(self.done(self.run(["--dry-run"] + args)))

    @staticmethod
    def done(out):
        """Lines of ufw which are not about a skipped rule."""
        return [line for line in out.splitlines() if line.strip() and not line.startswith(NOTHING_DONE)]


def check(module, rule):
    """Refuse what the argument spec cannot describe."""
    directions = ("in", "out", None) if rule["rule"] else ("incoming", "outgoing", "routed", None)
    error = None
    if rule["direction"] not in directions:
        error = "direction must be one of: %s" % ", ".join(filter(None, directions))
    elif rule["interface_in"] and rule["interface_out"] and not rule["route"]:
        error = "only route rules can combine interface_in and interface_out"
    if error:
        module.fail_json(msg="%s: %s" % (error, {key: value for key, value in rule.items() if value}))


def main():
    """Entry point of the module."""
    module = AnsibleModule(
        argument_spec={
            "rules": {
                "type": "list",
                "elements": "dict",
                "required": True,
                "options": RULE_SPEC,
                "required_one_of": [["default", "rule", "logging"]],
                "mutually_exclusive": [
                    ["name", "proto", "logging"], ["direction", "interface_in"], ["direction", "interface_out"],
                ],
                "required_by": {"interface": ["direction"]},
            },
        },
        supports_check_mode=True,
    )
    rules = module.params["rules"]
    # Everything is checked before the first change
    for rule in rules:
        check(module, rule)

    ufw = Ufw(module)
    before = ufw.state()
    applied = []
    for rule in rules:
        for args in ufw.commands(rule):
            if ufw.would_change(args, before[0]) if module.check_mode else ufw.done(ufw.run(args)):
                applied.append(" ".join(["ufw"] + args))

    changed = bool(applied) if module.check_mode else ufw.state() != before
    module.exit_json(changed=changed, applied=applied)


if __name__ == "__main__":
    main()
