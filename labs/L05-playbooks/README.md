# L05. Rolling update behind a reverse proxy

**Module:** M05. **Time:** 50 min.

## Goal

Deploy a reverse proxy on `lb1` and two backends on `web1` and `web2`, with a rolling update behind a health check.

## Steps

1. Complete `start/site.yml`: install nginx on the backends, deploy `backend.conf.j2`, and publish `/health` and `/`.
2. Update one backend at a time. Check the health of each one from the control node **before** the next one.
3. Validate the configuration, then reload nginx: one handler topic, two handlers.
4. Deploy the proxy on `lb1`, with the two backends from the inventory.
5. Run the playbook twice: the second run reports `changed=0`.
6. Run again with `-e release=2.0.0` while a loop calls the proxy. No request may fail:

   ```console
   $ while sleep 0.1; do curl -fsS http://lb1/ || echo LOST; done
   ```

7. Demonstrate the lost handler: add a failing task after the template, run, remove it, run again. Which release does nginx serve?

## Check

```console
$ make lab-verify LAB=05
```
