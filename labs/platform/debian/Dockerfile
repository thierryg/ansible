# Debian managed node: systemd, OpenSSH, Python 3.11.
FROM debian:12
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      acl ca-certificates curl dbus iproute2 iputils-ping libubootenv-tool nftables \
      openssh-server procps python3 python3-apt sudo systemd systemd-sysv \
 # Packages that the labs install later: downloaded now, so that the labs run offline.
 && apt-get install -y --no-install-recommends --download-only haproxy nginx-light aide \
 && rm -f /etc/ssh/ssh_host_* \
 && systemctl mask systemd-ask-password-console.path systemd-ask-password-wall.path \
      systemd-networkd-wait-online.service getty.target console-getty.service \
      systemd-logind.service e2scrub_reap.service apt-daily.timer apt-daily-upgrade.timer
RUN useradd --create-home --shell /bin/bash ansible \
 && echo 'ansible ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/ansible && chmod 0440 /etc/sudoers.d/ansible
RUN install -d -m 0700 /lab
COPY --chmod=0755 node-boot.sh /usr/local/sbin/lab-boot
STOPSIGNAL SIGRTMIN+3
CMD ["/usr/local/sbin/lab-boot"]
