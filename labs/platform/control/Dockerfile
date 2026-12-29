# Control node of the labs. Every version is pinned: see requirements.txt.
FROM debian:trixie-slim
ARG TOFU_VERSION=1.13.14
ENV LANG=C.UTF-8 PATH=/opt/ansible/bin:$PATH
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl default-jre-headless git gnupg jq libyaml-0-2 make openssh-client openssl \
      procps python3 python3-venv rsync strace unzip \
 && rm -rf /var/lib/apt/lists/*
COPY control/requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/ansible \
 && pip install --no-cache-dir -r /tmp/requirements.txt
COPY control/requirements.yml /tmp/requirements.yml
RUN ansible-galaxy collection install --offline -r /tmp/requirements.yml -p /usr/share/ansible/collections
RUN curl -fsSL -o /tmp/tofu.zip \
      "https://github.com/opentofu/opentofu/releases/download/v${TOFU_VERSION}/tofu_${TOFU_VERSION}_linux_amd64.zip" \
 && unzip -q /tmp/tofu.zip tofu -d /usr/local/bin && rm /tmp/tofu.zip
# Same numeric user as the host account that owns the repository.
ARG UID=1000
RUN useradd --uid "$UID" --create-home --shell /bin/bash trainee \
 && install -d -o trainee /course /lab/ssh
# ProxyJump starts a second ssh, which reads this file but not the options of Ansible.
RUN printf "Host *\n  IdentityFile /lab/ssh/id_ed25519\n  UserKnownHostsFile /lab/ssh/known_hosts\n" > /etc/ssh/ssh_config.d/lab.conf
USER trainee
RUN install -d -m 0700 /home/trainee/.ssh
WORKDIR /course
CMD ["sleep", "infinity"]
