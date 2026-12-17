# MQTT Security

MQTT is a lightweight publish/subscribe protocol that is widely used in
embedded systems and the Internet of Things (IoT). Devices don't communicate
directly with each other. They send messages to a **broker**, which forwards
them to all clients that have subscribed to the topic.

Therefore, the broker is the most important component to protect: whoever
controls the broker, or can access it without restrictions, can read and
manipulate **all messages** of the system. In embedded systems, a fake message
can have physical consequences, for example if it opens a door or starts a
motor.

MQTT itself is **not secure by default**. Without additional measures, all
messages are sent as plain text. The protocol only defines optional fields for
a user name and a password. It is our task to configure the broker properly.


## Overview

The **Mosquitto broker** provides the following security mechanisms:

| Mechanism      | Question                          | Configuration          |
|----------------|-----------------------------------|------------------------|
| TLS            | Can others read or modify data?   | `certfile`, `keyfile`  |
| Authentication | Who is the client?                | `password_file`        |
| Authorization  | What is the client allowed to do? | `acl_file`             |

These mechanisms **complement each other**, and we need all of them:

* Without TLS, an attacker can read the passwords used for authentication.

* Without authentication, the broker doesn't know who is connected and can't
    assign permissions.

* Without authorization, every authenticated client can access all topics.

Typical threats are:

* **Eavesdropping**: An attacker in the same network reads the messages.

* **Manipulation**: An attacker modifies messages on their way.

* **Fake messages**: An unauthorized client publishes wrong sensor values or
    commands.

* **Fake broker**: Clients connect to the server of an attacker.

* **Password guessing**: An attacker tries many passwords, see
    [mosquitto-docker-attack](../mosquitto-docker-attack/README.md).

* **Denial of service**: The broker is overloaded by too many connections or
    by very large messages.

### Secure Defaults

Since version 2.0, Mosquitto uses more secure default settings:

* Without a configured `listener`, the broker accepts connections only from
    the **local host**.

* If a `listener` is configured, anonymous clients are rejected unless we set
    `allow_anonymous true`.

Many tutorials use `allow_anonymous true` to get started quickly. This setting
should never be used in production.


## Transport Layer Security

Without TLS, MQTT sends everything as **plain text**, including the password.
We can show this with a simple experiment. Instead of a broker, we start
`nc` (netcat), which only displays the received bytes:

```bash
# Terminal 1
$ nc -l -p 1884 | xxd

# Terminal 2
$ mosquitto_pub -h localhost -p 1884 -u homer -P Passw0rd \
    -t sensors/distance -m 42cm
```

After stopping the client with `Ctrl+C`, we can see the user name and the
password in terminal 1:

```
00000000: 101d 0004 4d51 5454 04c2 003c 0000 0005  ....MQTT...<....
00000010: 686f 6d65 7200 0850 6173 7377 3072 64    homer..Passw0rd
```

The experiment shows two problems: everyone who can observe the network
traffic can read the password, and the client sends the password to **any
server**, without checking if it is the right broker.

TLS solves both problems:

* **Confidentiality**: Messages, topics, and passwords are encrypted.

* **Integrity**: Modified messages are detected.

* **Authentication of the broker**: The broker proves its identity with a
    certificate. The client verifies this certificate by using the certificate
    of the Certificate Authority (CA).


### Configuration

```
listener 8883
cafile /mosquitto/certs/ca.crt
certfile /mosquitto/certs/server.crt
keyfile /mosquitto/certs/server.key
```

By convention, port **8883** is used for MQTT over TLS, and port **1883** for
unencrypted MQTT. In production, the unencrypted port should not be accessible
from the network.

### What to Consider

* **Never use `--insecure` in production**. With this option, the client
    doesn't check if the host name matches the certificate. The connection is
    encrypted, but possibly with the wrong server.

* Protect the **private keys**. The key of the CA (`ca.key`) is not needed on
    the broker and should be stored in a different place.

* Certificates **expire**. Plan in advance how to replace them on the devices.

* Devices need a correct **system time** to check the validity period. This is
    often a problem on embedded systems without a real-time clock.

* TLS needs additional memory and computing time. On small microcontrollers,
    keep the connection open instead of creating a new one for each message.

* TLS protects the connection, **not the broker**. The broker can read all
    messages. If this is not acceptable, the application has to encrypt the
    content of the messages (end-to-end encryption).

_Example:_ [mosquitto-docker-tls](../mosquitto-docker-tls/README.md)


## Authentication

In the TLS example, the client checks the identity of the broker, but the
broker accepts every client (`allow_anonymous true`). With authentication, the
broker also checks the **identity of the clients**:

* Only known devices and users can connect to the broker.

* Permissions can be assigned to each client (see Authorization).

* Activities in the log file can be assigned to a client.

* If a device is stolen or compromised, we can disable its account without
    affecting other devices.

### User Name and Password

```
listener 8883
allow_anonymous false
password_file /mosquitto/auth/passwords
```

The password file is created with the tool `mosquitto_passwd`. It doesn't
contain plain text passwords, but **salted hash values**. By default, Mosquitto
2.0 uses PBKDF2 with SHA-512, which can be recognized by the prefix `$7$`.

A client without valid credentials is rejected:

```bash
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt \
    -t sensors/distance -m 42cm
Connection error: Connection Refused: not authorised.
```

What to consider:

* Use password authentication only **together with TLS**.

* Use a separate account with its own password for **each device**.

* Use long random passwords. Mosquitto doesn't lock an account after failed
    logins, so weak passwords can be guessed.

* Don't write passwords into the source code or commit them to Git.

_Example:_ [mosquitto-docker-auth](../mosquitto-docker-auth/README.md)


### Client Certificates

As an alternative to passwords, clients can use their own certificates. This
is called **mutual TLS (mTLS)**, because both sides verify each other:

```
listener 8883
cafile /mosquitto/certs/ca.crt
certfile /mosquitto/certs/server.crt
keyfile /mosquitto/certs/server.key

require_certificate true
use_identity_as_username true
```

* `require_certificate`: Clients without a valid certificate are rejected.
* `use_identity_as_username`: The Common Name (CN) of the certificate is used
    as the user name. No password is needed.

```bash
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt \
    --cert certs/sensor-1.crt --key certs/sensor-1.key \
    -t devices/sensor-1/status -m online
```

The private key is never sent over the network and can't be guessed. On the
other hand, we have to create, distribute, renew, and revoke a certificate for
each device. This is a good choice for a large number of devices.


## Authorization

Access can be restricted in MQTT. The protocol itself doesn't define how,
but Mosquitto supports **Access Control Lists (ACLs)**. They define which user
can read or write which topics.

Without an ACL, **every authenticated client** can publish to all topics and
can read all messages by subscribing to `#`. A single compromised sensor is
then sufficient to control the whole system.


### Access Control List

The ACL file is added to the configuration of the broker:

```
acl_file /mosquitto/auth/acl
```

_Example:_ Content of the ACL file

```
# Homer is only allowed to read sensor data
user homer
topic read sensors/#

# Marge is only allowed to publish distance values
user marge
topic write sensors/distance

# Every user can write only to its own status topic
pattern write devices/%u/status
```

* `user`: The following `topic` lines apply to this user.

* `topic [read|write|readwrite|deny] <topic>`: Defines the permission. The
    wildcards `+` (one level) and `#` (all following levels) can be used.
    Without an access type, reading and writing are allowed.

* `pattern`: Applies to **all users**. `%u` is replaced by the user name and
    `%c` by the client id. Prefer `%u`, because a client can choose its client
    id freely.

As soon as an ACL file is used, everything that is not explicitly allowed is
**denied**.


### Test the Permissions

Homer subscribes to all sensor data:

```bash
$ mosquitto_sub -h localhost -p 8883 --cafile certs/ca.crt \
    -u homer -P homer -t 'sensors/#' -v
```

Marge publishes one allowed and one forbidden message:

```bash
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt \
    -u marge -P marge -t sensors/distance -m 42cm

$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt \
    -u marge -P marge -t sensors/temperature -m 99
```

Homer receives only the first message:

```
sensors/distance 42cm
```

**Attention**: The second command doesn't show an error message. The broker
discards the message, but MQTT 3.1.1 has no way to inform the client. With
MQTT 5 and QoS 1, we get a warning:

```bash
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt \
    -u marge -P marge -t sensors/temperature -m 99 -V 5 -q 1
Warning: Publish 1 failed: Not authorized.
```

Subscribing to a forbidden topic also seems to be successful. Mosquitto checks
the `read` permission when a message is **delivered**, so the client simply
doesn't receive any messages.


### Design of Topics and Permissions

* Follow the **principle of least privilege**: a sensor only needs to write
    its own values, and a display only needs to read them.

* Include the device in the topic, for example `devices/<device>/status`. This
    makes it easy to separate devices by using patterns.

* Separate **sensor data** and **commands**, for example `sensors/...` and
    `actuators/...`. Only a few clients should be able to send commands.

### Dynamic Security Plugin

The ACL file is sufficient for a small number of clients. For larger systems,
Mosquitto provides the **Dynamic Security plugin**. It manages clients, groups,
and roles, and permissions can be changed at runtime by using the tool
`mosquitto_ctrl`.


## Further Measures

* Keep the broker and the client libraries **up to date**.

* Limit resources with `max_connections`, `message_size_limit`, and
    `max_queued_messages` to make denial-of-service attacks more difficult.

* Run the broker in a separate network segment, and never expose it to the
    internet without TLS, authentication, and authorization.

* Monitor the log files for failed connection attempts.

* Treat received messages as **untrusted input**, and validate them in the
    application.


## References

* [Mosquitto: Configuration File](https://mosquitto.org/man/mosquitto-conf-5.html)
* [Mosquitto: TLS](https://mosquitto.org/man/mosquitto-tls-7.html)
* [Mosquitto: Authentication Methods](https://mosquitto.org/documentation/authentication-methods/)
* [Mosquitto: Dynamic Security Plugin](https://mosquitto.org/documentation/dynamic-security/)
* [Mosquitto: mosquitto_passwd](https://mosquitto.org/man/mosquitto_passwd-1.html)
* [Mosquitto: Security Advisories](https://mosquitto.org/security/)
* [MQTT Version 5.0 Specification](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)

_Egon Teiniker, 2025-2026, GPL v3.0_
