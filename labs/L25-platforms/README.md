# L25. Repair a service from an alert

**Module:** M25. **Time:** 15 min.

## Goal

Restart a failed service from a webhook, with a rate limit and an audit record.

## Steps

1. Complete `start/rulebook.yml`: a webhook with a token on port 5000, a condition on the alert **and** on the service, a limit of one repair in 5 minutes for each host, and the action `run_playbook`.
2. Complete `start/repair.yml`. The host comes from the event: it is **untrusted**. Accept it only if it is in the group `web`.
3. The playbook adds one line to `/tmp/lab25-audit.log` on the control node.
4. Start the rulebook, stop nginx on `web1`, and send the alert:

   ```console
   $ ansible-rulebook --rulebook rulebook.yml -i ../../inventory.yml --vars vars.yml --print-events &
   $ curl -H 'Authorization: Bearer lab-webhook-token' -H 'Content-Type: application/json' \
       -d '{"alert": "service_down", "service": "nginx", "host": "web1"}' http://localhost:5000/
   ```

5. Send the same alert again. Then send one for the host `db1`, and one without the token.

## Check

It takes about 40 seconds: the rule engine runs on Java.

```console
$ make lab-verify LAB=25
```
