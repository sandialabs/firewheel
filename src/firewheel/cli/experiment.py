"""Implementation for the ``firewheel experiment`` helper."""

import os
import sys
import json
import argparse
import cProfile
import tempfile
import traceback
import contextlib
from datetime import datetime, timezone
from collections.abc import Iterator

from rich.align import Align
from rich.console import Console

import firewheel.vm_resource_manager.api as vrm_api
from firewheel.cli.utils import RichDefaultTable, cli_output_theme
from firewheel.lib.minimega.api import minimegaAPI
from firewheel.cli.firewheel_cli import FirewheelCLI
from firewheel.control.dependency_graph import UnsatisfiableDependenciesError
from firewheel.control.model_component_spec import (
    ModelComponentSpecError,
    build_model_components,
)
from firewheel.control.model_component_manager import ModelComponentManager


class ExperimentHelperError(Exception):
    """Expected operational error for the experiment helper.

    Args:
        message (str): Human-readable error message.
        error_type (str): Stable machine-readable error type.
        phase (str): Phase in which the error occurred.
    """

    def __init__(self, message, error_type, phase):
        """Initialize the exception.

        Args:
            message (str): Human-readable error message.
            error_type (str): Stable machine-readable error type.
            phase (str): Phase in which the error occurred.
        """
        super().__init__(message)
        self.message = message
        self.error_type = error_type
        self.phase = phase


@contextlib.contextmanager
def _redirect_fd(fd, target) -> Iterator[None]:
    """Point an OS file descriptor at ``target`` and restore it afterwards.

    Args:
        fd (int): File descriptor to redirect (e.g. ``1`` for stdout).
        target (io.IOBase): File object whose descriptor ``fd`` should point to.

    Yields:
        None: Control while ``fd`` is redirected.
    """
    saved_fd = os.dup(fd)
    try:
        os.dup2(target.fileno(), fd)
        yield
    finally:
        os.dup2(saved_fd, fd)
        os.close(saved_fd)


def _open_text_stream(fd):
    """Open a line-buffered UTF-8 text stream on a duplicate of ``fd``.

    Args:
        fd (int): File descriptor to duplicate.

    Returns:
        io.TextIOWrapper: A text stream that owns the duplicated descriptor.
    """
    dup_fd = os.dup(fd)
    try:
        return os.fdopen(dup_fd, "w", encoding="utf-8", buffering=1)
    except BaseException:
        os.close(dup_fd)
        raise


def _close_quietly(stream):
    """Flush and close ``stream``, ignoring errors from already-broken streams.

    Args:
        stream (io.IOBase): The stream to close.
    """
    with contextlib.suppress(OSError, ValueError):
        stream.close()


def _read_capture(tmp_file):
    """Read everything written to a capture file.

    Args:
        tmp_file (io.BufferedRandom): The binary temporary capture file.

    Returns:
        str: The captured text (undecodable bytes are replaced), or an empty
        string if the file cannot be read.
    """
    try:
        tmp_file.flush()
        tmp_file.seek(0)
        return tmp_file.read().decode("utf-8", errors="replace")
    except OSError:
        return ""


class OutputCapture:
    """Capture both Python-level and file-descriptor-level stdout/stderr.

    This context manager redirects:
      - Python ``sys.stdout`` / ``sys.stderr``
      - OS file descriptors 1 and 2

    into temporary files so that normal prints, Rich console output, and many
    subprocess writes inherited from this process can be captured safely.

    After the context exits, the original stdout/stderr streams and file
    descriptors are restored, even if an exception occurs. If setup fails
    part-way through ``__enter__``, everything acquired so far is released.
    """

    def __init__(self):
        """Initialize the output capture state."""
        self.stdout = ""
        self.stderr = ""
        self._stack = None

    def __enter__(self):
        """Enter the capture context.

        Returns:
            OutputCapture: This output capture instance.
        """
        # Resources are unwound in reverse order of registration, so on exit:
        # sys.stdout/stderr are restored, the capture streams are flushed and
        # closed, fds 1/2 are restored, the captured text is read, and finally
        # the temporary files are closed.
        with contextlib.ExitStack() as stack:
            stdout_tmp = stack.enter_context(tempfile.TemporaryFile(mode="w+b"))
            stderr_tmp = stack.enter_context(tempfile.TemporaryFile(mode="w+b"))
            stack.callback(self._collect, stdout_tmp, stderr_tmp)

            stack.enter_context(_redirect_fd(1, stdout_tmp))
            stack.enter_context(_redirect_fd(2, stderr_tmp))

            capture_stdout = _open_text_stream(1)
            stack.callback(_close_quietly, capture_stdout)
            capture_stderr = _open_text_stream(2)
            stack.callback(_close_quietly, capture_stderr)

            stack.enter_context(contextlib.redirect_stdout(capture_stdout))
            stack.enter_context(contextlib.redirect_stderr(capture_stderr))

            # Setup succeeded; keep everything open until ``__exit__``.
            self._stack = stack.pop_all()
        return self

    def _collect(self, stdout_tmp, stderr_tmp):
        """Store the captured output on this instance.

        Args:
            stdout_tmp (io.BufferedRandom): Temporary file backing stdout.
            stderr_tmp (io.BufferedRandom): Temporary file backing stderr.
        """
        self.stdout = _read_capture(stdout_tmp)
        self.stderr = _read_capture(stderr_tmp)

    def __exit__(self, exc_type, exc, exc_tb):
        """Exit the capture context and restore stdout/stderr.

        Args:
            exc_type (type | None): Exception type if an exception occurred.
            exc (BaseException | None): Exception instance if an exception occurred.
            exc_tb (types.TracebackType | None): Traceback if an exception occurred.

        Returns:
            bool: Always returns ``False`` so exceptions propagate normally.
        """
        stack, self._stack = self._stack, None
        if stack is not None:
            stack.close()
        return False


def run_phase_with_capture(func, *args, **kwargs):
    """Execute a function while capturing stdout and stderr.

    Args:
        func (callable): Function to execute.
        *args: Positional arguments for ``func``.
        **kwargs: Keyword arguments for ``func``.

    Returns:
        tuple: A tuple containing:
            - result (Any): The return value of ``func``.
            - stdout_text (str): Captured stdout text.
            - stderr_text (str): Captured stderr text.
    """
    with OutputCapture() as capture:
        result = func(*args, **kwargs)
    return result, capture.stdout, capture.stderr


def get_mc_list(cli_args, install_mcs=None):
    """Get the list of model components and their arguments from the command line.

    Args:
        cli_args (list): List of command-line input model components.
        install_mcs (bool | None): Whether to install model components automatically.
            By default, this method will defer to the default defined by the model component
            object's constructor. If set to :py:data:`False`, model components will not
            be installed.

    Returns:
        list: A list of model component objects.

    Raises:
        ExperimentHelperError: If a model component argument is malformed.
    """
    try:
        return build_model_components(cli_args, install_mcs=install_mcs)
    except ModelComponentSpecError as exp:
        raise ExperimentHelperError(
            str(exp),
            "malformed_model_component_argument",
            "model_component_resolution",
        ) from exp


def create_cli_parser():
    """Create an argparse parser for the experiment helper.

    Returns:
        argparse.ArgumentParser: The configured parser.
    """
    parser = argparse.ArgumentParser(
        description="Start a FIREWHEEL experiment.",
        prog="firewheel experiment",
    )
    parser.add_argument(
        "--format",
        choices=["table", "json"],
        default="table",
        help="Output format. Defaults to table.",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        default=False,
        required=False,
        help=(
            "Output profiling information for experiment graph construction. "
            "It creates a firewheel_profile.prof file in the current working directory."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        required=False,
        help=(
            "Output the ModelComponent sequence that would be evaluated, "
            "but don't actually evaluate the components."
        ),
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        default=False,
        required=False,
        help=(
            "Force the experiment to launch even if there is an existing experiment. "
            "This essentially clears the testbed by running `firewheel restart`."
        ),
    )
    parser.add_argument(
        "-r",
        "--restart",
        action="store_true",
        default=False,
        required=False,
        help=(
            "Similar to -f or --force, but only restarts if an active experiment is detected. "
            "If an experiment is detected, runs `firewheel restart` before starting the experiment."
        ),
    )
    parser.add_argument(
        "-ni",
        "--no-install",
        action="store_false",
        default=None,
        required=False,
        help=(
            "Continue regardless of if Model Components within the experiment have been "
            "'installed' (i.e., the INSTALL file executed). Defaults to None."
        ),
    )
    parser.add_argument(
        "model_component",
        nargs="+",
        help=(
            "The model component to use in the experiment. More than one of these may be "
            "specified. If the given Model Component's Plugin requires a parameter, "
            "the value can be passed to the MC by using a colon separated list "
            "(e.g. `<model_component>:[value1]:[value2]`). Keyword parameters can be "
            "specified as well, using the traditional keyword format of `name=value`. "
            "If no name is provided, these arguments are treated as positional. "
            "No spaces are allowed when providing MC parameters."
        ),
    )

    return parser


def build_table_result(dependency_graph_time=0.0, total_time=0.0, exp_result=None):
    """Build a Rich table for experiment execution results.

    Args:
        dependency_graph_time (float): Time to generate the dependency graph.
        total_time (float): Total helper runtime.
        exp_result (list | None): Results from each MC execution.

    Returns:
        tuple: A tuple containing:
            - table (RichDefaultTable): The rendered results table.
            - exit_code (int): Exit code based on model component failures.
    """
    caption = f"Dependency graph resolution took [cyan]{dependency_graph_time:.3f}[/ cyan] seconds"

    table = RichDefaultTable(
        title="Model Components Executed",
        show_lines=False,
        show_footer=True,
        caption=caption,
    )
    table.add_column(Align("Model Component Name", "center"))
    table.add_column(
        Align("Result", "center"), justify="right", footer="[b magenta]Total Time"
    )
    table.add_column(
        Align("Timing", "center"),
        justify="right",
        footer=f"[b cyan]{total_time:.3f}[/] seconds",
    )

    exit_code = 0

    for res in exp_result:
        if res["errors"]:
            exit_code += 1
            result_str = "[red]FAILED"
        else:
            result_str = "[green]OK"
        table.add_row(
            f"[yellow]{res['model_component']}",
            result_str,
            f"[cyan]{res['time']:.3f}[/] seconds",
        )

    return table, exit_code


def render_table(console, dependency_graph_time=0.0, total_time=0.0, exp_result=None):
    """Print table output for human-readable mode.

    Args:
        console (rich.console.Console): Console for rendering.
        dependency_graph_time (float): Dependency graph resolution time.
        total_time (float): Total helper runtime.
        exp_result (list | None): Experiment execution results.

    Returns:
        int: Exit code.
    """
    table, exit_code = build_table_result(dependency_graph_time, total_time, exp_result)
    console.print("\n", table, "\n")
    return exit_code


def build_json_success_result(
    cmd_args,
    active_exp_present,
    dependency_graph_time,
    total_time,
    exp_result,
    captured_output,
):
    """Build the final JSON success payload.

    Args:
        cmd_args (argparse.Namespace): Parsed command-line arguments.
        active_exp_present (bool): Whether an active experiment was detected.
        dependency_graph_time (float): Time to build the dependency graph.
        total_time (float): Total helper runtime.
        exp_result (list): Results from experiment execution.
        captured_output (dict): Captured stdout/stderr grouped by phase.

    Returns:
        dict: Structured JSON success payload.
    """
    exit_code = sum(1 for res in exp_result if res["errors"])

    return {
        "success": exit_code == 0,
        "dry_run": cmd_args.dry_run,
        "profile_enabled": cmd_args.profile,
        "force": cmd_args.force,
        "restart": cmd_args.restart,
        "no_install": cmd_args.no_install,
        "active_experiment_detected": active_exp_present,
        "dependency_graph_time": dependency_graph_time,
        "total_time": total_time,
        "model_components": [
            {
                "name": res["model_component"],
                "success": not res["errors"],
                "errors": res["errors"],
                "time": res["time"],
            }
            for res in exp_result
        ],
        "captured_output": captured_output,
        "message": (
            "Experiment completed successfully."
            if exit_code == 0
            else "Experiment completed with model component failures."
        ),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def build_json_error_result(
    cmd_args,
    active_exp_present,
    error,
    captured_output,
    dependency_graph_time=None,
    total_time=None,
):
    """Build the final JSON error payload.

    Args:
        cmd_args (argparse.Namespace): Parsed command-line arguments.
        active_exp_present (bool): Whether an active experiment was detected.
        error (ExperimentHelperError): Structured helper error.
        captured_output (dict): Captured stdout/stderr grouped by phase.
        dependency_graph_time (float | None): Time to build dependency graph, if known.
        total_time (float | None): Total helper runtime, if known.

    Returns:
        dict: Structured JSON error payload.
    """
    return {
        "success": False,
        "dry_run": cmd_args.dry_run,
        "profile_enabled": cmd_args.profile,
        "force": cmd_args.force,
        "restart": cmd_args.restart,
        "no_install": cmd_args.no_install,
        "active_experiment_detected": active_exp_present,
        "dependency_graph_time": dependency_graph_time,
        "total_time": total_time,
        "phase": error.phase,
        "error": {
            "type": error.error_type,
            "detail": error.message,
        },
        "captured_output": captured_output,
        "message": error.message,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def run_experiment(mcm, console, dry_run=False, is_profile=False):
    """Execute all model components included within the dependency graph.

    Args:
        mcm (ModelComponentManager): The manager used to execute the graph.
        console (rich.console.Console): Console for displaying output.
        dry_run (bool): Whether this is a dry run.
        is_profile (bool): Whether execution should be profiled.

    Returns:
        list: Experimental results.

    Raises:
        ExperimentHelperError: If plugin arguments are invalid.
    """
    exp_result = []
    try:
        if is_profile:
            profile = cProfile.Profile()
            profile.enable()

        exp_result, _experiment_graph = mcm.build_experiment_graph_result(
            dry_run=dry_run
        )

        if is_profile:
            profile.disable()
            profile.dump_stats("firewheel_profile.prof")
    except TypeError:
        exc_type, exc_value, exc_traceback = sys.exc_info()
        # It turns out the traceback only gives infrastructure functions here,
        # not any indication of which plugin class was the root of the error.
        exc_str = "".join(
            traceback.format_exception(exc_type, exc_value, exc_traceback)
        )
        console.print(
            "\nAborting experiment graph processing!"
            "\n[error]ERROR:[/error] Invalid arguments to experiment graph plugin."
        )
        console.print(f"\nDetails: {exc_str}")
        raise ExperimentHelperError(
            "Invalid arguments to experiment graph plugin.",
            "invalid_plugin_arguments",
            "execution",
        ) from None

    return exp_result


def determine_active_experiment(cmd_args):
    """Determine whether an active experiment is present.

    Args:
        cmd_args (argparse.Namespace): Parsed arguments.

    Returns:
        bool: Whether an active experiment is present.
    """
    active_exp_present = False
    if cmd_args.restart:
        mm_api = minimegaAPI()
        if vrm_api.get_experiment_launch_time() is not None or mm_api.mm_vms():
            active_exp_present = True
    return active_exp_present


def maybe_restart_environment(cmd_args, console, active_exp_present):
    """Restart the environment if requested.

    Args:
        cmd_args (argparse.Namespace): Parsed arguments.
        console (rich.console.Console): Console for text output.
        active_exp_present (bool): Whether an active experiment is present.

    Raises:
        ExperimentHelperError: If environment restart fails.
    """
    if cmd_args.force is True or (cmd_args.restart and active_exp_present is True):
        try:
            console.print("Cleaning up any running experiments.")
            FirewheelCLI().onecmd("restart")
            console.print("All running experiments have been cleared.")
        except OSError as exc:
            raise ExperimentHelperError(
                f"Failed to restart the environment: {exc}",
                "environment_restart_failed",
                "environment_prepare",
            ) from exc


def initialize_captured_output():
    """Initialize the phase-based captured output structure.

    Returns:
        dict: Empty stdout/stderr buckets for each phase.
    """
    return {
        "environment_prepare": {"stdout": "", "stderr": ""},
        "model_component_resolution": {"stdout": "", "stderr": ""},
        "dependency_graph": {"stdout": "", "stderr": ""},
        "execution": {"stdout": "", "stderr": ""},
    }


def append_phase_capture(captured_output, phase, stdout_text, stderr_text):
    """Append captured output for a phase.

    Args:
        captured_output (dict): The aggregate captured output structure.
        phase (str): Phase name.
        stdout_text (str): Captured stdout text.
        stderr_text (str): Captured stderr text.
    """
    captured_output[phase]["stdout"] += stdout_text
    captured_output[phase]["stderr"] += stderr_text


def main():
    """Execute the main logic of the experiment helper."""
    console = Console(theme=cli_output_theme)

    total_start = datetime.now()
    parser = create_cli_parser()
    cmd_args = parser.parse_args()

    json_mode = cmd_args.format == "json"

    if json_mode and cmd_args.no_install is not False:
        error = ExperimentHelperError(
            "JSON output requires non-interactive execution. Re-run with --no-install.",
            "interactive_install_possible",
            "argument_validation",
        )
        result = build_json_error_result(
            cmd_args=cmd_args,
            active_exp_present=False,
            error=error,
            captured_output={},
        )
        print(json.dumps(result, indent=2))
        sys.exit(1)

    captured_output = initialize_captured_output()

    active_exp_present = False
    dependency_graph_time = None

    try:
        active_exp_present = determine_active_experiment(cmd_args)

        if json_mode:
            _, stdout_text, stderr_text = run_phase_with_capture(
                maybe_restart_environment,
                cmd_args,
                console,
                active_exp_present,
            )
            append_phase_capture(
                captured_output, "environment_prepare", stdout_text, stderr_text
            )
        else:
            maybe_restart_environment(cmd_args, console, active_exp_present)

        if json_mode:
            initial_mc_list, stdout_text, stderr_text = run_phase_with_capture(
                get_mc_list,
                cmd_args.model_component,
                install_mcs=cmd_args.no_install,
            )
            append_phase_capture(
                captured_output, "model_component_resolution", stdout_text, stderr_text
            )
        else:
            initial_mc_list = get_mc_list(
                cmd_args.model_component,
                install_mcs=cmd_args.no_install,
            )

        ds = datetime.now()
        mcm = ModelComponentManager(console=console)

        try:
            if json_mode:
                _, stdout_text, stderr_text = run_phase_with_capture(
                    mcm.build_dependency_graph,
                    initial_mc_list,
                    install_mcs=cmd_args.no_install,
                )
                append_phase_capture(
                    captured_output, "dependency_graph", stdout_text, stderr_text
                )
            else:
                mcm.build_dependency_graph(
                    initial_mc_list,
                    install_mcs=cmd_args.no_install,
                )
        except UnsatisfiableDependenciesError:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            exc_str = "".join(
                traceback.format_exception(exc_type, exc_value, exc_traceback)
            )
            if json_mode:
                raise ExperimentHelperError(
                    exc_str,
                    "unsatisfiable_dependencies",
                    "dependency_graph",
                ) from None

            console.print(
                "[error]ERROR:[/error] Unable to build model component dependency graph due to the "
                f"following error:\n\n{exc_str}\n\nNo Model Components were evaluated and no restart is "
                "required. "
            )
            sys.exit(1)

        de = datetime.now()
        dependency_graph_time = (de - ds).total_seconds()

        if json_mode:
            exp_result, stdout_text, stderr_text = run_phase_with_capture(
                run_experiment,
                mcm,
                console,
                cmd_args.dry_run,
                cmd_args.profile,
            )
            append_phase_capture(captured_output, "execution", stdout_text, stderr_text)
        else:
            exp_result = run_experiment(
                mcm, console, cmd_args.dry_run, cmd_args.profile
            )

        total_end = datetime.now()
        total_time = (total_end - total_start).total_seconds()

        if json_mode:
            result = build_json_success_result(
                cmd_args=cmd_args,
                active_exp_present=active_exp_present,
                dependency_graph_time=dependency_graph_time,
                total_time=total_time,
                exp_result=exp_result,
                captured_output=captured_output,
            )
            print(json.dumps(result, indent=2))
            exit_code = sum(1 for res in exp_result if res["errors"])
            sys.exit(exit_code)

        exit_code = render_table(
            console,
            dependency_graph_time,
            total_time,
            exp_result,
        )
        sys.exit(exit_code)

    except ExperimentHelperError as exc:
        total_end = datetime.now()
        total_time = (total_end - total_start).total_seconds()

        if json_mode:
            result = build_json_error_result(
                cmd_args=cmd_args,
                active_exp_present=active_exp_present,
                error=exc,
                captured_output=captured_output,
                dependency_graph_time=dependency_graph_time,
                total_time=total_time,
            )
            print(json.dumps(result, indent=2))
            sys.exit(1)

        console.print(f"[error]ERROR:[/error] {exc.message}")
        sys.exit(1)


if __name__ == "__main__":
    main()
