# FIREWHEEL Docker

> [!WARNING]
> This feature is currently in beta testing! Use at your own risk!

> [!NOTE]
> The FIREWHEEL docker container is based on the [minimega](https://github.com/sandia-minimega/minimega/) container image!

## Install Docker

Follow the official installation instructions: [Install Docker Engine](https://docs.docker.com/engine/install/)

For development purposes, it maybe helpful to add your user to the `docker` group: `sudo usermod -aG docker $USER`

## Getting Started

The easiest way to get started is to use the existing pre-built container provided by GitHub's container registry (found [here](https://github.com/sandialabs/firewheel/pkgs/container/firewheel/)).

If building the image is necessary, than it must be built from the base directory of the FIREWHEEL repository.

```bash
docker build -t firewheel -f docker/firewheel.dockerfile .
```

### Low-Trust Environments

If the container is running in a low-trust environment (e.g., volumes cannot be mounted or additional software cannot be installed on the host) than the container will still run, but _likely_ lack the ability to launch VMs or connect together.
Effectively, this breaks minimega, but still enables the user to design and code the topology.
That is, building new model components and topologies is still possible as is checking for dependency issues, syntax errors, etc.
Model Components such as [`misc.print_graph`](https://sandialabs.github.io/firewheel/model_components/misc.print_graph.html) can be further leveraged to verify the network topology and scheduled events will occur as expected.
To run the FIREWHEEL container in low-trust mode, use:

```bash
sudo docker run --rm -it ghcr.io/sandialabs/firewheel:main
```

> [!NOTE]
> During some tests, we were able to still launch VMs without KVM by changing the default CPU model from `host` to `qemu64` (see [minimega.parse_experiment_graph](https://github.com/sandialabs/firewheel_repo_base/blob/main/src/firewheel_repo_base/minimega/parse_experiment_graph/plugin.py#L53)).
> However, there is a performance difference (due to using the [default CPU models](https://www.qemu.org/docs/master/system/i386/cpu.html#default-x86-cpu-models) which are designed to work on all systems but "leave the guest OS vulnerable to various CPU hardware flaws").
> In addition to the CPU model change, VMs must **NOT** have a network interface (as OVS will not work).

### High-Trust Environments

To access the full range of capabilities (including launching VMs), this docker container needs various system privileges and mounted volumes.

> [!IMPORTANT]
> Host Requirements:
> * The host running the docker container must have Open vSwitch installed.
> * The host running the docker container must have QEMU/KVM installed.

Once the prerequisites have been met, the FIREWHEEL container can be started via:

```bash
sudo docker run -it --rm --privileged --cap-add ALL \
            --mount type=bind,source="/dev,target=/dev" \
            --mount type=bind,source="/lib/modules,target=/lib/modules,readonly" \
            ghcr.io/sandialabs/firewheel:main
```

The additional privileges and system mounts (e.g. `/dev`) are required for the Open vSwitch process to run inside the container and to allow minimega to perform file injections.
Optionally, users can add `-p 9001:9001` to expose the [miniweb](https://sandialabs.github.io/firewheel/tutorials/router_tree.html#using-miniweb) port to the host system for easy access.

## Docker Environment

Once the container is launched, its [entry](./fsroot/usr/local/bin/entry) script starts SSH (on port 2222) and minimega, configures FIREWHEEL for a single node, runs `firewheel init`, `firewheel sync`, and `firewheel restart hard`, and then "drops" the user into a new [tmux](https://github.com/tmux/tmux/wiki) session.
If a command is passed to the container, it is run instead of tmux.
Without a TTY, the script exits once FIREWHEEL is ready (e.g., for CI jobs), unless `FIREWHEEL_KEEP_ALIVE=true` is set.

> [!NOTE]
> The tmux default prefix key is `C-a`, which means the <kbd>Ctrl</kbd> key and <kbd>a</kbd> (e.g., <kbd>Ctrl</kbd>+<kbd>a</kbd>).

Users will need to install any extra images or load any new model components that need to be placed into the environment.
It is also possible to mount a new volume with those pre-loaded model components, for example, by appending the option `--mount type=bind,source="/opt/firewheel/model_components,target=/models"`.
Then once the environment is started, simply add that path as a new model component repository (e.g., `firewheel repository install /models`).

## Architecture

The same image supports two layouts.

**Single container (default).**
Everything runs in one container, and FIREWHEEL owns minimega (`minimega.managed: True`): it starts, restarts, and cleans minimega as it does on a bare-metal installation.

```text
+------------------------- firewheel container -------------------------+
| FIREWHEEL CLI, sshd :2222 (Helpers run over SSH to this host)         |
| minimega + Open vSwitch + miniweb :9001                               |
|   `- started by minimega `background`: gRPC server :50051,            |
|      discovery :8080, VM Resource Handlers (one per VM)               |
| QEMU VMs                                                              |
+-----------------------------------------------------------------------+
```

**Separate minimega container.**
minimega runs as its own long-lived container, and FIREWHEEL treats it as external (`minimega.managed: False`).
Other minimega-based tools can share it, each in its own minimega namespace.

```text
+---- firewheel container ----+      +------------ minimega container ------------+
| FIREWHEEL CLI, sshd :2222   | ---> | minimega + Open vSwitch + miniweb :9001    |
| (no privileges needed)      | sock |   `- gRPC server, discovery, VM Resource   |
+-----------------------------+      |      Handlers (via minimega `background`)  |
                                     | QEMU VMs                                   |
+---- e.g., phenix ----------+ ----> |                                            |
+-----------------------------+      +--------------------------------------------+
   shared: /tmp/minimega (socket), FIREWHEEL config, /scratch/firewheel, /tmp/firewheel
```

The minimega container uses the FIREWHEEL image, not the plain minimega image: processes that minimega starts with `background` run in minimega's container (with minimega's environment), so FIREWHEEL must be installed there too.

## Running minimega in a Separate Container

minimega can run as its own container, which FIREWHEEL (and other minimega-based tools such as [phenix](https://github.com/sandialabs/sceptre-phenix)) then share.
Restarting or replacing the FIREWHEEL container then does not affect minimega or the VMs of other tools.
See [docker-compose.shared-minimega.yml](./docker-compose.shared-minimega.yml):

```bash
docker compose -f docker/docker-compose.shared-minimega.yml up -d
docker exec -it firewheel bash
```

Both services use the FIREWHEEL image (see [Architecture](#architecture)) and host networking, so that they share the host's hostname, which FIREWHEEL and minimega use to identify the node.
Only the minimega container is privileged; it runs QEMU/KVM, Open vSwitch, and disk injections.
The FIREWHEEL container only needs privileges (and `/dev`) for Helpers that run QEMU locally, such as `firewheel vm builder`.
The following environment variables enable this setup:

| Variable | Container | Effect |
|---|---|---|
| `MM_FOREGROUND=true` | minimega | [start-minimega.sh](./fsroot/start-minimega.sh) runs minimega in the foreground as the container's main process. |
| `MM_ABSSNAPSHOT=true` | minimega | Use absolute paths to backing images in snapshots (needed by phenix). Defaults to `false`. |
| `FIREWHEEL_EXTERNAL_MINIMEGA=true` | FIREWHEEL | Sets `minimega.managed: False` and waits for the external minimega instead of starting one. FIREWHEEL then never starts, stops, or cleans minimega and only clears its own namespace. On shutdown, only `firewheel stop` is run (no processes are killed and `/tmp` is not removed). |
| `FIREWHEEL_KEEP_ALIVE=true` | FIREWHEEL | Keeps the container running without a TTY (e.g., as a Compose service). |
| `FIREWHEEL_CONFIG=<path>` | both | Location of the FIREWHEEL configuration, e.g., on a volume shared by both containers. If the file does not exist, the FIREWHEEL container copies the image's configuration there. It must be set for minimega too, because processes that minimega starts inherit its environment. |

The minimega base directory (`/tmp/minimega`), `/scratch/firewheel`, and `/tmp/firewheel` must also be shared, at the same paths, by both containers.
Both containers must use the same image version, because the gRPC server and VM Resource Handlers run from the minimega container's FIREWHEEL installation.

With `minimega.managed: False`, FIREWHEEL:
* only checks that minimega is reachable in `firewheel start`, and clears only its own namespace (`minimega.namespace`) instead of running `clear all`, which would destroy the VMs of every namespace;
* does not start miniweb (the minimega container runs it) and starts the gRPC server only if minimega does not already run one;
* never stops, restarts, or cleans minimega or Open vSwitch, including in `firewheel stop hard` and `firewheel mm clean_bridge`;
* does not rewrite the minimega configuration file when `minimega.base_dir` or `minimega.files_dir` change.

On shutdown, the FIREWHEEL container only runs `firewheel stop`; minimega, its base directory, and the VMs of other tools are left alone.
To reset minimega itself, restart the minimega container (which destroys the VMs of every tool that uses it).

Limitations:
* This layout is single node.
* The host must provide KVM and the `openvswitch` kernel module, and must not run its own minimega or Open vSwitch service: the minimega container runs Open vSwitch on the host's (shared) kernel datapath.
* minimega's *active* namespace is global to the minimega instance. FIREWHEEL sets it to `minimega.namespace`, so other tools should always name their namespace in their commands (e.g., `minimega -namespace <name> -e ...`).

## FIREWHEEL, minimega, and miniweb configuration

By default, this container sets a number of configuration values for the user.
Rather than describing them here, we refer to the following places:
* FIREWHEEL settings are provided in both [firewheel.dockerfile](./firewheel.dockerfile) and [entry](./fsroot/usr/local/bin/entry).
* minimega settings are provided in both [start-minimega.sh](./fsroot/start-minimega.sh) and [minimega](./fsroot/etc/default/minimega).
* miniweb settings are provided in [start-minimega.sh](./fsroot/start-minimega.sh).

The pre-built FIREWHEEL container accepts arguments to customize builds, with unset arguments defaulting to sensible defaults (the FIREWHEEL team's recommended settings).

These arguments allow a container to be built with:
1. A custom base image:
   ```bash
   docker build --build-arg MINIMEGA_BASE_IMAGE="custom-image:latest" \
                -t firewheel -f docker/firewheel.dockerfile .
   ```
2. Minimega environment variable settings (e.g, `MM_BASE`, `MM_FILEPATH`, etc.):
   ```bash
   docker build --build-arg BUILD_MM_BASE="/scratch/minimega" \
                -t firewheel -f docker/firewheel.dockerfile .
   ```
3. A subset of [environment variables used by FIREWHEEL's `install.sh` script](https://sandialabs.github.io/firewheel/install/install.html) (e.g,. `DEFAULT_OUTPUT_DIR`, `GRPC_HOSTNAME`, `EXPERIMENT_INTERFACE`, etc.): 
   ```bash
   docker build --build-arg BUILD_DEFAULT_OUTPUT_DIR="/scratch"
                -t firewheel -f docker/firewheel.dockerfile .
   ```

Note that in the case of environment variables that will be passed through to the FIREWHEEL environment and scripts, the corresponding build argument on the command line is given using the `BUILD_` prefix.

For more information, see the documentation for [Docker build variables](https://docs.docker.com/build/building/variables).

## Technical Details

As with most docker containers, the default user is `root`.
However, we have also created a separate `firewheel` user that has a large `uid` and can be used in low-trust environments where a root user may not be permitted.

### Default Program Changes

To enable FIREWHEEL to work properly (without any modifications) the docker based implementation needed to avoid some FIREWHEEL/minimega required packages.
These include:
- `sudo` - and specifically `sudo systemctl`, as there is no systemd in the container.
  The wrapper emulates `systemctl start|stop|restart minimega` (starting minimega with [start-minimega.sh](./fsroot/start-minimega.sh) and stopping minimega and miniweb), ignores all other `systemctl` commands, and runs every other command directly.
- `chgrp` - which does nothing.

Therefore, we have created wrappers around these programs to adjust the behavior.
However, the original programs have been kept/renamed to `<progname>-old` (e.g., `chgrp-old`).
Therefore, if these programs are needed, they are still available, but will not be used by FIREWHEEL.

### Minimega Differences

The minimega container provides a [`start-minimega.sh`](https://github.com/sandia-minimega/minimega/blob/master/docker/start-minimega.sh) script which is overwritten by a customized version in the FIREWHEEL container.
By default, the customized script starts Open vSwitch, miniweb, and minimega in the background, exits early if minimega is already running, and returns once minimega answers on its socket (or fails after 30 seconds), so that FIREWHEEL can use minimega right away.
miniweb and minimega are detached from the script's output, so that a Helper which (re)starts minimega over SSH does not wait for them to exit.
With `MM_FOREGROUND=true`, minimega instead replaces the script as the container's main process (see [Running minimega in a Separate Container](#running-minimega-in-a-separate-container)).

Additionally, we include a minimega environment variables configuration file (described above) which can be used/changed as needed.
Within the container it is located at `/etc/default/minimega`.
