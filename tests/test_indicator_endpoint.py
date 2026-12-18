import pytest

from tests.client import StubProc
from tests.conftest import Device
from tests.zcl_consts import (
    ZCL_ATTR_ONOFF_INDICATOR_MODE,
    ZCL_CLUSTER_ON_OFF,
    ZCL_ONOFF_INDICATOR_MODE_DETACHED,
    ZCL_ONOFF_INDICATOR_MODE_SYNC,
)

ZCL_ATTR_ONOFF = 0x0000


def test_indicator_led_endpoint_follows_commands_not_relay() -> None:
    # relay on endpoint 1, its indicator LED gets its own endpoint 2
    with StubProc(device_config="A;B;RB0;IB1;EI;") as proc:
        device = Device(proc)
        relay_ep, led_ep = 1, 2

        # Default: LED follows the relay
        assert not device.get_gpio("B1")
        device.zcl_relay_on(relay_ep)
        assert device.get_gpio("B0") and device.get_gpio("B1")

        # LED endpoint command in sync mode: ignored, mode unchanged
        device.zcl_relay_off(led_ep)
        assert device.get_gpio("B1")
        assert device.get_gpio("B0")
        assert device.read_zigbee_attr(
            relay_ep, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_MODE
        ) == str(ZCL_ONOFF_INDICATOR_MODE_SYNC)

        # Detached mode: LED endpoint command turns the LED off, relay untouched
        device.write_zigbee_attr(
            relay_ep, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF_INDICATOR_MODE,
            ZCL_ONOFF_INDICATOR_MODE_DETACHED,
        )
        device.zcl_relay_off(led_ep)
        assert not device.get_gpio("B1")
        assert device.get_gpio("B0")

        # Relay changes no longer move the LED
        device.zcl_relay_off(relay_ep)
        device.zcl_relay_on(relay_ep)
        assert not device.get_gpio("B1")

        # LED endpoint On/Off attribute mirrors the LED
        assert device.read_zigbee_attr(led_ep, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF) == "0"
        device.zcl_relay_on(led_ep)
        assert device.get_gpio("B1")
        assert device.read_zigbee_attr(led_ep, ZCL_CLUSTER_ON_OFF, ZCL_ATTR_ONOFF) == "1"
        assert device.get_gpio("B0")  # relay still untouched


def test_no_led_endpoint_without_ei_option() -> None:
    # Without EI the endpoint layout is unchanged: no endpoint 2 for the LED
    with StubProc(device_config="A;B;RB0;IB1;") as proc:
        device = Device(proc)
        device.zcl_relay_on(1)
        assert device.get_gpio("B0") and device.get_gpio("B1")
        with pytest.raises(Exception):
            device.zcl_relay_off(2)
        assert device.get_gpio("B1")  # LED untouched, still follows relay


def test_ei_option_without_indicator_adds_nothing() -> None:
    with StubProc(device_config="A;B;RB0;EI;") as proc:
        device = Device(proc)
        device.zcl_relay_on(1)
        assert device.get_gpio("B0")
        with pytest.raises(Exception):
            device.zcl_relay_off(2)
