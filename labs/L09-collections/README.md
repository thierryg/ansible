# L09. From a role to a collection

**Module:** M09. **Time:** 35 min.

## Goal

Package a role as a collection, and install it with no network access.

## Situation

`start/roles/motd` is a role that several teams copy from each other. You turn it into `acme.base`, version `1.0.0`.

## Steps

1. Create the collection in `start/ansible_collections/acme/base/`: `galaxy.yml`, `README.md`, `meta/runtime.yml` with `requires_ansible`, and the role.
2. Rename the variables of the role if they do not follow the convention of module M08.
3. Build it, then install it from the file:

   ```console
   $ ansible-galaxy collection build --output-path /tmp/lab09/dist start/ansible_collections/acme/base
   $ ansible-galaxy collection install --offline -p /tmp/lab09/collections /tmp/lab09/dist/acme-base-1.0.0.tar.gz
   ```

4. Write `start/site.yml`, which calls the role by its full name on `web1`.
5. Change one file of the installed copy, then run `ansible-galaxy collection verify --offline -p /tmp/lab09/collections acme.base`.

## Check

```console
$ make lab-verify LAB=09
```
