import argparse
import sys
from collections import Counter
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

env = Environment(
    loader=FileSystemLoader("helper_scripts/templates"),
    autoescape=select_autoescape(),
    trim_blocks=True,
    lstrip_blocks=True,
)


def add_fingerprints(devices):
    """Tell boards apart by manufacturer name where they share a zigbee model."""
    # Z2M looks up zigbee models case-insensitively
    model_users = Counter(
        model for device in devices for model in {m.lower() for m in device["zb_models"]}
    )
    seen = {}
    for device in devices:
        definition = {
            key: value
            for key, value in device.items()
            if key not in ("board", "zb_models", "manufacturers", "fingerprints")
        }
        device["fingerprints"] = []
        for zb_model in device["zb_models"]:
            for manufacturer in device["manufacturers"]:
                board, other = seen.setdefault(
                    (zb_model.lower(), manufacturer), (device["board"], definition)
                )
                if other != definition:
                    sys.exit(
                        f"{board} and {device['board']} both report "
                        f"{manufacturer};{zb_model} but need different converters"
                    )
                if model_users[zb_model.lower()] > 1:
                    device["fingerprints"].append((zb_model, manufacturer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Create Zigbee2mqtt converter for custom devices",
        epilog="Generates a js file that adds support of re-flashed devices to z2m",
    )
    parser.add_argument(
        "db_file", metavar="INPUT", type=str, help="File with device db"
    )
    parser.add_argument(
        "--z2m-v1", action=argparse.BooleanOptionalAction, help="Use old z2m"
    )

    args = parser.parse_args()

    db_str = Path(args.db_file).read_text()
    db = yaml.safe_load(db_str)

    devices = []

    for board, device in db.items():
        # Skip if build == no. Defaults to yes
        if not device.get("build", True):
            continue

        config = device["config_str"]
        zb_manufacturer, zb_model, *peripherals = config.rstrip(";").split(";")

        relay_cnt = 0
        switch_cnt = 0
        cover_switch_cnt = 0
        cover_cnt = 0
        indicators_cnt = 0
        has_dedicated_net_led = False
        has_battery_cluster = False
        has_indicator_endpoints = False
        for peripheral in peripherals:
            if peripheral == "M":
                continue
            if peripheral == "EI":
                has_indicator_endpoints = True
                continue
            if peripheral[:2] == "LP":
                continue
            if peripheral[:2] == "PD":
                continue
            if peripheral[0] == "R":
                relay_cnt += 1
            if peripheral[0] == "S":
                switch_cnt += 1
            if peripheral[0] == "X":
                cover_switch_cnt += 1
            if peripheral[0] == "C":
                cover_cnt += 1
            if peripheral[0] == "I":
                indicators_cnt += 1
            if peripheral[0] == "L":
                has_dedicated_net_led = True
            if peripheral[:2] == "BT":
                has_battery_cluster = True

        if switch_cnt == 1:
            switch_names = ["switch"]
        elif switch_cnt == 2:
            switch_names = ["switch_left", "switch_right"]
        elif switch_cnt == 3:
            switch_names = ["switch_left", "switch_middle", "switch_right"]
        else:
            switch_names = [f"switch_{index}" for index in range(switch_cnt)]

        if relay_cnt == 1:
            relay_names = ["relay"]
        elif relay_cnt == 2:
            relay_names = ["relay_left", "relay_right"]
        elif relay_cnt == 3:
            relay_names = ["relay_left", "relay_middle", "relay_right"]
        else:
            relay_names = [f"relay_{index}" for index in range(relay_cnt)]

        if cover_switch_cnt == 1:
            cover_switch_names = ["cover_switch"]
        elif cover_switch_cnt == 2:
            cover_switch_names = ["cover_switch_left", "cover_switch_right"]
        elif cover_switch_cnt == 3:
            cover_switch_names = [
                "cover_switch_left",
                "cover_switch_middle",
                "cover_switch_right",
            ]
        else:
            cover_switch_names = [
                f"cover_switch_{i + 1}" for i in range(cover_switch_cnt)
            ]

        if cover_cnt == 1:
            cover_names = ["cover"]
        elif cover_cnt == 2:
            cover_names = ["cover_left", "cover_right"]
        elif cover_cnt == 3:
            cover_names = ["cover_left", "cover_middle", "cover_right"]
        else:
            cover_names = [f"cover_{index}" for index in range(cover_cnt)]

        # With the `EI` option: one extra On/Off endpoint per indicator LED,
        # numbered after all other endpoints. Firmware adds them only while the
        # endpoint total stays <= 8.
        indicator_endpoint_names = []
        total_endpoints = switch_cnt + relay_cnt + cover_switch_cnt + cover_cnt
        for relay_name in relay_names[:indicators_cnt] if has_indicator_endpoints else []:
            if total_endpoints + len(indicator_endpoint_names) + 1 > 8:
                break
            indicator_endpoint_names.append(relay_name.replace("relay", "indicator"))

        devices.append(
            {
                "board": board,
                "manufacturers": [zb_manufacturer]
                + (device.get("old_manufacturer_names") or []),
                "zb_models": [zb_model] + (device.get("old_zb_models") or []),
                "model": device.get("override_z2m_device")
                or device["stock_converter_model"],
                "switchNames": switch_names,
                "relayNames": relay_names,
                "relayIndicatorNames": relay_names[:indicators_cnt],
                "indicatorEndpointNames": indicator_endpoint_names,
                "coverSwitchNames": cover_switch_names,
                "coverNames": cover_names,
                "has_dedicated_net_led": has_dedicated_net_led,
                "has_battery_cluster": has_battery_cluster,
            }
        )

    add_fingerprints(devices)

    template = env.get_template("switch_custom.js.jinja")

    print(template.render(devices=devices, z2m_v1=args.z2m_v1))

    exit(0)
