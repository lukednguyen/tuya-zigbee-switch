#ifndef _INDICATOR_CLUSTER_H_
#define _INDICATOR_CLUSTER_H_

#include "relay_cluster.h"
#include <stdint.h>

#include "hal/zigbee.h"

/**
 * A dedicated On/Off endpoint for a relay's indicator LED.
 *
 * Groups and binds can target this endpoint directly, so the LED can follow
 * commands (e.g. a group that also holds a smart bulb) without touching the
 * relay. Commands switch the LED to manual mode; its On/Off attribute always
 * reports the LED state.
 */
typedef struct {
    uint8_t               endpoint;
    zigbee_relay_cluster *relay_cluster;
    hal_zigbee_attribute  attr_infos[1];
} zigbee_indicator_cluster;

void indicator_cluster_add_to_endpoint(zigbee_indicator_cluster *cluster,
                                       zigbee_relay_cluster *relay_cluster,
                                       hal_zigbee_endpoint *endpoint);

#endif
