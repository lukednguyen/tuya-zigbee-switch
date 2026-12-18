#include "indicator_cluster.h"
#include "cluster_common.h"
#include "consts.h"
#include "hal/printf_selector.h"

#define MAX_INDICATOR_ENDPOINT    16

static zigbee_indicator_cluster *indicator_cluster_by_endpoint[MAX_INDICATOR_ENDPOINT];

static hal_zigbee_cmd_result_t indicator_cluster_callback(uint8_t endpoint,
                                                          uint16_t cluster_id,
                                                          uint8_t command_id,
                                                          void *cmd_payload,
                                                          uint16_t cmd_payload_len) {
    if (endpoint >= MAX_INDICATOR_ENDPOINT ||
        indicator_cluster_by_endpoint[endpoint] == NULL) {
        return HAL_ZIGBEE_CMD_SKIPPED;
    }
    zigbee_relay_cluster *relay_cluster =
        indicator_cluster_by_endpoint[endpoint]->relay_cluster;

    switch (command_id) {
    case ZCL_CMD_ONOFF_ON:
    case ZCL_CMD_ON_WITH_RECALL_GLOBAL_SCENE:
        relay_cluster_set_indicator(relay_cluster, 1);
        break;

    case ZCL_CMD_ONOFF_OFF:
    case ZCL_CMD_OFF_WITH_EFFECT:
        relay_cluster_set_indicator(relay_cluster, 0);
        break;

    case ZCL_CMD_ONOFF_TOGGLE:
        relay_cluster_set_indicator(relay_cluster, !relay_cluster->indicator_state);
        break;

    default:
        printf("Unknown indicator OnOff command: %d\r\n", command_id);
        return HAL_ZIGBEE_CMD_SKIPPED;
    }
    return HAL_ZIGBEE_CMD_PROCESSED;
}

void indicator_cluster_add_to_endpoint(zigbee_indicator_cluster *cluster,
                                       zigbee_relay_cluster *relay_cluster,
                                       hal_zigbee_endpoint *endpoint) {
    cluster->endpoint      = endpoint->endpoint;
    cluster->relay_cluster = relay_cluster;
    if (endpoint->endpoint < MAX_INDICATOR_ENDPOINT) {
        indicator_cluster_by_endpoint[endpoint->endpoint] = cluster;
    }
    relay_cluster->led_endpoint = endpoint->endpoint;

    // The On/Off attribute mirrors the LED state (read only; use commands)
    SETUP_ATTR(0, ZCL_ATTR_ONOFF, ZCL_DATA_TYPE_BOOLEAN, ATTR_READONLY,
               relay_cluster->indicator_state);

    endpoint->clusters[endpoint->cluster_count].cluster_id      = ZCL_CLUSTER_ON_OFF;
    endpoint->clusters[endpoint->cluster_count].attribute_count = 1;
    endpoint->clusters[endpoint->cluster_count].attributes      = cluster->attr_infos;
    endpoint->clusters[endpoint->cluster_count].is_server       = 1;
    endpoint->clusters[endpoint->cluster_count].cmd_callback    =
        indicator_cluster_callback;
    endpoint->cluster_count++;
}
