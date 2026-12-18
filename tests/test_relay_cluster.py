import os
from typing import Iterator

import pytest

from tests.client import StubProc
from tests.conftest import Device, RelayButtonPair, wait_for
from tests.test_network_join import (
    HAL_ZIGBEE_NETWORK_JOINED,
    HAL_ZIGBEE_NETWORK_NOT_JOINED,
)
from tests.zcl_consts import (
    ZCL_ATTR_ONOFF,
    ZCL_ATTR_ONOFF_INDICATOR_MODE,
    ZCL_ATTR_ONOFF_INDICATOR_STATE,
    ZCL_ATTR_START_UP_ONOFF,
    ZCL_CLUSTER_ON_OFF,
    ZCL_CMD_ONOFF_OFF,
    ZCL_CMD_ONOFF_ON,
    ZCL_CMD_ONOFF_TOGGLE,
    ZCL_ONOFF_INDICATOR_MODE_ALWAYS_ON,
    ZCL_ONOFF_INDICATOR_MODE_ALWAYS_OFF,
    ZCL_ONOFF_INDICATOR_MODE_DETACHED,
    ZCL_ONOFF_INDICATOR_MODE_FLIPPED,
    ZCL_ONOFF_INDICATOR_MODE_SYNC,
    ZCL_START_UP_ONOFF_SET_ONOFF_TO_OFF,
    ZCL_START_UP_ONOFF_SET_ONOFF_TO_ON,
    ZCL_START_UP_ONOFF_SET_ONOFF_TO_PREVIOUS,
    ZCL_START_UP_ONOFF_SET_ONOFF_TOGGLE,
)


@pytest.mark.parametrize(
    "cmd_id,expected",
    [
        (ZCL_CMD_ONOFF_ON, True),
        (ZCL_CMD_ONOFF_OFF, False),
    ],
)
def test_relay_onoff_toggle_commands(
    device: Device,
    relay_button_pairs: list[RelayButtonPair],
    cmd_id: int,
    expected: bool,
):
    for pair in relay_button_pairs:
        device.call_zigbee_cmd(pair.relay_endpoint, ZCL_CLUSTER_ON_OFF, cmd_id)
        assert device.read_zigbee_attr(
            pair.relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF
        ) == ("1" if expected else "0")
        assert device.get_gpio(pair.relay_pin) == expected, pair.relay_pin


def test_relay_toggle_commands(
    device: Device,
    relay_button_pairs: list[RelayButtonPair],
):
    for pair in relay_button_pairs:
        device.zcl_relay_off(pair.relay_endpoint)
        device.call_zigbee_cmd(
            pair.relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_CMD_ONOFF_TOGGLE
        )
        assert (
            device.read_zigbee_attr(
                pair.relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF
            )
            == "1"
        )
        assert device.get_gpio(pair.relay_pin)

        device.call_zigbee_cmd(
            pair.relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_CMD_ONOFF_TOGGLE
        )
        assert (
            device.read_zigbee_attr(
                pair.relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF
            )
            == "0"
        )
        assert not device.get_gpio(pair.relay_pin)


@pytest.fixture()
def indicator_device() -> Iterator[Device]:
    cfg = "X;Y;SA0u;RB0;IA1;"  # One switch, one relay, indicator LED on pin A1
    with StubProc(device_config=cfg) as proc:
        yield Device(proc)


def test_indicator_mode_same(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_SYNC,
    )
    indicator_device.zcl_relay_on(relay_endpoint)
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "1"
    )
    assert indicator_device.get_gpio("A1")
    indicator_device.zcl_relay_off(relay_endpoint)
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "0"
    )
    assert not indicator_device.get_gpio("A1")


def test_indicator_mode_opposite(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_FLIPPED,
    )
    indicator_device.zcl_relay_on(relay_endpoint)
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "0"
    )
    assert not indicator_device.get_gpio("A1")
    indicator_device.zcl_relay_off(relay_endpoint)
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "1"
    )
    assert indicator_device.get_gpio("A1")


def test_indicator_mode_manual_does_not_change_state(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_DETACHED,
    )
    indicator_device.zcl_relay_on(relay_endpoint)
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "0"
    )
    assert not indicator_device.get_gpio("A1")
    indicator_device.zcl_relay_off(relay_endpoint)
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "0"
    )
    assert not indicator_device.get_gpio("A1")


def test_indicator_mode_manual_controlled(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_DETACHED,
    )
    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_STATE,
        "1",
    )
    assert indicator_device.get_gpio("A1")
    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_STATE,
        "0",
    )
    assert not indicator_device.get_gpio("A1")


def test_indicator_mode_always_on_ignores_relay(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_ALWAYS_ON,
    )
    assert indicator_device.get_gpio("A1")
    indicator_device.zcl_relay_off(relay_endpoint)
    assert indicator_device.get_gpio("A1")
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "1"
    )


def test_indicator_mode_always_off_ignores_relay(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_ALWAYS_OFF,
    )
    indicator_device.zcl_relay_on(relay_endpoint)
    assert not indicator_device.get_gpio("A1")
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "0"
    )


def test_switching_sync_to_detached_keeps_led_state(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.zcl_relay_on(relay_endpoint)
    assert indicator_device.get_gpio("A1")
    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_DETACHED,
    )
    assert indicator_device.get_gpio("A1")
    indicator_device.zcl_relay_off(relay_endpoint)
    assert indicator_device.get_gpio("A1")


def test_switching_detached_to_always_on(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_DETACHED,
    )
    assert not indicator_device.get_gpio("A1")
    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_ALWAYS_ON,
    )
    assert indicator_device.get_gpio("A1")


def test_invalid_indicator_mode_loads_as_sync_after_reboot() -> None:
    device_config = "A;B;RB0;IB1;"
    endpoint = 1

    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        device.write_zigbee_attr(
            endpoint,
            ZCL_CLUSTER_ON_OFF,
            ZCL_ATTR_ONOFF_INDICATOR_MODE,
            7,
        )

    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        assert device.read_zigbee_attr(
            endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_MODE
        ) == str(ZCL_ONOFF_INDICATOR_MODE_SYNC)
        device.zcl_relay_on(1)
        assert device.get_gpio("B1")


def test_always_on_indicator_mode_preserved_after_reboot() -> None:
    device_config = "A;B;RB0;IB1;"
    endpoint = 1

    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        device.write_zigbee_attr(
            endpoint,
            ZCL_CLUSTER_ON_OFF,
            ZCL_ATTR_ONOFF_INDICATOR_MODE,
            ZCL_ONOFF_INDICATOR_MODE_ALWAYS_ON,
        )

    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        assert device.get_gpio("B1")
        device.zcl_relay_off(endpoint)
        assert device.get_gpio("B1")


def _toggle_network(indicator_device: Device) -> None:
    indicator_device.set_network(HAL_ZIGBEE_NETWORK_NOT_JOINED)
    indicator_device.step_time(500)
    indicator_device.set_network(HAL_ZIGBEE_NETWORK_JOINED)
    indicator_device.step_time(500)


def test_indicator_mode_restored_after_network_loss(indicator_device: Device) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_SYNC,
    )
    indicator_device.zcl_relay_on(relay_endpoint)

    _toggle_network(indicator_device)

    assert indicator_device.get_gpio("A1")
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "1"
    )

    indicator_device.zcl_relay_off(relay_endpoint)

    _toggle_network(indicator_device)

    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "0"
    )
    assert not indicator_device.get_gpio("A1")


def test_indicator_mode_restored_after_network_loss_manual(
    indicator_device: Device,
) -> None:
    relay_endpoint = 2

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_DETACHED,
    )
    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_STATE,
        "1",
    )

    _toggle_network(indicator_device)

    assert indicator_device.get_gpio("A1")
    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "1"
    )

    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_STATE,
        "0",
    )

    _toggle_network(indicator_device)

    assert (
        indicator_device.read_zigbee_attr(
            relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
        )
        == "0"
    )
    assert not indicator_device.get_gpio("A1")


@pytest.mark.parametrize(
    "indicator_state",
    [
        "1",
        "0",
    ],
)
def test_manual_indicator_preserver_after_reboot(indicator_state: bool) -> None:
    device_config = "A;B;RB0;IB1;"
    endpoint = 1

    # First session: set mode and relay state
    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        device.write_zigbee_attr(
            endpoint,
            ZCL_CLUSTER_ON_OFF,
            ZCL_ATTR_ONOFF_INDICATOR_MODE,
            ZCL_ONOFF_INDICATOR_MODE_DETACHED,
        )
        device.write_zigbee_attr(
            endpoint,
            ZCL_CLUSTER_ON_OFF,
            ZCL_ATTR_ONOFF_INDICATOR_STATE,
            indicator_state,
        )

    # Second session: restart device and check indicator state
    with StubProc(device_config=device_config) as proc:
        device = Device(proc)

        assert device.get_gpio("B1") == (indicator_state == "1")
        assert (
            device.read_zigbee_attr(
                endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_STATE
            )
            == indicator_state
        )


@pytest.mark.parametrize(
    "mode,before_state,after_state",
    [
        (ZCL_START_UP_ONOFF_SET_ONOFF_TO_OFF, False, False),
        (ZCL_START_UP_ONOFF_SET_ONOFF_TO_OFF, True, False),
        (ZCL_START_UP_ONOFF_SET_ONOFF_TO_ON, False, True),
        (ZCL_START_UP_ONOFF_SET_ONOFF_TO_ON, True, True),
        (ZCL_START_UP_ONOFF_SET_ONOFF_TOGGLE, False, True),
        (ZCL_START_UP_ONOFF_SET_ONOFF_TOGGLE, True, False),
        (ZCL_START_UP_ONOFF_SET_ONOFF_TO_PREVIOUS, False, False),
        (ZCL_START_UP_ONOFF_SET_ONOFF_TO_PREVIOUS, True, True),
    ],
)
def test_relay_cluster_startup_attr(
    mode: int, before_state: bool, after_state: bool
) -> None:
    """Test that writable switch cluster attributes are preserved across device restarts via NVM"""
    device_config = "A;B;RB0;"  # Two switches and two relays
    endpoint = 1

    # First session: set mode and relay state
    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        device.write_zigbee_attr(
            endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_START_UP_ONOFF, mode
        )
        if before_state:
            device.zcl_relay_on(endpoint)
        else:
            device.zcl_relay_off(endpoint)

    # Second session: restart device and check relay state
    with StubProc(device_config=device_config) as proc:
        device = Device(proc)

        assert device.zcl_relay_get(endpoint) == ("1" if after_state else "0")
        assert device.get_gpio("B0") == after_state


ZCL_ATTR_ONOFF_OUTPUT_POLICY = 0xFF03


def test_output_policy_always_on_keeps_pin_and_drives_indicator(
    indicator_device: Device,
) -> None:
    relay_endpoint = 2
    indicator_device.write_zigbee_attr(
        relay_endpoint,
        ZCL_CLUSTER_ON_OFF,
        ZCL_ATTR_ONOFF_INDICATOR_MODE,
        ZCL_ONOFF_INDICATOR_MODE_SYNC,
    )
    indicator_device.write_zigbee_attr(
        relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_OUTPUT_POLICY, 1
    )
    # Pinned: output is ON even though logical state is still off
    assert indicator_device.get_gpio("B0")

    indicator_device.zcl_relay_off(relay_endpoint)
    assert indicator_device.get_gpio("B0")  # bulb keeps power
    assert not indicator_device.get_gpio("A1")  # indicator follows logical off

    indicator_device.zcl_relay_on(relay_endpoint)
    assert indicator_device.get_gpio("B0")
    assert indicator_device.get_gpio("A1")

    # Release the pin: output follows the logical state again
    indicator_device.zcl_relay_off(relay_endpoint)
    indicator_device.write_zigbee_attr(
        relay_endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_OUTPUT_POLICY, 0
    )
    assert not indicator_device.get_gpio("B0")


def test_output_policy_always_on_preserved_after_reboot() -> None:
    device_config = "A;B;RB0;IB1;"
    endpoint = 1

    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        device.write_zigbee_attr(
            endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_OUTPUT_POLICY, 1
        )

    # After a restart the output must be ON from boot, while the logical state
    # can still be switched off without cutting the output.
    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        assert device.get_gpio("B0")
        assert (
            device.read_zigbee_attr(
                endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_OUTPUT_POLICY
            )
            == "1"
        )
        device.zcl_relay_off(endpoint)
        assert device.get_gpio("B0")


def test_output_policy_defaults_to_follow_state() -> None:
    with StubProc(device_config="A;B;RB0;IB1;") as proc:
        device = Device(proc)
        assert (
            device.read_zigbee_attr(1, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_OUTPUT_POLICY)
            == "0"
        )
        device.zcl_relay_on(1)
        assert device.get_gpio("B0")
        device.zcl_relay_off(1)
        assert not device.get_gpio("B0")


def test_output_policy_always_on_latching_relay_ignores_logical_off() -> None:
    device_config = "A;B;RB0C0;IB1;"
    endpoint = 1

    with StubProc(device_config=device_config) as proc:
        device = Device(proc)
        device.write_zigbee_attr(
            endpoint, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_OUTPUT_POLICY, 1
        )
        wait_for(lambda: device.get_gpio("B0") is True)
        for _ in range(1000):
            if not device.get_gpio("B0"):
                break
            device.step_time(1)
        assert not device.get_gpio("B0")

        device.zcl_relay_off(endpoint)
        assert not device.get_gpio("B0")  # no pulse while pinned
        assert not device.get_gpio("C0")
        assert not device.get_gpio("B1")  # indicator follows logical off


def test_output_policy_invalid_nvm_value_defaults_to_follow_state() -> None:
    # NV item 40 (relay 0 output policy) holds an out-of-range value
    nvm_dir = "./stub_nvm_data"
    os.makedirs(nvm_dir, exist_ok=True)
    with open(f"{nvm_dir}/item_28.bin", "wb") as f:
        f.write(bytes([7]))

    with StubProc(device_config="A;B;RB0;IB1;") as proc:
        device = Device(proc)
        assert (
            device.read_zigbee_attr(1, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_OUTPUT_POLICY)
            == "0"
        )
        device.zcl_relay_off(1)
        assert not device.get_gpio("B0")
