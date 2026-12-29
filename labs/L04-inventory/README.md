# L04. Merge a static and a dynamic inventory

**Module:** M04. **Time:** 45 min.

## Goal

Merge a static YAML file with a dynamic source, then derive groups with `constructed`.

## Situation

- `start/inventory/10-static.yml` holds what you decide: the environment and its variables.
- `cmdb.json` is the export of a CMDB. It knows the role, the site, and the criticality of each host.
- The CMDB is editable by many people. One record contains a field that must **never** reach Ansible.

## Steps

1. Write `start/inventory/20-cmdb.py`, an executable script that prints the inventory as JSON. Return `_meta`.
2. Write `start/inventory/30-constructed.yml`. It creates:
   - one group for each site: `site_paris`, `site_lyon`
   - one group for each criticality: `crit_high`, `crit_low`
   - `canary`: the hosts of the group `web` whose name ends with `1`. The variable `groups` does not exist here. Which one can you use?
3. Import a fixed list of fields. Find the dangerous record, and explain what it would do.

   ```console
   $ ansible-inventory -i start/inventory --graph
   $ ansible-inventory -i start/inventory --host web3
   ```

## Check

```console
$ make lab-verify LAB=04
```
