
.. _cli_helpers:

Available CLI Helpers
=====================

Helpers allow the extension of the CLI with new
"commands". They are invoked by name (the most common option) or using the :ref:`command_run` command. The name of the
file defining a Helper is used as the name of that Helper. Helpers available in
the current CLI session can be enumerated using the :ref:`command_list` command.

Below are all the available Helpers within FIREWHEEL. To learn more about Helpers
see :ref:`cli_helper_section`.

.. _helper_example_helpers_pytest:

example_helpers pytest
----------------------

.. program:: example_helpers pytest


Use this file as a template for new Python Helpers. If you retain the sections
(and just update the content) then the Helper should execute properly.

Arguments
+++++++++
When executed, this Helper will print out any passed in arguments.

Examples
++++++++

``firewheel example_helpers pytest``


.. _helper_example_helpers_subgroup:

example_helpers subgroup
------------------------

.. program:: example_helpers subgroup


This is an example of an index file. If no sub-Helper is called, the
Helper group's index file is automatically called.
Use this file as a template for new index Helpers. If you retain the sections
(and just update the content) then the index Helper should execute properly.

Arguments
+++++++++
N/A

Examples
++++++++

``firewheel example_helpers subgroup``


.. _helper_example_helpers_subgroup_test:

example_helpers subgroup test
-----------------------------

.. program:: example_helpers subgroup test


Use this file as a template for new Helpers. If you retain the sections
(and just update the content) then the Helper should execute properly.

Arguments
+++++++++
N/A

Examples
++++++++

``firewheel example_helpers subgroup test``


.. _helper_example_helpers_test:

example_helpers test
--------------------

.. program:: example_helpers test


Use this file as a template for new Helpers. If you retain the sections
(and just update the content) then the Helper should execute properly.

Arguments
+++++++++
N/A

Examples
++++++++

``firewheel example_helpers test``


.. _helper_experiment:

experiment
----------

.. program:: experiment


Create a FIREWHEEL experiment using a set of model components.

**Usage:**  ``firewheel experiment [-h] [--format {table,json}] [--profile] [--dry-run] [-f] [-r] [-ni] <model_component>[:<name1>=<value1>[:<name2>=<value2>]...] [<model_component2>[:<name1>=<value1>[:<name2>=<value2>]...]]``

All of the experiment Helper's command line arguments, along with any named
MC parameter value settings, must be included on a single line.

Named parameter value settings are passed into the model component's plugin.
If no name is provided, these arguments are treated as positional. Plugin
arguments are separated from both the model component and additional arguments
by a colon (:). (i.e. ``<mc>:<name1>=<value1>:<name2>=<value2>`` or a combination
of positional and named arguments ``<mc>:<value1>:<value2>:<named1>=<value3>``).
**No spaces are allowed.**

Because the colon separates arguments, argument values cannot contain a colon
(e.g. an IPv6 address). To avoid silently passing the wrong arguments to a
plugin, the following are rejected with an error:

* an empty argument, such as ``<mc>:`` or ``<mc>::<value>``,
* a named argument with no name, such as ``<mc>:=<value>``,
* the same name given more than once, such as ``<mc>:<name>=1:<name>=2``, and
* more than one ``=`` in an argument, such as ``<mc>:<name>=a=b``.

The ordering of model components on the command line provides an explicit
"depends" relationship among them. For example, ``firewheel experiment mc1 mc2``
implies that *mc2* will run after *mc1*.

For *most* experiments, users will want at least two model components: their
topology and some method of "doing something" with the topology. This could
include anything from exporting the topology (with the ``print_graph`` Model
Component) or realizing the topology into an emulation. The current method to
launch an experiment is to use the ``minimega.launch`` model component which uses
`minimega <https://www.sandia.gov/minimega>`_ to instantiate the emulation. **NOTE: This is not required**.
FIREWHEEL is extensible and enables users to create other experiment instantiation methods.

This Helper supports both human-readable table output and machine-readable
JSON output.

.. note::

    When using ``--format json``, this Helper requires non-interactive execution.
    Re-run with :option:`--no-install` to prevent interactive Model Component
    INSTALL prompting.

Arguments
+++++++++

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <model_component[:<value1>[:<param2>=<value2>]]>

    The model component to use in the experiment. More than one of these may be
    specified. (required)

    If the given Model Component's Plugin requires a parameter, the value can be passed to the MC by using a colon separated list (e.g. ``<model_component>:[value1]:[value2]``).
    Keyword parameters can be specified as well, using the traditional keyword format of ``name=value``.
    If no name is provided, these arguments are treated as positional.
    No spaces are allowed when providing MC parameters.

    Command-line examples:

    .. code-block:: bash

        $ # Single MC positional argument
        $ firewheel experiment tests.router_tree:3 minimega.launch
        $ # Muliple MC named arguments
        $ firewheel experiment tests.router_tree:3 tests.large_resource:size=1024:location_dir=/tmp:preload=True minimega.launch

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Print this experiment Helper description then exit. (optional)

.. option:: --format {table,json}

    :default: ``table``

    Select the output format. ``table`` prints a human-readable execution summary.
    ``json`` returns a structured JSON response.

.. option:: -f, --force

    Force the experiment to launch even if there is an existing experiment. This essentially clears the testbed by running ``firewheel restart``. (optional)

.. option:: -r, --restart

    Similar to :option:`-f`, but only restarts if an active experiment is detected. If an experiment is detected, runs ``firewheel restart`` before starting the experiment. (optional)

.. option:: --profile

    Output profiling info for experiment graph construction. It creates a ``firewheel_profile.prof`` file in the current working directory. (optional)

.. option:: --dry-run

    Output the ModelComponent sequence that would be evaluated, but don't actually evaluate the components. (optional)

.. option:: -ni, --no-install

    Continue regardless of if Model Components within the experiment have been "installed" (i.e., the ``INSTALL`` file executed). Defaults to None. (optional)

Examples
++++++++
``firewheel experiment acme.run minimega.launch``

``firewheel experiment tests.vm_gen:3 minimega.launch``

``firewheel experiment tests.vm_gen:size=3 minimega.launch``

``firewheel experiment -r tests.vm_gen:size=3 tests.connect_all tests.ping_all minimega.launch``

``firewheel experiment --format json --no-install tests.router_tree:3 minimega.launch``


.. _helper_load:

load
----

.. program:: load

Load a previously saved FIREWHEEL experiment from either a saved experiment
directory, a supported tar archive, or a saved experiment name. This Helper can
also list or delete saved experiments in the minimega saved files directory. In most cases,
users will point this Helper at content that was previously created by
:ref:`helper_save`, either by providing the full path to the saved experiment
directory or archive, or by providing the saved experiment name directly.

If only an experiment name is provided, this Helper assumes the backup is in the
minimega saved files directory and resolves the source from there before
continuing with normal validation and restore processing.

This Helper validates the backup layout and metadata, ensures that no experiment
is currently running, restores saved VM files, restores VM configuration state
and schedules, restores optional cache content when present, launches the saved
VMs, rebuilds and relaunches VM Resource handlers when needed, and restores
experiment time metadata.

No FIREWHEEL experiment may already be running when this Helper is invoked. In
most cases, users should reset the environment with
:ref:`firewheel restart<helper_restart>` before attempting a restore.

If restore destinations already exist and are identical to the backup content,
they are reused automatically. If they differ, the Helper requires the
:option:`load --force` option before overwriting them. In other words,
:option:`load --force` is only required for differing existing content; it is
not required when the existing content is already identical to the backup.

By default, backups restored with this Helper are automatically resumed so that
the experiment continues running immediately after restore completes. If you want
to inspect the restored environment before allowing schedules to continue, use
:option:`load --paused` to restore the experiment in a paused state. In that
case, VM execution remains paused and VM Resource handlers remain at a break
until users manually resume the experiment with
:ref:`firewheel vm resume --all<helper_vm_resume>`.

The :option:`load --dry-run` option is recommended when restoring an older
backup, restoring into a partially populated environment, or restoring onto a
different system than the one that created the backup. A dry run validates the
backup layout and restore targets without making changes.

If a restore fails after modifying part of the system, the restore may be only
partially applied. In that case, the recommended recovery is to run
:ref:`firewheel restart hard<helper_restart>` and then retry the restore.

A typical backup accepted by this Helper looks similar to:

.. code-block:: text

    <saved experiment directory>/
    ├── manifest.json
    ├── vm_mapping.json
    ├── experiment_time.json
    ├── schedules/
    ├── launch_cmds.mm
    ├── launch.mm
    ├── <vm_1>.hdd
    ├── <vm_1>.state
    ├── imagestore_cache/
    └── vm_resource_cache/

This same content may also be provided as a supported tar archive (i.e.
``.tar``, ``.tar.gz``, ``.tgz``).

Backups may optionally include ``imagestore_cache`` and
``vm_resource_cache`` directories. These are only restored when present in the
backup. Their absence is normal for backups that were created without
:option:`save --complete`.

Save/load portability depends on the deployment topology in which the backup is
created and restored. Restoring a backup from one single-node deployment to a
different single-node deployment has been tested and verified. Other restore
paths, including cluster-related restores, should currently be treated as not
yet supported.

**Usage:**  ``firewheel load [-h] [--dry-run] [--force] [-p] [--list] [--delete NAME] [source]``

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show a help message and exit.

.. option:: --dry-run

    Validate the backup and restore targets without making any changes.

.. option:: --force

    Overwrite existing restore destinations only when their contents differ from
    the backup.

.. option:: -p, --paused

    Restore the experiment in a paused state rather than automatically resuming
    it. This is useful when you want to inspect the restored environment before
    allowing schedules to continue.

.. option:: --list

    List saved experiments in the minimega saved files directory and exit.

.. option:: --delete NAME

    Delete a saved experiment from the minimega saved files directory and exit.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: source

    Path to the backup directory or supported archive file to restore, or the
    name of a saved experiment in the minimega saved files directory. This
    argument is not required when :option:`load --list` or
    :option:`load --delete` is used.

    Supported archive types are:

    * ``.tar``
    * ``.tar.gz``
    * ``.tgz``

Examples
++++++++

``firewheel load router_tree_saved_state``

``firewheel load my_experiment_backup``

``firewheel load my_experiment_backup.tar``

``firewheel load router_tree_saved_state --dry-run``

``firewheel load my_experiment_backup --force``

``firewheel load my_experiment_backup.tgz --paused``

``firewheel load --list``

``firewheel load --delete router_tree_saved_state``


.. _helper_mc_dep_graph:

mc dep_graph
------------

.. program:: mc dep_graph


Print out a Graphviz dependency graph between all model components in currently installed repositories.

Arguments
+++++++++

All arguments are optional.

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show a help message and exit

.. option:: -o

    Output file name to print to. Print to ``stdout`` if not provided.


Example
+++++++

``firewheel mc dep_graph``

``firewheel mc dep_graph -o /tmp/test.txt``



.. _helper_mc_generate:

mc generate
-----------

.. program:: mc generate

This Helper is used to generate a new model component.
It can be used in "interactive" mode or via CLI arguments.
Ultimately, it calls :mod:`firewheel.control.utils.new_model_component`.

**Usage:** ``firewheel mc generate [-h] --name NAME --location LOCATION [--attribute_depends ATTRIBUTE_DEPENDS [ATTRIBUTE_DEPENDS ...]] [--attribute_provides ATTRIBUTE_PROVIDES [ATTRIBUTE_PROVIDES ...]] [--attribute_precedes ATTRIBUTE_PRECEDES [ATTRIBUTE_PRECEDES ...]] [--model_component_depends MODEL_COMPONENT_DEPENDS [MODEL_COMPONENT_DEPENDS ...]] [--model_component_precedes MODEL_COMPONENT_PRECEDES [MODEL_COMPONENT_PRECEDES ...]] [--plugin PLUGIN] [--model_component_objects MODEL_COMPONENT_OBJECTS] [--plugin_class PLUGIN_CLASS] [--vm_resource VM_RESOURCES [VM_RESOURCES ...]] [--image IMAGE] [--arch ARCH] [--non-interactive] [--template_dir TEMPLATE_DIR] [--no_templates]``


Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

**MANIFEST-related Arguments:**

.. option:: --name <NAME>

    The Model Component name.

.. option:: --attribute_depends <ATTRIBUTE_DEPENDS [ATTRIBUTE_DEPENDS ...]>

    Graph Attribute(s) depended on by the new Model Component as space-separated-strings.

.. option:: --attribute_provides <ATTRIBUTE_PROVIDES [ATTRIBUTE_PROVIDES ...]>

    Graph Attribute(s) provided by the new Model Component as space-separated-strings.

.. option:: --attribute_precedes <ATTRIBUTE_PRECEDES [ATTRIBUTE_PRECEDES ...]>

    Graph Attribute(s) preceded by the new Model Component as space-separated-strings.

.. option:: --model_component_depends <MC_DEPENDS [MC_DEPENDS ...]>

    Model Component names required by the new MC. These should be space-separated-strings.

.. option:: --model_component_precedes <MC_PRECEDES [MC_PRECEDES ...]>

    Model Component names that will be preceded by the new MC. These should be space-separated-strings.

.. option:: --plugin <PLUGIN>

    File name for a Plugin. If this is needed, we recommend using ``plugin.py``.

.. option:: --model_component_objects <MODEL_COMPONENT_OBJECTS>

    File name for Model Component Objects file. If this is needed, we recommend using ``model_component_objects.py``.

.. option:: --location <LOCATION>

    Location for the new Model Component (i.e Where should the newly generated MC files go?).
    Include the directory of the MC itself. That is, if you would like the new MC to be placed in ``/opt/firewheel/model_components/`` your location should be ``/opt/firewheel/model_components/<MC dir name>``.

.. option:: --plugin_class <PLUGIN_CLASS>

    Name for the new Plugin class.

.. option:: --vm_resource <VM_RESOURCES [VM_RESOURCES ...]>

    File(s) to be used as VM Resources as space-separated-strings.

.. option:: --image <IMAGE>

    Specify a file to be used as a VM disk.

.. option:: --arch <ARCH>

    Specify the architecture of the supplied image (x86_64, x86, etc). Defaults to ``x86_64`` if an image is provided but the ``--arch`` option is not.

**Configuration-related Arguments:**

.. option:: --non-interactive

    Require minimum parameters as arguments and do not prompt for any values

.. option:: --no_templates

    Do not generate files from templates. Only generate a MANIFEST file.

.. option:: --template_dir <TEMPLATE_DIR>

    Override the configured templates directory.


.. _helper_mc_list:

mc list
-------

.. program:: mc list


List information about the currently installed model components.
Model components can be grouped by repository (default), or any of the
``provides``, ``depends``, ``precedes``, ``model_component_depends``, or
``model_component_precedes`` fields in the model component's manifest.

Filters can be used to reduce the Model Components that are shown. Filters are
independent and are greedily matching. If multiple filters are used then anything
that matches **all** filters will be displayed. Filters attempt substring matching,
so ensure that you provide enough of a substring to narrow down the displayed results.

This Helper supports both human-readable text output and machine-readable JSON output.

Arguments
+++++++++

All arguments are optional.

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show a help message and exit.

.. option:: --format {text,json}

    :default: ``text``

    Select the output format. ``text`` prints a grouped human-readable listing.
    ``json`` returns a structured JSON response.

.. option:: --paths, -p

    Print additional path information.

.. option:: -g <group>, --group <group>

    :default: ``repository``

    Group model components by one of:
    ``repository``, ``provides``, ``depends``, ``precedes``,
    ``model_component_depends``, or ``model_component_precedes``.

.. option:: -k <FIELDS [FIELDS ...]>

    Space separated list of additional MANIFEST fields to display for each found MC,
    in the form field[=filter] where filter is an optional substring of the results
    being filtered on.

    Example fields are shown in the following table, but any manifest fields
    should be valid.

    .. tabularcolumns:: |\Y{.32}|\Y{.68}|

    ============================   ==================================================================================================================================
    Filter fields                  Description
    ============================   ==================================================================================================================================
    ``name``                       The name of the MC.
    ``provides``                   The attributes provided by the MC.
    ``depends``                    The attributes depended on by the MC.
    ``precedes``                   The attributes preceded by the MC.
    ``attributes``                 The dictionary of both provides and depends. Filters provided return true if found in either provides or depends.
    ``model_component_depends``    The model components depended on by the MC.
    ``model_component_precedes``   The model components preceded by the MC.
    ``vm_resources``               The VM Resources provided by the MC. This will not auto-expand any wildcards (e.g. ``vm_resources/**``).
    ============================   ==================================================================================================================================

Examples
++++++++
``firewheel mc list``

``firewheel mc list -p``

``firewheel mc list -k provides=topology``

``firewheel mc list -p -g provides -k name=ubuntu``

``firewheel mc list -k vm_resources``

``firewheel mc list --format json -g repository -k provides=topology``


.. _helper_mm_clean_bridge:

mm clean_bridge
---------------

.. program:: mm clean_bridge


In the rare case that when minimega is shut down it does not clean up all of its Open vSwitch interfaces, these interfaces should then be removed.
This Helper will enable a user to manually remove **all** interfaces created by minimega and restore the ``control_bridge`` to the original state (prior the experiment running).
When run, this Helper identifies the ``control_bridge``, finds all ports which start with the phrase ``mega_tap``, and then removes them via both the ``ovs-vsctl`` and ``ip link`` commands.

.. seealso::

    For more information on the ``control_bridge`` see :ref:`config-minimega`.

.. warning::

    Do not run this Helper while your experiment is running!
    It will have unintended consequences!

Arguments
+++++++++

This Helper takes no arguments.

Example
+++++++

``firewheel mm clean_bridge``


.. _helper_mm_clear_cache:

mm clear_cache
--------------

.. program:: mm clear_cache

This will delete all files in the requested :class:`FileStore <firewheel.lib.minimega.file_store.FileStore>`.

**Usage:**  ``firewheel mm clear_caches <caches>``

Arguments
+++++++++

A user must either provide a list of caches (one of ``images``, ``schedules``, ``vm_resources``) or the :option:`mm clear_cache --all` parameter.

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --all

    Clear all caches, including ``images``, ``schedules``, and ``vm_resources``

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <caches>

    The name(s) of the caches to clear (i.e. ``images``, ``schedules``, and/or ``vm_resources``).

Example
+++++++

``firewheel mm clear_cache images``

``firewheel mm clear_cache images schedules``

``firewheel mm clear_cache --all``



.. _helper_mm_flush_locks:

mm flush_locks
--------------

.. program:: mm flush_locks

This will delete all lock directories and optionally the associated cache_files in the requested :class:`FileStore <firewheel.lib.minimega.file_store.FileStore>`.

**Usage:**  ``firewheel mm flush_locks <caches>``

Arguments
+++++++++

A user must either provide a list of caches (one of ``images``, ``schedules``, ``vm_resources``) or the :option:`mm flush_locks --all` parameter.

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --all

    Clear lock files for all caches, including ``images``, ``schedules``, and ``vm_resources``.

.. option:: --clear

    Clear cache files associated with found lock files.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <caches>

    The name(s) of the caches to check (i.e. ``images``, ``schedules``, and/or ``vm_resources``).

Example
+++++++

``firewheel mm flush_locks images``

``firewheel mm flush_locks --clear images schedules``

``firewheel mm flush_locks --all``


.. _helper_mm_make_bridge:

mm make_bridge
--------------

.. program:: mm make_bridge


If the experiment interface is the loopback interface (single node installation),
the cluster is configured to use GRE tunnels, or the `mega_bridge` interface
already exists, this Helper does nothing.

Otherwise, the following steps occur:

1. An Open vSwitch bridge is created for the `mega_bridge`
2. A port is added between the `mega_bridge` and the experiment interface
3. The experiment interface has its IP flushed.
4. The previous experiment interface IP address is added to the `mega_bridge`.


.. _helper_mm_mesh:

mm mesh
-------

.. program:: mm mesh

Attempts to run mesh dial from the head node to all compute nodes.
This command blocks until the expected degree of the cluster matches
what is reported by minimega on the head node.
Takes one optional argument, when equal to `quiet`, limits debug output.

**Usage:**  ``firewheel mm mesh [quiet]``

Arguments
+++++++++

All arguments are optional.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: quiet

    Do not print debug information.

Example
+++++++

``firewheel mm mesh``

``firewheel mm mesh quiet``


.. _helper_mm_show_caches:

mm show_caches
--------------

.. program:: mm show_caches

List the image and vm_resource cache directories found in the
:class:`FileStore <firewheel.lib.minimega.file_store.FileStore>`. This enables
users to identify whether a file was correctly cached.

This Helper supports both human-readable table output and machine-readable
JSON output.

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --format {text,json}

    :default: ``text``

    Select the output format. ``text`` displays human-readable cache tables with
    file sizes rendered in a human-friendly format. ``json`` returns a structured
    JSON response with raw byte counts.

Examples
++++++++

``firewheel mm show_caches``

``firewheel mm show_caches --format json``


.. _helper_pull_file:

pull file
---------

.. program:: pull file

Pull a file or directory from a VM using the VM resource handler. This does not require that
the VM is running an SSH server. Also, unlike :ref:`helper_scp`, there is no need
to use the :ref:`control_network_mc` model component since the VM resource handler has access to
the VM through a serial port.

All files get placed at the location specified on the command line.

.. note::

    When pulling from a Windows VM, if the requested path does not include an
    explicit drive letter, FIREWHEEL assumes the path is on the ``C:`` drive.

This Helper supports both human-readable text output and machine-readable
JSON output.

**Usage:**  ``firewheel pull file [-h] [--format {text,json}] [--attempts ATTEMPTS] <filename> <vm hostname> <destination>``

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --format {text,json}

    :default: ``text``

    Select the output format. ``text`` prints a human-readable summary and shows
    progress while waiting for the transferred file to become available.
    ``json`` returns a structured JSON response.

.. option:: --attempts

    :default: 24

    Number of 5 second attempts to try before giving up.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <filename>

    The name of the file or directory on the VM to extract.

.. option:: <vm hostname>

    The hostname of the VM within the experiment from which to pull the files.

.. option:: <destination>

    Local destination path for the files that were extracted from the VM.

Example
+++++++

``firewheel pull file /tmp/test.txt host.root.net /tmp/myfile.txt``

``firewheel pull file /tmp/test host.root.net /tmp/mydir``

``firewheel pull file --format json /tmp/test.txt host.root.net /tmp/myfile.txt``


.. _helper_push_file:

push file
---------

.. program:: push file

Push a file to a VM using the VM resource handler. This does not require that
the VM is running an SSH server. Also, unlike :ref:`helper_scp`, there is no need
to use the :ref:`control_network_mc` model component since the VM resource handler has access to
the VM through a serial port.

All files get placed at the location specified on the command line.

.. note::

    The destination **MUST** be the full path (including the filename), not simply a destination directory.

.. warning::

    Any shell expansions (e.g. ``~``) used in the ``destination`` path are resolved **BEFORE** the file is pushed to the VM.

This Helper supports both human-readable text output and machine-readable
JSON output.

**Usage:**  ``firewheel push file [-h] [--format {text,json}] <filename> <vm hostname> <destination>``

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show this help message and exit.

.. option:: --format {text,json}

    :default: ``text``

    Select the output format. ``text`` prints a human-readable scheduling summary.
    ``json`` returns a structured JSON response.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <filename>

    The name of the file to push to the VM.

.. option:: <vm hostname>

    The hostname of the VM to push the file to.

.. option:: <destination>

    The full path (including the filename) of the destination location on the VM for the file.

Example
+++++++

``firewheel push file /tmp/test.txt host.root.net /tmp/myfile.txt``

``firewheel push file /tmp/test.txt host.windows.net '/Users/User/Downloads/myfile.txt'``

``firewheel push file --format json /tmp/test.txt host.root.net /tmp/myfile.txt``


.. _helper_repository_install:

repository install
------------------

.. program:: repository install

Install a new repository of Model Components.
The repository should be an existing directory on the filesystem.
The path may be specified absolute or relative.
If the path does not exist, an error message is printed.

Some Model Components may provide additional installation details which can be executed to perform other setup steps (e.g., installing an extra Python package or downloading an external VM resource).
This takes the form of either an ``INSTALL`` directory with a ``vars.yml`` and a ``tasks.yml`` that are Ansible tasks which can be executed.
Alternatively, it can be a single ``INSTALL`` script that can be can be any executable file type as defined by a `shebang <https://en.wikipedia.org/wiki/Shebang_(Unix)>`_ line.

.. warning::

    The execution of Model Component ``INSTALL`` scripts can be a **DANGEROUS** operation.
    Please ensure that you **fully trust** the repository developer prior to executing these scripts.

.. seealso::

    See :ref:`mc_install` for more information on ``INSTALL`` scripts.

When installing a Model Component, users will have a variety of choices to select:

- ``y`` - yes, install execute this script
- ``n`` - no, do not execute this script
- ``v`` - view, see the script text
- ``vc`` - view color, see the script text with color support, must use a system pager which supports this behavior (e.g. ``PAGER='less -R'``)
- ``q`` - quit, exit immediately


Arguments
+++++++++

.. option:: path

    The path to the repository to install. If not provided, will assume that the user desires to run the installation scripts for all existing repositories (assuming the ``-s`` flag is also used).

.. option::  -s, --script

    Run any Model Component-specific installation scripts. The install script should be in the Model Components top-level directory in a file called ``INSTALL``.

.. option::  -i, --insecure

    Automatically run all Model Component INSTALL scripts. Must be run with the :option:`repository install -s` option to take effect.
    In this mode the INSTALL output is not shown on the terminal; it is saved to a log file for each Model Component, and the end of the log for any failed Model Component is shown in the final summary.

.. option::  -f, --fail-fast

    Stop at the first Model Component INSTALL that fails, rather than continuing with the remaining Model Components.
    Must be run with the :option:`repository install -s` option to take effect.

.. option:: -h, --help

    Show a help message and exit.


Examples
++++++++

``firewheel repository install <directory>``

``firewheel repository install --script <directory>``

``firewheel repository install --script --insecure --fail-fast``

When INSTALL scripts are run, a summary is printed at the end listing every Model Component that has an INSTALL, its outcome, and the path of the log containing its output.
The command exits with a non-zero code if any INSTALL failed.


.. _helper_repository_list:

repository list
---------------

.. program:: repository list

Show all installed Model Component repositories.

This Helper supports both human-readable text output and machine-readable
JSON output.

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --format {text,json}

    :default: ``text``

    Select the output format. ``text`` prints repository paths in a simple list.
    ``json`` returns a structured JSON response.

Example
+++++++

``firewheel repository list``

``firewheel repository list --format json``


.. _helper_repository_uninstall:

repository uninstall
--------------------

.. program:: repository uninstall

Uninstall a repository of model components. The repository should be an
existing directory on the filesystem. The path may be specified absolute or
relative.

.. warning::

    This does **NOT** uninstall any actions performed by Model Component ``INSTALL`` scripts.

Example
+++++++
``firewheel repository uninstall <directory>``

.. _helper_restart_experiment:

restart experiment
------------------

.. program:: restart experiment

Cleans up all of the virtual machines and virtual networks started by
FIREWHEEL and ensures it is ready for another run.

.. _helper_restart_hard:

restart hard
------------

.. program:: restart hard

Executes the `stop hard` and `start` Helpers in order to restart the FIREWHEEL system.
This will tear down all services, virtual machines, and networking independent
of whether FIREWHEEL restart them or not. Use this if a bug in FIREWHEEL is
preventing a regular restart from working.

Example
+++++++

``firewheel restart hard``


.. _helper_restart:

restart
-------

.. program:: restart

Cleans up all of the virtual machines and virtual networks started by
FIREWHEEL and ensures it is ready for another run. This is the same
as running ``firewheel restart experiment``

Example
+++++++

``firewheel restart``


.. _helper_save:

save
----

.. program:: save

Save the current state of a running FIREWHEEL experiment into a backup
directory. This Helper can also list or delete saved experiments in the minimega saved
files directory.
This Helper captures the current minimega namespace state, VM mapping,
experiment time metadata, schedule files, optional cache content, and VM
Resource handler launch information needed to restore the experiment later. The
saved experiment directory is written into the minimega files directory and can
optionally also be archived into a single ``.tar`` file written into the
**present working directory**.

During save, FIREWHEEL waits for all minimega hosts to complete the namespace
save operation before continuing. The saved schedule files are also modified so
that completed entries are removed and a break is prepended. This ensures that a
restored experiment can later be resumed in a controlled manner.

When the save completes, the current experiment is paused. This is expected
behavior and is part of the normal save workflow. At that point, users can
either:

* resume the current experiment with
  :ref:`firewheel vm resume --all<helper_vm_resume>` to continue working from
  that saved checkpoint, or
* reset the testbed with :ref:`firewheel restart<helper_restart>` and later
  restore the saved backup with :ref:`helper_load`.

The experiment name must be unique for the current node or cluster. If a saved
experiment with the requested name already exists in the minimega saved files
directory, the save operation is expected to fail.

A typical saved experiment directory looks similar to:

.. code-block:: text

    <minimega files `saved` directory>/
    └── <experiment_name>/
        ├── manifest.json
        ├── vm_mapping.json
        ├── experiment_time.json
        ├── schedules/
        ├── launch_cmds.mm
        ├── launch.mm
        ├── <vm_1>.hdd
        ├── <vm_1>.state
        ├── imagestore_cache/
        └── vm_resource_cache/

Not all files or directories are present in every backup. For example,
``launch_cmds.mm`` is only included when VM Resource handler launch information
exists, and ``imagestore_cache`` / ``vm_resource_cache`` are only included when
:option:`save --complete` is used.

If :option:`save --archive` is used, the Helper creates an uncompressed
``.tar`` archive in the present working directory. Although
:ref:`helper_load` accepts ``.tar``, ``.tar.gz``, and ``.tgz`` files,
:ref:`helper_save` currently creates only an uncompressed tarball. For large
experiments, users who want a compressed archive for transfer or storage should
generally compress that tarball afterward using external tools. Highly parallel
compression tools such as ``pigz`` are often a good choice for large backups.

For example, after running :option:`save --archive`, you can compress the
tarball using all available CPU cores while keeping the original file with:

.. code-block:: bash

    $ pigz -k -p "$(nproc)" <experiment_name>_backup.tar

Save/load portability depends on the deployment topology in which the backup is
created and restored. Restoring a backup from one single-node deployment to a
different single-node deployment has been tested and verified. Other restore
paths, including cluster-related restores, should currently be treated as not
yet supported.

**Usage:**  ``firewheel save [-h] [-n NAME] [-c] [-a] [--list] [--delete NAME]``

Arguments
+++++++++

All arguments are optional.

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show a help message and exit.

.. option:: -n, --name <NAME>

    Name of the experiment to save. If not provided, a timestamped default name is
    generated in the form ``firewheel_experiment_<UTC timestamp>``.

.. option:: -c, --complete

    Save all files from the experiment, including cached images and VM Resource
    cache content.

.. option:: -a, --archive

    Archive the saved experiment directory as a single ``.tar`` file in addition to
    leaving the backup directory on disk.

.. option:: --list

    List saved experiments in the minimega saved files directory and exit.

.. option:: --delete NAME

    Delete a saved experiment from the minimega saved files directory and exit.

Examples
++++++++

``firewheel save``

``firewheel save --name my_experiment``

``firewheel save --complete``

``firewheel save --name my_experiment --complete --archive``

``firewheel save --list``

``firewheel save --delete my_experiment``

.. _helper_scp:

scp
---

.. program:: scp


SCP files to or from a VM that is currently running in the FIREWHEEL
environment. All SCP options can be used.

.. warning::
    To use this, the following requirements MUST be met:
        * The VM must be running an SSH server.
        * The experiment must be run with the :ref:`control_network_mc` model component. For example: ``firewheel experiment tests.vm_gen:2 control_network minimega.launch``.
        * This Helper *MUST* be run from the cluster head node.

    If any of these conditions are not or cannot be met, use the
    :ref:`helper_pull_file` Helper (i.e. ``firewheel file pull``) instead.

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <SCP command>

    The remaining standard SCP options, which includes the the hostname of the VM to SCP to or from. An optional username can be specified before the hostname as well. (i.e. ubuntu@vm.net)

Example
+++++++

``firewheel scp ubuntu@host.root.net:/tmp/test.txt /tmp/myfile.txt``

``firewheel scp -r ubuntu@host.root.net:/tmp/test /tmp/mydir``

``firewheel scp /tmp/test.txt ubuntu@host.root.net:/tmp/test.txt``


.. _helper_ssh:

ssh
---

.. program:: ssh


SSH to VM that is currently running in the FIREWHEEL environment.
This command supports running commands directly from a call to SSH.

.. warning::

    To use this, the following requirements MUST be met:
        * The VM must be running an SSH server.
        * The experiment must be run with the :ref:`control_network_mc` model component. For example: ``firewheel experiment tests.vm_gen:2 control_network minimega.launch``.
        * This Helper *MUST* be run from the cluster head node.

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <SSH options>

    The remaining standard SSH options, which includes the the hostname of the VM to SSH to. An optional username can be specified before the hostname as well. (i.e. ubuntu@vm.net).

Example
+++++++

``firewheel ssh ubuntu@host.root.net``

``firewheel ssh vyos@bgp.root.net``

``firewheel ssh ubuntu@vm.net touch /tmp/test``


.. _helper_start:

start
-----

.. program:: start

Start the FIREWHEEL services (grpc and discovery) and set up the minimega environment.

.. _helper_status:

status
------

.. program:: status

Report whether the FIREWHEEL testbed is ready for use or appears to be occupied
by an existing experiment or existing minimega VMs.

This Helper supports both human-readable text output and machine-readable
JSON output.

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --format {text,json}

    :default: ``text``

    Select the output format. ``text`` prints a human-readable status message.
    ``json`` returns a structured JSON response.

Example
+++++++

``firewheel status``

``firewheel status --format json``


.. _helper_stop_hard:

stop hard
---------

.. program:: stop hard

Aggressively clean up FIREWHEEL after an experiment. This will:
 * Destroy all running VMs (regardless of whether FIREWHEEL/minimega created them).
 * Restart all FIREWHEEL/minimega services
 * Recreate minimega's mesh
 * Kill all ``vm_resource_handler`` processes
 * Set permissions on the ``mm_base`` directory (typically ``/tmp/minimega``)
 * Remove all logs

It is important to note that this will destroy all virtual machines
found on the system and likely any networking that is not "standard".
Only use this if you want to clear the system independent of what
FIREWHEEL's state thinks it is.

It is almost always better to use :ref:`helper_stop` instead.

Example
+++++++

``firewheel stop hard``

.. _helper_stop:

stop
----

.. program:: stop

This will request all FIREWHEEL services to stop and kill all
``vm_resource_handler`` processes.

This will not aggressively tear down everything. Use ``firewheel stop hard``
for that.

Example
+++++++

``firewheel stop``

.. _helper_test_all:

test all
--------

.. program:: test all

Executes all of the Helpers in the test folder including:
 * ``test unit``
 * ``test functional all``

Example
+++++++

``firewheel test all``


.. _helper_test_functional:

test functional
---------------

.. program:: test functional

Run functional (i.e. end-to-end) test cases based on the input suite (`minimal`, `basic`, `windows`, or `all`). It is
important to note that ``suite=all`` does *NOT* include windows test cases. In order
to run ``suite=windows`` users must have the `windows` model component repository installed and all
images downloaded.

**Usage:** ``firewheel test functional [-h] [suite]``

Arguments
+++++++++

All arguments are optional.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^
.. option:: <suite>

    :default: basic

    Which test suite should be run. This is one of (``all``, ``minimal``, ``windows``, ``basic``).

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

Example
+++++++

``firewheel test functional``

``firewheel test functional all``


.. _helper_test:

test
----

.. program:: test

Executes all of the Helpers in the test folder including:
 * ``test unit``
 * ``test functional minimal``

This Helper is extremely valuable to test if a FIREWHEEL install is successful.

Example
+++++++

``firewheel test``


.. _helper_test_unit:

test unit
---------

.. program:: test unit

Run all available unit test cases using :py:mod:`pytest`. Any extra arguments
given to the helper will be passed to the :py:mod:`pytest` runner.

Example
+++++++

``firewheel test unit``


.. _helper_time:

time
----

.. program:: time

Get the time (in UTC) of when the experiment will start
(i.e. when experiment positive time will start). To get the
time in UTC on your control/compute nodes (to compare) you can
use the command ``date --utc``.

If the experiment has started, the number of seconds since the experiment
started is also printed.

This Helper supports both human-readable text output and machine-readable
JSON output.

Arguments
+++++++++
All arguments are optional.

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --format {text,json}

    :default: ``text``

    Select the output format. ``text`` prints a human-readable summary.
    ``json`` returns a structured JSON response.

.. option:: --json

    Backward-compatible alias for ``--format json``.

Example
+++++++

``firewheel time``

``firewheel time --format json``


.. _helper_tmux_cluster:

tmux cluster
------------

.. program:: tmux cluster

Uses the compute lists to build tmux for the cluster. To join this tmux session
use the command: ``tmux -S /tmp/cluster attach``.

Example
+++++++

``firewheel tmux cluster``

``tmux -S /tmp/cluster attach``


.. _helper_tshoot_check_nics:

tshoot check_nics
-----------------

.. program:: tshoot check_nics


Check to see if the physical host control bridge is in a sane state. This includes
ensuring that the control bridge is up (but doesn't necessarily have an IP address).

Example
+++++++

``firewheel tshoot network check_nics``


.. _helper_tshoot_diskspace:

tshoot diskspace
----------------

.. program:: tshoot diskspace

Troubleshoot possible issues with disk space. This Helper will inform
a user if the disks are too full to run an experiment.

.. _helper_tshoot:

tshoot
------

.. program:: tshoot

This Helper troubleshoots various issues that can arise with FIREWHEEL
deployments. This will execute ALL troubleshooting Helpers to assist in
identifying potential problems. This Helper is also useful to run after an
installation is complete.

Example
+++++++

``firewheel tshoot``

.. _helper_tshoot_mtu:

tshoot mtu
----------

.. program:: tshoot mtu

This Helper finds possible problems with MTU sizes. FIREWHEEL and minimega
strongly recommend that Jumbo Frames are turned on. This feature enables packets
with large MTUs (such as those needing to use GRE tunnels) to traverse the network.
Therefore, we use this Helper to verify that Jumbo Frames (9000 MTU) are turned on.

Example
+++++++

``firewheel tshoot network mtu``

.. _helper_vm_builder:

vm builder
----------

.. program:: vm builder

This Helper enables users to launch/modify a single VM based on a passed in image file using minimega.
It is largely useful for preparing images for use with FIREWHEEL and as a testing ground for developing VM resources using the exact OS.

This helper relies on `libvirt <https://libvirt.org/>`__ to provide automated networking to VMs, therefore, this is installed if it is not already.

.. warning::

    Currently, the automated installation of `libvirt <https://libvirt.org/>`__ only works on Debian-based systems (e.g. Ubuntu).

If users would like to use `libvirt <https://libvirt.org/>`__ networking, via the ``-n`` flag, than that interface is automatically bridged to the host system.
Within the VM, users will likely have to run ``sudo dhclient`` to ensure that their interfaces receive an IP address.
However, after this point, the VM should have network access.

.. note::

    Users with corporate security features (e.g. proxies, firewalls, etc.) may need to manually configure the VM services to access the network.


Ultimately, it calls :mod:`firewheel.control.utils.vm_builder` and if desired, users can call that script manually.

**Usage:** ``firewheel vm builder [-h] (--modify | --launch) [-n] [-m MEMORY] [-c VCPUS] [-d CDROM] image``

Arguments
+++++++++

Users must provide a KVM-compatible image file and either ``--modify`` or ``--launch``.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: image

    VM image file to work with. Must be KVM-compatible.

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show a help message and exit.

.. option:: --modify

    Launch a VM image and save the changes.

.. option:: --launch

    Launch a VM image, discarding the changes on shutdown.

.. option:: -n, --network

    Include a network interface when launching the VM.

.. option:: -m, --memory

    :default: 2048

    Memory allotted to the VM [MB].

.. option:: -c, --vcpus

    :default: 1

    Number of VCPUs allotted to the VM.

.. option:: -d, --cdrom

    Include a CD-ROM ISO image when launching a VM. May be specified multiple times.

Example
+++++++

.. code-block:: bash

    # Modify an image and provide 4096MB of memory
    firewheel vm builder --modify -n -m 4096 /path/to/image.qcow2``

.. code-block:: bash

    # Launch (i.e. don't persist changes) an image with more VCPUs
    firewheel vm builder --launch -n -c 4 /path/to/image.qcow2``

.. code-block:: bash

    # Modify an image and pass in a CD
    firewheel vm builder --modify -n --cdrom /path/to/cd.iso /path/to/image.qcow2``


.. _helper_vm_list:

vm list
-------

.. program:: vm list


List running state information about the currently deployed virtual machines.
Filters can be used to reduce the VMs that are shown. Filters result in the union
of all filters. If multiple filters are used then anything that matches **all**
of filters will be displayed. Filters will attempt substring matching so ensure that
you provide enough of a substring to the filter to narrow down the displayed results.

This Helper supports human-readable table output, CSV output, and machine-readable
JSON output.

Arguments
+++++++++

All arguments are optional.

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --format {table,json,csv}

    :default: ``table``

    Select the output format. ``table`` prints a human-readable table.
    ``csv`` prints CSV-formatted output. ``json`` returns a structured JSON response.

.. option:: --csv

    Backward-compatible alias for ``--format csv``.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <field[=filter]>

    A field to display for each found VM, in the form field[=filter] where filter is a substring of the results being filtered on. Available fields are in the following table.

    .. tabularcolumns:: |\Y{.15}|\Y{.85}|

    =============  ==================================================================================================================================
    Filter fields  Description
    =============  ==================================================================================================================================
    ``uuid``       Unique number for each VM instance
    ``name``       The name of the VM
    ``state``      State of VM QEMU process and vm_resource run status
    ``image``      Full name of the base image of the VM
    ``hostname``   The hostname of the FIREWHEEL host currently running the VM
    ``vnc``        The VNC port used to connect to the VM
    ``time``       If VM is configuring, this displays the time of the vm_resource currently running within a VM. If VM has not started configuring, this displays N/A. If VM is configured, this displays 0, unless an experiment start time has been determined, in which case all VMs return :)
    ``ip``         The VMs :ref:`control_network_mc` IP address, if the experiment included the :ref:`control_network_mc` MC
    =============  ==================================================================================================================================

Example
+++++++

``firewheel vm list vnc hostname image``

``firewheel vm list name=host.root.net vnc hostname``

``firewheel vm list name=root image=vyos vnc hostname``

``firewheel vm list name=root --csv``

``firewheel vm list image=vyos state``

``firewheel vm list --format json image=vyos state``


.. _helper_vm_log:

vm log
------

.. program:: vm log


Retrieve a log for the given VM. This enables users to easily access log files for VMs
without intimate knowledge of where the VM resource logs are stored. Additionally, it enables
easy parsing and data analysis of logs.

By default, this Helper retrieves the standard VM resource log and writes it directly to
standard output. This makes it easy to further examine the log using common command line
tools such as ``less``, ``tail``, or ``grep``.

This Helper can retrieve either the standard VM resource log or the JSON log artifact,
and can return either raw text output or a structured JSON response.

.. note::

    The JSON log artifact is not necessarily a complete representation of the standard
    VM resource log. It is a separate log stream intended for structured log messages.

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --format {text,json}

    :default: ``text``

    Select the output format for this Helper. ``text`` writes the selected log artifact
    directly to standard output. ``json`` returns a structured JSON response.

.. option:: --log-type {text,json}

    :default: ``text``

    Select which VM log artifact to retrieve. ``text`` retrieves the standard VM resource
    log. ``json`` retrieves the JSON log artifact.

.. option:: -j, --json

    Backward-compatible alias for ``--log-type json``.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <vm>

    The name of the VM for which the log should be retrieved.

Example
+++++++

``firewheel vm log host.root.net``

``firewheel vm log --log-type json host.root.net``

``firewheel vm log --format json host.root.net``

``firewheel vm log --format json --log-type json host.root.net``

``firewheel vm log host.root.net | less``


.. _helper_vm_mix:

vm mix
------

.. program:: vm mix

Generates a view of the VM image mix for the current experiment. The output
includes the VM image, the VM power state, the VM resource state, and the
count of VMs in each grouped combination.

VMs with the same image, power state, and VM resource state are grouped
together. The total number of scheduled VMs is also reported.

This Helper supports both human-readable table output and machine-readable
JSON output.

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: --format {table,json}

    :default: ``table``

    Select the output format. ``table`` displays a live-updating human-readable
    table. ``json`` returns a one-time structured JSON snapshot.

Example
+++++++

``firewheel vm mix``

``firewheel vm mix --format json``

The table output will look similar to the below.::

    +------------------------------------------------+-------------+----------------------+-------+
    |                    VM Image                    | Power State |  VM Resource State   | Count |
    +================================================+=============+======================+=======+
    | ubuntu-16.04.4-server-amd64.qcow2              | RUNNING     | configured           | 4     |
    +------------------------------------------------+-------------+----------------------+-------+
    +------------------------------------------------+-------------+----------------------+-------+
    |                                                |             | Total Scheduled      | 4     |
    +------------------------------------------------+-------------+----------------------+-------+


.. _helper_vm_resume:

vm resume
---------

.. program:: vm resume


This helper has two primary functions: 1) to submit a :py:attr:`RESUME <firewheel.vm_resource_manager.schedule_event.ScheduleEventType.RESUME>` event to a set of VMs within an experiment, and 2) to resume the specified set of VMs which are in the `PAUSED` state.
These actions can be applied to a set of VMs or to all VMs within the experiment. This is primarily used for resuming VMs which have
created a *break* within the VM resource schedule (for more information see :ref:`vm-resource-schedule`) and for resuming an experiment after a :ref:`helper_save` event.

**Usage:**  ``firewheel vm resume [-h] (-a | vm_name [vm_name ...])``

Arguments
+++++++++

Named Arguments
^^^^^^^^^^^^^^^

.. option:: -h, --help

    Show help message and exit.

.. option:: -a, --all

    Start all paused VMs and send a :py:attr:`RESUME <firewheel.vm_resource_manager.schedule_event.ScheduleEventType.RESUME>` event to all VMs in the experiment.

Positional Arguments
^^^^^^^^^^^^^^^^^^^^

.. option:: <vm_name>

    The hostname of the VM within the experiment that should be resumed.


Example
+++++++

``firewheel vm resume host.root.net``

``firewheel vm resume host.root.net bgp.root.net``

``firewheel vm resume --all``


