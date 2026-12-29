# RHEL-compatible managed node: systemd, OpenSSH, Python 3.9, PostgreSQL.
FROM rockylinux:9
RUN dnf -y install acl iproute openssh-server postgresql-server procps-ng python3 python3-psycopg2 sudo systemd \
 && dnf clean all && rm -f /etc/ssh/ssh_host_* \
 && systemctl mask systemd-ask-password-console.path systemd-ask-password-wall.path \
      systemd-logind.service getty.target console-getty.service \
      systemd-networkd-wait-online.service dnf-makecache.timer \
 && systemctl enable sshd
RUN useradd --create-home --shell /bin/bash ansible \
 && echo 'ansible ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/ansible && chmod 0440 /etc/sudoers.d/ansible
RUN install -d -m 0700 /lab
COPY --chmod=0755 node-boot.sh /usr/local/sbin/lab-boot
STOPSIGNAL SIGRTMIN+3
CMD ["/usr/local/sbin/lab-boot"]
