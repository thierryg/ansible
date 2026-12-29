# L24. From OpenTofu to Ansible

**Module:** M24. **Time:** 20 min.

## Goal

Describe machines with OpenTofu, then configure them through a dynamic inventory.

The lab has no hypervisor: the resources are of type `terraform_data`, and the "machines" are containers that already exist. The handover is the same as with a real provider.

## Steps

1. Read `project/main.tf`, then create the resources, outside the repository of Ansible:

   ```console
   $ cp -r project /tmp/lab24
   $ tofu -chdir=/tmp/lab24 init && tofu -chdir=/tmp/lab24 apply
   $ tofu -chdir=/tmp/lab24 output -json machines
   ```

2. Complete `start/inventory/tofu.py`: one group for each role, and `ansible_host` from the output.
3. Run `start/site.yml` with this inventory.
4. Add `web3` with `-var 'web_count=3'`, apply, and run the playbook again. Which file of the Ansible project did you change?

## Check

```console
$ make lab-verify LAB=24
```
