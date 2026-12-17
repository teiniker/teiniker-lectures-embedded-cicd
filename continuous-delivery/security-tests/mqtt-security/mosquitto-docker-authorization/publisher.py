import getpass
import ssl
import sys
import threading

import paho.mqtt.client as mqtt

BROKER_HOST = "localhost"
BROKER_PORT = 8883
CA_CERT = "certs/ca.crt"
USERNAME = "marge"

# Marge is only allowed to publish to the first topic (see config/acl)
MESSAGES = [
    ("sensors/distance", "42cm"),
    ("sensors/temperature", "99"),
]

connected = threading.Event()


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"[DEBUG] Connected: {reason_code}")
    if not reason_code.is_failure:
        connected.set()


def on_publish(client, userdata, mid, reason_code, properties):
    print(f"[DEBUG] Message {mid}: {reason_code}")


# With MQTT 5, the broker tells us if a message has been rejected
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv5)

# Don't store the password in the source code
client.username_pw_set(USERNAME, getpass.getpass(f"Password for {USERNAME}: "))

# TLS setup
client.tls_set(ca_certs=CA_CERT, tls_version=ssl.PROTOCOL_TLS_CLIENT)

client.on_connect = on_connect
client.on_publish = on_publish

client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
client.loop_start()

if not connected.wait(timeout=5):
    client.loop_stop()
    sys.exit("Connection failed, check the user name and the password.")

for topic, payload in MESSAGES:
    # QoS 1: The broker has to confirm the message
    info = client.publish(topic, payload, qos=1)
    print(f"[DEBUG] Message {info.mid}: Publishing '{payload}' to '{topic}'")
    info.wait_for_publish(timeout=5)

client.disconnect()
client.loop_stop()
