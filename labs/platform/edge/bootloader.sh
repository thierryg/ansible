#!/bin/sh
# Plays the part of U-Boot and of the init system.
#   active     slot to boot: a or b
#   upgrade    1 while a new slot is on trial
#   bootcount  boots left on trial; at 0 the other slot becomes active again
# A container restart stands for a reset of the board.
set -eu
[ -n "$(fw_printenv -n active 2>/dev/null)" ] || { fw_setenv active a; fw_setenv upgrade 0; fw_setenv bootcount 0; }
active=$(fw_printenv -n active)
if [ "$(fw_printenv -n upgrade)" = 1 ]; then
  left=$(fw_printenv -n bootcount)
  if [ "$left" -le 0 ]; then
    [ "$active" = a ] && active=b || active=a
    fw_setenv active "$active"; fw_setenv upgrade 0; fw_setenv last_result rollback
    echo "bootloader: trial expired, falling back to slot $active"
  else
    fw_setenv bootcount $((left - 1))
    echo "bootloader: trial boot of slot $active, $left left"
  fi
fi
ln -sfn "/slots/$active" /run/slot
date +%s > /run/boot-id
echo "bootloader: slot $active, version $(cat /run/slot/version)"

until [ -e /lab/ready ]; do sleep 0.2; done
install -d -m 0700 /root/.ssh
install -m 0600 /lab/authorized_keys /root/.ssh/authorized_keys
dropbearconvert openssh dropbear /lab/hostkey /etc/dropbear/dropbear_ed25519_host_key 2>/dev/null
dropbear -s -j -k

# Watchdog: an unhealthy system on trial resets the board.
sleep 3
while sleep 1; do
  [ -e /run/reboot-request ] && { echo "init: reboot requested"; exit 0; }
  if [ "$(fw_printenv -n upgrade)" = 1 ] && [ "$(cat /run/slot/health)" != ok ]; then
    echo "watchdog: slot $active is unhealthy, reset"
    exit 1
  fi
done
