#!/system/bin/sh

load_module() {
    [ -d "/sys/module/$1" ] || /system/bin/insmod "/vendor/lib/modules/$1.ko"
}

wait_for_path() {
    local remaining=$2
    while [ ! -e "$1" ] && [ "$remaining" -gt 0 ]; do
        /system/bin/sleep 1
        remaining=$((remaining - 1))
    done
    [ -e "$1" ]
}

if [ ! -e /sys/class/net/wlan0 ]; then
    remaining=10
    while [ "$(/system/bin/getprop vendor.connsys.driver.ready)" != yes ]; do
        [ "$remaining" -gt 0 ] || exit 1
        /system/bin/sleep 1
        remaining=$((remaining - 1))
    done
fi

if [ ! -e /sys/class/net/wlan0 ]; then
    load_module wmt_chrdev_wifi && load_module wlan_drv_gen4m_6768 &&
        wait_for_path /dev/wmtWifi 3 && printf '1' > /dev/wmtWifi &&
        wait_for_path /sys/class/net/wlan0 5 || exit 1
fi
/system/bin/setprop sys.aera.wlan.iface_ready 1
