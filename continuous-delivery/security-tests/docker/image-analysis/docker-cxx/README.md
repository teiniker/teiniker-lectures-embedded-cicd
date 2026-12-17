# Docker Image Analysis: docker-cxx

In this example, we build a Docker image for a small C++ program, analyze it
with Docker and [Trivy](../trivy/README.md), and then improve it step by step.

The exact sizes and numbers of vulnerabilities shown here are snapshots. They
change with new package versions and new entries in the vulnerability database.


## Build a Docker Image

We can build an image from the `Dockerfile` that can be run as a container
just like an image pulled from Docker Hub.

```bash
# Build the Docker image with the tag "hello-cmake"
$ docker build -t hello-cmake .

# List local images to confirm the image was created
$ docker image ls

# Show the layers and build steps of the hello-cmake image
$ docker image history hello-cmake
```

The history shows where the size of the image comes from (shortened output):

```
CREATED BY                                      SIZE
CMD ["./hello"]                                 0B
WORKDIR /app/build                              4.1kB
RUN /bin/sh -c mkdir -p build && cd build &&…   311kB
COPY . . # buildkit                             24.6kB
WORKDIR /app                                    8.19kB
RUN /bin/sh -c apk add --no-cache g++ make c…   351MB
CMD ["/bin/sh"]                                 0B
ADD alpine-minirootfs-3.24.4-x86_64.tar.gz /…   9.09MB
```

Almost the complete image consists of **build tools** that are not needed to
run the program.


## Inspect the Image

The configuration and the content of an image can be analyzed without any
additional tools:

```bash
# Show the configured user (empty output means root)
$ docker image inspect --format '{{.Config.User}}' hello-cmake

# Show the user at runtime
$ docker run --rm hello-cmake id -un
root

# List the files in the application directory
$ docker run --rm hello-cmake ls /app
CMakeLists.txt
Dockerfile
README.md
build
hello.cpp

# Search for tools which are useful for an attacker
$ docker run --rm hello-cmake which g++ wget nc
/usr/bin/g++
/usr/bin/wget
/usr/bin/nc
```

We can see the following problems:
* The program runs as **root**.
* The image contains the **source code** and other project files, because
    `COPY . .` copies the complete directory.
* The image contains a compiler and network tools. An attacker can use them
    after breaking into the container.


## Scan the Image for Vulnerabilities

```bash
$ trivy image hello-cmake:latest
```
```
┌────────────────────────────────────┬────────┬─────────────────┬─────────┐
│               Target               │  Type  │ Vulnerabilities │ Secrets │
├────────────────────────────────────┼────────┼─────────────────┼─────────┤
│ hello-cmake:latest (alpine 3.24.4) │ alpine │       37        │    -    │
└────────────────────────────────────┴────────┴─────────────────┴─────────┘
```

The detailed report starts with a summary by severity:

```
Total: 37 (UNKNOWN: 0, LOW: 10, MEDIUM: 17, HIGH: 10, CRITICAL: 0)
```

How to read the report:
* **Library** and **Installed Version** show the affected package.
* **Fixed Version** shows the version which contains the fix. If there is
    one, an update solves the problem.
* The same vulnerability is counted once **per package**. Here, the 37
    findings are caused by only 19 different CVEs.
* A finding doesn't mean that our program can be attacked. We have to check
    if the vulnerable function is used at all.

To find out where the vulnerabilities come from, we scan the base image:

```bash
$ trivy image alpine:latest
```

In this case, 34 of the 37 findings are already part of the **base image**.

Useful options:

```bash
# Show only severe vulnerabilities
$ trivy image --severity HIGH,CRITICAL hello-cmake:latest

# Show only vulnerabilities for which a fix is available
$ trivy image --ignore-unfixed hello-cmake:latest
```


## Scan the Dockerfile

Trivy can also find misconfigurations in the `Dockerfile`:

```bash
$ trivy config Dockerfile
```

| ID      | Severity | Finding                                          |
|---------|----------|--------------------------------------------------|
| DS-0001 | MEDIUM   | The base image uses the tag `latest`             |
| DS-0002 | HIGH     | There is no `USER` command with a non-root user  |
| DS-0013 | MEDIUM   | `RUN cd ...` is used instead of `WORKDIR`        |
| DS-0026 | LOW      | There is no `HEALTHCHECK` instruction            |

Not every finding is relevant. A `HEALTHCHECK`, for example, makes sense for
a service, but not for a program that terminates immediately.


## Improvement 1: Update the Base Image

Docker reuses local base images and cached layers. Therefore, an image can
contain **outdated packages**, even if it has just been built. The following
options enforce an update:

```bash
# --pull      check for a newer version of the base image
# --no-cache  execute all build steps again
$ docker build --pull --no-cache -t hello-cmake .

$ trivy image hello-cmake:latest
```

In our example, the base image changed from Alpine 3.24.4 to 3.25.1, which
reduced the number of findings from **37 to 3**:

```
Total: 3 (UNKNOWN: 0, LOW: 0, MEDIUM: 3, HIGH: 0, CRITICAL: 0)
```

This is why images should be rebuilt regularly, even if the source code has
not changed.


## Improvement 2: Multi-Stage Build

The build tools are only needed to compile the program. In a **multi-stage
build**, only the executable is copied into the final image.

Create the file `Dockerfile.multi-stage`:

```Dockerfile
# Stage 1: Build a statically linked executable
FROM alpine:3.25 AS build
RUN apk add --no-cache g++ make cmake
WORKDIR /app
COPY CMakeLists.txt hello.cpp ./
RUN cmake -S . -B build -DCMAKE_EXE_LINKER_FLAGS=-static \
    && cmake --build build

# Stage 2: The final image contains only the executable
FROM scratch
COPY --from=build /app/build/hello /hello
USER 10001:10001
CMD ["/hello"]
```

The image `scratch` is empty and provides no shared libraries. Therefore, the
executable must be **statically linked**.

```bash
$ docker build -f Dockerfile.multi-stage -t hello-cmake:multi-stage .

$ docker run --rm hello-cmake:multi-stage

$ trivy config Dockerfile.multi-stage

$ trivy image hello-cmake:multi-stage
```

Comparison of the images:

| Property              | `latest`          | `multi-stage`     |
|-----------------------|-------------------|-------------------|
| Disk usage            | 488 MB            | 130 kB            |
| User                  | root              | 10001             |
| Shell and build tools | yes               | no                |
| Source code           | yes               | no                |
| Dockerfile findings   | 4                 | 1 (`HEALTHCHECK`) |
| Image findings        | 37 (3 if updated) | none reported     |

**Note**: "None reported" doesn't mean that there are no vulnerabilities.
Trivy detects operating system packages by using the package database, which
doesn't exist in this image. The libraries linked into the executable are
**invisible to the scanner**. We have to track them in another way, for
example by scanning the build stage:

```bash
$ docker build -f Dockerfile.multi-stage --target build -t hello-cmake:build .

$ trivy image hello-cmake:build
```


## Use in a CI Pipeline

By default, Trivy returns the exit code 0, even if it finds vulnerabilities.
With `--exit-code 1`, a pipeline stops if there are severe findings:

```bash
$ trivy image --exit-code 1 --severity HIGH,CRITICAL hello-cmake:latest
$ echo $?
```

New vulnerabilities are also found in images that have already been deployed.
A **Software Bill of Materials (SBOM)** lists all detected components of an
image and can be scanned again later without the image:

```bash
$ trivy image --format cyclonedx --output sbom.json hello-cmake:latest

$ trivy sbom sbom.json
```


## Clean Up

```bash
$ docker image rm hello-cmake:latest hello-cmake:multi-stage hello-cmake:build
```


## References

* [Trivy Examples](../trivy/README.md)
* [Docker Security Aspects](../../introduction/README.md)
* [Docker: Multi-Stage Builds](https://docs.docker.com/build/building/multi-stage/)
* [Docker: Building Best Practices](https://docs.docker.com/build/building/best-practices/)
* [Trivy Documentation](https://trivy.dev/docs/latest/)

*Egon Teiniker, 2025-2026, GPL v3.0*
