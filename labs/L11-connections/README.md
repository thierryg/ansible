# L11. An isolated host and SSH certificates

**Module:** M11. **Time:** 35 min.

## Goal

Reach an isolated host through a bastion, with a short-lived SSH certificate.

## Situation

`iso1` is on a network that only `bastion` can reach. It accepts the permanent key of the lab today.

## Steps

1. Complete `start/inventory.yml`, so that Ansible reaches `iso1` through the bastion:

   ```console
   $ ansible -i start/inventory.yml iso1 -m ansible.builtin.ping
   ```

2. Create a user CA and a new key in `/tmp/lab11/`. Sign the public key for the principal `ansible`, for **15 minutes**.
3. Write `start/site.yml`: on `iso1`, trust the CA with `TrustedUserCAKeys`, and refuse permanent keys with `AuthorizedKeysFile none`. Validate the file, and reload SSH.
4. Use the certificate from the inventory. Confirm that the permanent key is refused.
5. Read the validity dates: `ssh-keygen -L -f /tmp/lab11/id-cert.pub`. What happens after the 15 minutes?

## Check

```console
$ make lab-verify LAB=11
```

## Going further

Use the certificate on the bastion too, and load the key in `ssh-agent` with a lifetime.
