# L20. Signed content only

**Module:** M20. **Time:** 35 min.

## Goal

Sign a project and a collection, tamper with both, and confirm that the pipeline refuses them.

`make lab-reset LAB=20` creates a GPG key in `/tmp/lab20/gnupg`, and a keyring with its public part in `/tmp/lab20/trusted.kbx`.

## Steps

1. Write `project/MANIFEST.in`. It must cover each file that Ansible can execute.
2. Complete `start/sign.sh DIRECTORY`: sign the project with `ansible-sign`.
3. Complete `start/gate.sh project DIRECTORY`: exit code 0 only if the signature and all the checksums are correct.
4. Complete `start/gate.sh collection FILE SIGNATURE DESTINATION`: install a collection only if it has a valid signature. `ansible-galaxy` reads signatures for collections that come from a **server**. For a file, check `MANIFEST.json` with `gpg --verify` first.
5. Try to pass the gate: change a file, add a plugin in `roles/base/library/`, remove the signature.

## Check

```console
$ make lab-verify LAB=20
```

## Question

Who can change `trusted.kbx` on your runners? Compare with who can change the playbooks.
