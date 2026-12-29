---
id: J
title: Assessment
---

# Architecture and engine

60 questions. The answers are in the notes of the handbook. Pass mark: 45 correct answers.

1. Which component decides the order in which hosts go through the tasks?
2. Where is a template rendered: on the control node, or on the target?
3. What does an AnsiballZ payload contain?
4. What does pipelining change?
5. Which exit code tells you that a host was unreachable?
6. Why does one worker process handle one host and one task?

Modules: M02, M10

<!-- notes:
1. The strategy plugin. The default, `linear`, waits for all the hosts of the batch after each task.
2. On the control node, by the `template` action plugin. The target only receives the finished file.
3. The module, the parts of `module_utils` that it imports, and its arguments, in a ZIP archive inside a Python script.
4. The payload goes through the standard input of the remote interpreter. No temporary file is written, and several SSH operations are saved for each task.
5. 4. A failed host gives 2.
6. The engine creates a fork for each pair of host and task. The number of forks limits how many run at the same time.
-->

---

# Inventory

7. Which variables may an inventory source from outside set?
8. Two groups at the same depth define one variable. Which value wins?
9. What does `_meta` in the output of an inventory script avoid?
10. Which variable gives the groups of the current host in `constructed`?
11. Why set `any_unparsed_is_failed`?

Modules: M04

<!-- notes:
7. Only a fixed list of data fields. Connection variables such as `ansible_ssh_common_args` can run commands on the control node.
8. The one of the last group in alphabetical order, unless `ansible_group_priority` changes the order.
9. One call of the script for each host.
10. `group_names`. The variables `groups` and `hostvars` do not exist there.
11. Without it, a source that does not parse gives a warning and an empty inventory: the playbook then succeeds, and does nothing.
-->

---

# Playbooks

12. A task notifies a handler, then a later task fails. Does the handler run?
13. In which order do two notified handlers run?
14. What does `import_tasks` do that `include_tasks` does not?
15. With `serial: 2`, how many times does a `run_once` task run on 6 hosts?
16. Which section of a block runs in all cases?
17. Does `rescue` handle an unreachable host?
18. Why arm the rollback of a firewall on the target, before the change?
19. Why is `AccuracySec=1s` needed for that timer?

Modules: M05, M07

<!-- notes:
12. Not by default. Use `force_handlers`, or `flush_handlers` before the risky part.
13. In the order of their definition, not of the notification.
14. It is resolved when the playbook is parsed: its tasks appear in `--list-tasks`, and inherit tags and conditions.
15. Three times: once for each batch.
16. `always`. The section `rescue` runs only if a task failed.
17. No. The host leaves the play. Only failed tasks go to `rescue`.
18. Because the change can cut the connection: the control node could not send the rollback any more.
19. The default accuracy of a systemd timer is one minute, so the rollback could come much later than expected.
-->

---

# Variables and templates

20. Which is stronger: role `vars` or `group_vars`?
21. What does `when: my_list` do since 2.19?
22. A fact contains `{{ 7 * 7 }}`. What does `debug` show?
23. Which value does `-e port=22` give: a number or a text?
24. Why use `validate` in the `template` module?
25. Is the order of `difference` stable?

Modules: M06

<!-- notes:
20. Role `vars`, level 15. The defaults of a role, level 2, are the weakest.
21. It is an error: a condition must be a boolean. Write `my_list | length > 0`.
22. The text itself. Data from a target is not trusted, so it is never evaluated as a template.
23. A text. Use JSON to pass a number: `-e '{"port": 22}'`.
24. The checker reads the temporary file. If it fails, the current file stays in place.
25. No. Add `sort`, or the file changes at random and each run reports a change.
-->

---

# Roles and collections

26. Where does the public interface of a role live?
27. Why prefix the variables of a role?
28. Which file links the files of a collection to one checksum?
29. Which change requires a new major version of a role?
30. What does `meta/runtime.yml` allow when a module gets a new name?

Modules: M08, M09

<!-- notes:
26. In `defaults/main.yml`, and in `meta/argument_specs.yml`, which gives types and checks them at the start of the role.
27. All variables share one namespace for each host: without a prefix, two roles can change each other's values.
28. `FILES.json` holds the checksum of each file, and `MANIFEST.json` holds the checksum of `FILES.json`.
29. One that breaks its callers: a removed or renamed variable, or a new default that changes the behavior.
30. A redirection, with a deprecation warning and a removal version.
-->

---

# Connections and performance

31. Why is `ProxyJump` better than agent forwarding?
32. What does an SSH certificate add to a public key?
33. Name the first change to try on a slow playbook with many small tasks.
34. When do more forks not help?
35. What is the purpose of `async` with `poll: 0`?

Modules: M11, M12

<!-- notes:
31. The bastion only forwards encrypted bytes. With a forwarded agent, root on the bastion can use your key.
32. Principals, an identity for the log, and an end date. The target trusts one CA, not a list of keys.
33. Pipelining. Measure before and after with `profile_tasks`.
34. When the control node has no CPU or memory left, when the target service is the limit, or with `serial` lower than the number of forks.
35. Start a long job and continue. Check its end later with `async_status`.
-->

---

# Modules and plugins

36. Where must `changed` come from?
37. What must a module do in check mode?
38. Why should a module print nothing itself?
39. Lookup or module: which one reads a file on the target?
40. What must a callback for a SIEM not send?

Modules: M13, M14

<!-- notes:
36. From the comparison of the state before with the wanted state, never from the success of a command.
37. Compute the same result, including the diff, and write nothing.
38. Its standard output is the JSON result. Any other text can break it.
39. A module, for example `slurp`. A lookup reads on the control node.
40. The whole result of a task: it can contain secrets that masking does not know, such as encoded copies.
-->

---

# Tests and delivery

41. Why is a test of the file that `template` just wrote almost useless?
42. How do you know that a test is able to fail?
43. Which result proves idempotence?
44. Why must a merge request from a fork never run with production credentials?
45. Why refer to an execution environment by its digest?
46. What does a drift job run?

Modules: M15, M16, M17

<!-- notes:
41. The module already guarantees the content. Test the behavior that a user of the service sees.
42. Break the code on purpose, and check that the test detects it.
43. A second run with `changed=0`.
44. Its author controls the code that runs, so also what happens to the credentials.
45. A tag can move to another image. The digest identifies the content.
46. The playbook with `--check --diff`, and an alert if a task would change something.
-->

---

# Security

47. Why is the control node a major target?
48. What does `ansible-vault rekey` not solve after a leak?
49. Which copies of a secret does the masking of 2.22 not recognize?
50. What does the `+` in `--required-valid-signature-count +1` change?
51. What was the attack of CVE-2026-11332?
52. Why must an audit not reuse the result of the enforcement tasks?
53. Which elements must a security exception have?

Modules: M18 to M21

<!-- notes:
47. It can run code as root on the whole fleet, and its traffic looks normal.
48. Old commits keep the old file, and the secrets inside are still the same. Change the secrets.
49. Encoded or hashed copies, for example Base64.
50. A collection without any signature is refused.
51. A dependency of a role could inject options into `git`: the installation of the role was enough to run code.
52. They prove that a file has a content, not that the service uses it. Read the effective state.
53. An owner, a reason, a compensating measure, and an expiry date.
-->

---

# Systems, embedded, platforms

54. When does a new kernel become the default in a safe update?
55. Why does `wait_for_connection` alone not prove a reboot?
56. Why does the device, and not the control node, verify the signature of an update?
57. In an A/B update, what happens if the power fails while the other slot is written?
58. Which key must never be readable by a playbook?
59. OpenTofu or Ansible: which one should own a virtual machine, and which one its services?
60. What protects a rulebook against a restart loop?

Modules: M22 to M25

<!-- notes:
54. After the health check. Before it, the kernel is started once only.
55. It can succeed before the machine goes down. The `reboot` module compares the boot identifier.
56. It is the last place before the write, and it must be safe even if the control node or the network is not.
57. Nothing: the device starts on its current slot, which was not touched.
58. The secure boot signing key. It stays in an HSM, and the CI system sends requests to sign.
59. OpenTofu owns the machine, because it has a state and can delete it. Ansible owns what is inside.
60. A rate limit for each host, then an alert to a person.
-->
