# Simulated embedded device: BusyBox, Dropbear, no Python, A/B slots.
FROM alpine:3.23
RUN install -d -m 0700 /lab
RUN apk add --no-cache dropbear dropbear-convert openssl \
 && mkdir -p /etc/dropbear /slots/a /slots/b /data /root/.ssh \
 && echo 1.0.0 > /slots/a/version && echo ok > /slots/a/health \
 && echo 1.0.0 > /slots/b/version && echo ok > /slots/b/health \
 && passwd -u root 2>/dev/null; sed -i 's|^root:[^:]*:|root:*:|' /etc/shadow
COPY edge/bootloader.sh /sbin/bootloader
COPY edge/fw_env.sh /usr/sbin/fw_printenv
COPY edge/fw_env.sh /usr/sbin/fw_setenv
RUN chmod 0755 /sbin/bootloader /usr/sbin/fw_printenv /usr/sbin/fw_setenv
CMD ["/sbin/bootloader"]
