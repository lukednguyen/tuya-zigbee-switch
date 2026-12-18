#ifndef _RELAY_CLUSTER_H_
#define _RELAY_CLUSTER_H_

#include "base_components/led.h"
#include "base_components/relay.h"
#include <stdint.h>

#include "hal/zigbee.h"

typedef struct {
    uint8_t              relay_idx;
    uint8_t              endpoint;
    uint8_t              startup_mode;
    uint8_t              indicator_led_mode;
    hal_zigbee_attribute attr_infos[5];
    relay_t *            relay;
    led_t *              indicator_led;
    uint8_t              indicator_state;
    uint8_t              output_policy;
    uint8_t              led_endpoint; // 0 if the LED has no endpoint of its own
} zigbee_relay_cluster;

void relay_cluster_add_to_endpoint(zigbee_relay_cluster *cluster,
                                   hal_zigbee_endpoint *endpoint);

void relay_cluster_on(zigbee_relay_cluster *cluster);
void relay_cluster_off(zigbee_relay_cluster *cluster);
void relay_cluster_toggle(zigbee_relay_cluster *cluster);

void relay_cluster_report(zigbee_relay_cluster *cluster);

/**
 * Set the indicator LED from its dedicated endpoint. Switches the LED to
 * manual mode (so it no longer follows the relay) and updates it.
 */
void relay_cluster_set_indicator(zigbee_relay_cluster *cluster, uint8_t state);

void update_relay_clusters();

void relay_cluster_callback_attr_write_trampoline(uint8_t endpoint,
                                                  uint16_t attribute_id);

#endif
