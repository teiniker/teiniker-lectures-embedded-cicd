# Mosquitto MQTT Using TLS, Authentication, and Authorization

This example extends [mosquitto-docker-auth](../mosquitto-docker-auth/README.md).
The broker already uses TLS for encryption and passwords for authentication.
However, every authenticated user can still read and write **all topics**.

Now we add **authorization**: an Access Control List (ACL) defines which user is
allowed to read or write which topics.

See also: [MQTT Security](../introduction/README.md)

## Generate TLS Certificates

We use **OpenSSL** to generate **self-signed certificates** for this example.

Nevertheless, we keep a separation between the **Certificate Authority (CA)**  
and the generated certificate. In this case, clients can use the CA  
certificate to establish the connection to the MQTT broker and perform  
the TLS handshake.

```bash
$ mkdir certs
$ cd certs

# Create a CA - Certificate Authority
$ openssl genrsa -out ca.key 4096
$ openssl req -x509 -new -nodes -key ca.key -sha256 -days 1024 -out ca.crt -subj "/CN=TestCA"

# Create Server Certificate
$ openssl genrsa -out server.key 4096
$ openssl req -new -key server.key -out server.csr -subj "/CN=localhost"
$ openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 500 -sha256

$ tree
.
├── ca.crt      # Public certificate of our Certificate Authority (CA)  
├── ca.key      # Private key of your CA
├── ca.srl      # Certificate Serial Number file
├── server.crt  # Signed certificate for your server
├── server.csr  # Certificate Signing Request (CSR)
└── server.key  # Private key of your server
```

## Create Password File

We need a native Mosquitto installation on our host to use the `mosquitto_passwd` tool:

```bash
$ sudo apt install mosquitto

# Stop Mosquitto service
$ sudo systemctl stop mosquitto

# Disable the Mosquitto service
$ sudo systemctl disable mosquitto
```

Create the directory for the password file:

```bash
$ mkdir -p auth
```

Create users and set their passwords:

```bash
$ mosquitto_passwd -c auth/passwords homer
$ mosquitto_passwd auth/passwords marge
```

Set the file permissions so Mosquitto can read it:

```bash
$ chmod 644 auth/passwords
```

```bash
$ cat ./auth/passwords
homer:$7$101$pPmJ4Nn/EtNUWR5M$KftBLTEynldi63eZJ3NGvkaXtvWrdRCrYT4uEqKdqOsM61duU2Mbhpd5xNYV56P41VsKIPRJfKtFsPpFl3Nq/w==
marge:$7$101$mlJfzwH/D5/SPxFB$QOrQgrAREXtxCxFsv3ExIegkvVHuuUG2Z52IZwPaZj3YioDG6MXLuDb3mzRh8XydvCXVUr/6ElXvuxcbwFYnjQ==
```

Mosquitto doesn't store the passwords as plain text. By default, version 2.0
uses **PBKDF2** with SHA-512 and a random salt for each password.

_Example:_ `$7$101$pPmJ4Nn/EtNUWR5M$KftBLTEynldi63eZJ3NGvkaXtvWrdRCrYT4uEqKdqOsM61duU2Mbhpd5xNYV56P41VsKIPRJfKtFsPpFl3Nq/w==`
* `$7$`: Mosquitto's identifier for PBKDF2 with SHA-512
* `101`: Number of iterations
* `pPmJ4Nn/EtNUWR5M`: Base64-encoded salt
* `KftBLT...Nq/w==`: Base64-encoded hash value

Because of the salt, equal passwords have different hash values. However,
PBKDF2 is not a memory-hard algorithm, and 101 iterations are very few. If an
attacker gets the password file, weak passwords can be cracked quickly. Thus,
use long random passwords and protect the password file.


## Create the Access Control List

The permissions are defined in the file `config/acl`:

```
# Access Control List (ACL) of the Mosquitto broker
# Everything that is not explicitly allowed is denied.

# Homer reads all sensor values and the status of all devices
user homer
topic read sensors/#
topic read devices/+/status

# Marge publishes distance values
user marge
topic write sensors/distance

# Every user can publish only its own status (%u = user name)
pattern write devices/%u/status
```

* `user`: The following `topic` lines apply to this user. The name must be the
    same as in the password file.

* `topic read`: The user can receive messages from this topic.

* `topic write`: The user can publish messages to this topic.

* `pattern`: This rule applies to all users. `%u` is replaced by the name of
    the user.

* Wildcards: `+` matches exactly one level of a topic, `#` matches all
    following levels.

This results in the following permissions:

| Topic                  | homer      | marge      |
|------------------------|------------|------------|
| `sensors/distance`     | read       | write      |
| `sensors/temperature`  | read       | no access  |
| `devices/homer/status` | read/write | no access  |
| `devices/marge/status` | read       | write      |
| all other topics       | no access  | no access  |

The ACL contains no secrets. Therefore, it is stored in the directory `config`,
which is part of the Git repository. In this way, all changes of permissions can
be reviewed and traced.


## Configure the Broker

In `config/mosquitto.conf`, we only have to add the option `acl_file`:

```
persistence true
persistence_location /mosquitto/data/

listener 8883
protocol mqtt

# Authentication
allow_anonymous false
password_file /mosquitto/auth/passwords

# Authorization
acl_file /mosquitto/config/acl

# Transport Layer Security
cafile /mosquitto/certs/ca.crt
certfile /mosquitto/certs/server.crt
keyfile /mosquitto/certs/server.key
```


## Start the Mosquitto Broker with Docker Compose

The following `docker-compose.yml` file shows all required settings:

```yaml
services:
  mosquitto:
    image: eclipse-mosquitto:2.0
    container_name: mqtt-broker
    ports:
      - "8883:8883"
    volumes:
      - ./config:/mosquitto/config:ro
      - ./data:/mosquitto/data
      - ./certs:/mosquitto/certs
      - ./auth:/mosquitto/auth
    restart: unless-stopped
```

In contrast to the previous example, we mount the whole directory `config`, and
we mount it **read-only** (`:ro`). Thus, the container can't change its own
permissions, and the files still belong to us on the host.

```bash
# Create and run mqtt-broker as Docker container
$ docker compose up -d

# Follow the live output (logs) of the mqtt-broker Docker container
$ docker logs -f mqtt-broker

# Stop all containers and remove them
$ docker compose down
```

The log contains some messages that we can ignore in this example:

* `chown: ... Read-only file system`: The start script tries to change the owner
    of the configuration files, which is not possible because of `:ro`.

* `Warning: File ... has world readable permissions`: Future versions of
    Mosquitto will require that only the broker can read the ACL and password
    files. If we update the image, we have to adapt the owner and the
    permissions.


## Test the Permissions

### Allowed Access

Homer subscribes to all sensor values and to the status of all devices:

```bash
$ mosquitto_sub -h localhost -p 8883 --cafile certs/ca.crt -u homer -P homer -t 'sensors/#' -t 'devices/+/status' -v
```

In a second terminal, Marge publishes a distance value and a status message:

```bash
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -u marge -P marge -t sensors/distance -m 42cm

$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -u marge -P marge -t devices/marge/status -m online
```

Homer receives both messages:

```
sensors/distance 42cm
devices/marge/status online
```

* `--cafile certs/ca.crt`: The CA certificate used to verify the broker.
* `-u`, `-P`: User name and password. In practice, don't use `-P`, because the
    password appears in the shell history and in the process list.
* `-v`: Shows the topic in addition to the message.


### Forbidden: Publish to a Topic

Marge is not allowed to publish temperature values:

```bash
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -u marge -P marge -t sensors/temperature -m 99
```

Homer doesn't receive the message, but Marge **doesn't see an error** either.
MQTT 3.1.1 has no way to report it. With MQTT 5 (`-V 5`) and QoS 1 (`-q 1`), the
broker returns the reason:

```bash
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -u marge -P marge -t sensors/temperature -m 99 -V 5 -q 1
Warning: Publish 1 failed: Not authorized.
```

Other forbidden messages lead to the same warning:

```bash
# Homer can read sensor values, but can't publish fake values
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -u homer -P homer -t sensors/distance -m 666cm -V 5 -q 1

# Marge can't change the status of another user
$ mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -u marge -P marge -t devices/homer/status -m offline -V 5 -q 1
```

### Forbidden: Subscribe to a Topic

Marge tries to read all messages:

```bash
$ mosquitto_sub -h localhost -p 8883 --cafile certs/ca.crt -u marge -P marge -t '#' -v
```

The command seems to work, but Marge **never receives a message**. Mosquitto
accepts the subscription and checks the `read` permission when it delivers a
message.


### Python Client

The program `publisher.py` connects as Marge and publishes an allowed and a
forbidden message. It requires the library `paho-mqtt`, which is part of the
`requirements.txt` file in the root directory of the repository.

```bash
$ python publisher.py
Password for marge:
[DEBUG] Connected: Success
[DEBUG] Message 1: Publishing '42cm' to 'sensors/distance'
[DEBUG] Message 1: Success
[DEBUG] Message 2: Publishing '99' to 'sensors/temperature'
[DEBUG] Message 2: Not authorized
```
The subscriber of Homer must still be running. Otherwise, the broker reports
`No matching subscribers` for the first message, which is not an error.


## Change the Permissions

After changing the file `config/acl`, the broker must reload it. This is
possible without a restart by sending the signal `SIGHUP`, so all clients stay
connected:

```bash
$ docker kill -s HUP mqtt-broker
```

## References

* [MQTT Security](../introduction/README.md)
* [Mosquitto: Configuration File (acl_file)](https://mosquitto.org/man/mosquitto-conf-5.html)
* [Mosquitto: Authentication Methods](https://mosquitto.org/documentation/authentication-methods/)
* [Mosquitto: mosquitto_passwd man page](https://mosquitto.org/man/mosquitto_passwd-1.html)

_Egon Teiniker, 2025-2026, GPL v3.0_
