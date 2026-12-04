"""Simulate a node at a given distance: predictions CSV + MQTT uplinks.

Produces the same rows as the gateway's logs/predictions.csv and, with
--publish, the same uplink payload LoRaClient.on_receive sends to MQTT, so
the website shows it like live data. RSSI/SNR are extrapolated (not
measured) from the logs/predictions-{100,150}.csv trend toward the
RAK3172 sensitivity floor; every row is synthetic.
"""

import csv
import os
import time
from datetime import datetime, timedelta

import numpy as np

from src.config import RELAY_HYSTERESIS, get_logger
from src.decision.node_state import NodeState
from src.lora.client import PREDICTION_COLUMNS

logger = get_logger(__name__)

# Fit on real logs at 100/150 m (NLOS): SNR ~= 1.025*RSSI + 111.5, resid ~3.3.
MEAN_RSSI_200M = -112.0
RSSI_SIGMA = 3.5
RSSI_PHI = 0.75          # step-to-step correlation
RSSI_MIN, RSSI_MAX = -118, -92
SNR_SLOPE, SNR_INTERCEPT, SNR_NOISE = 1.025, 111.5, 3.3
SNR_MIN, SNR_MAX = -10, 12

RELAY_ADDR = 2
# Direct node->gateway frame lost -> only the relay's copy reaches the
# gateway (same as LoRaClient: relay duplicates are dropped when the direct
# frame arrived). Loss grows as RSSI nears the sensitivity floor.
LOSS_BASE, LOSS_SLOPE, LOSS_MIN, LOSS_MAX = 108, 20, 0.05, 0.6
# Relay->gateway link is short/LOS-like (see logs/predictions-los-50.csv).
RELAY_RSSI_MEAN, RELAY_RSSI_STD = -80, 4


def simulate(count, seed, node=1):
    rng = np.random.default_rng(seed)
    state = NodeState(hysteresis=RELAY_HYSTERESIS)
    start = datetime.now().replace(microsecond=0)
    dev = 0.0
    rows, uplinks = [], []
    for i in range(count):
        dev = RSSI_PHI * dev + rng.normal(0, RSSI_SIGMA * np.sqrt(1 - RSSI_PHI**2))
        if rng.random() < 0.02:                      # occasional deep fade
            dev -= rng.uniform(3, 6)
        rssi = int(np.clip(round(MEAN_RSSI_200M + dev), RSSI_MIN, RSSI_MAX))
        snr = int(np.clip(round(SNR_SLOPE * rssi + SNR_INTERCEPT
                                + rng.normal(0, SNR_NOISE)), SNR_MIN, SNR_MAX))
        ts = start + timedelta(seconds=i)
        sensor = {
            "index": 1,
            "temperature": round(float(rng.normal(28, 0.4)), 2),
            "humidity": round(float(np.clip(rng.normal(70, 3), 0, 100)), 1),
            "ph": round(float(rng.normal(6.5, 0.1)), 1),
            "nitrogen": int(rng.normal(150, 5)),
            "phosphorus": int(rng.normal(15, 1)),
            "potassium": int(rng.normal(270, 6)),
        }
        p_loss = float(np.clip((-rssi - LOSS_BASE) / LOSS_SLOPE, LOSS_MIN, LOSS_MAX))
        if rng.random() < p_loss:
            # Relay-forwarded frame: carries the relay link's RSSI/SNR, no
            # prediction, and never touches the node's trend window.
            r_rssi = int(np.clip(round(rng.normal(RELAY_RSSI_MEAN, RELAY_RSSI_STD)), -95, -65))
            r_snr = int(np.clip(round(rng.normal(12, 0.8)), 8, 13))
            uplinks.append({
                "metadata": {"rssi": r_rssi, "snr": r_snr},
                "uplink": sensor,
                "address": {"from": RELAY_ADDR, "to": 3},
                "prediction": None,
                "timestamp": 0,
            })
            continue

        label, relay_on, changed = state.observe(float(rssi), float(snr))
        prediction = None
        if label is not None:
            w = state.window
            (r2, s2), (r1, s1), (r0, s0) = w
            rows.append([ts.isoformat(), node, r2, r1, r0, s2, s1, s0,
                         label, int(relay_on), int(changed)])
            prediction = {"window": [[r, s] for r, s in w],
                          "predicted_quality": label,
                          "relay": relay_on, "changed": changed}
        uplinks.append({
            "metadata": {"rssi": rssi, "snr": snr},
            "uplink": sensor,
            "address": {"from": node, "to": 3},
            "prediction": prediction,
            "timestamp": 0,
        })
    return rows, uplinks


def run(args):
    rows, uplinks = simulate(args.count, args.seed)
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(PREDICTION_COLUMNS)
        w.writerows(rows)
    logger.info("Wrote %d prediction rows to %s", len(rows), args.output)

    if not args.publish:
        return

    from src import mqtt
    import threading
    threading.Thread(target=mqtt.start, daemon=True).start()
    time.sleep(3)  # let the websocket connect
    try:
        for i, u in enumerate(uplinks, 1):
            u["timestamp"] = int(time.time() * 1000)
            mqtt.publish_uplink(u)
            if u["prediction"] and u["prediction"]["changed"]:
                mqtt.publish_status({
                    "node": 1,
                    "predicted_quality": u["prediction"]["predicted_quality"],
                    "relay": u["prediction"]["relay"]})
            if i % 100 == 0:
                logger.info("Published %d/%d", i, len(uplinks))
            time.sleep(args.interval)
    finally:
        time.sleep(1)
        mqtt.stop()
