# L19. From a static password to dynamic credentials

**Module:** M19. **Time:** 40 min.

## Goal

Move a deployment from a static password to dynamic credentials, then try to make each secret leak.

## Situation

- `db1` runs PostgreSQL, and `bao` runs OpenBao in development mode. `make lab-reset LAB=19` connects them.
- `start/site.yml` writes a static password in `/etc/app/db.conf` on `web1`.
- For the lab, the OpenBao token is fixed: `lab-root-token`. In production, use OIDC, AppRole, or a certificate.

## Steps

1. Run `start/site.yml` with `-vvv --diff`, and count the places where the password appears.
2. Ask for a dynamic account by hand:

   ```console
   $ curl -s -H 'X-Vault-Token: lab-root-token' http://bao:8200/v1/database/creds/app | jq
   ```

3. Change `start/site.yml`: request an account, register the password as a secret, deploy the file with mode `0600`.
4. Run again with `-vvv --diff`. The password must not appear.
5. Remove `no_log` from the request. What appears now, and why did the masking not help?
6. Revoke the lease, and try to connect again with the account.

## Check

```console
$ make lab-verify LAB=19
```
