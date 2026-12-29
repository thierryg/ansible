# L17. A pinned execution environment

**Module:** M17. **Time:** 35 min.

## Goal

Build a pinned execution environment, and run the pipeline of lab L16 with it.

## Steps

1. Complete `start/execution-environment.yml`, `requirements.yml`, and `requirements.txt`: exact versions only.
2. Create the build context on the control node, and read the `Containerfile`: how many stages does it have, and what is in each one?

   ```console
   $ ansible-builder create --output-filename Containerfile -c /tmp/lab17/context
   ```

3. Build the image. This step needs Internet access, and runs on **your machine**, because the control node has no container engine:

   ```console
   $ labs/L17-execution-environments/build.sh start
   ```

4. Find the digest of the image, and write how a pipeline refers to it.

## Check

It checks the definition and the build context, not the image:

```console
$ make lab-verify LAB=17
```
