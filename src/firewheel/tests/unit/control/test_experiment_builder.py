import os
import sys
import shutil
import tempfile
from unittest.mock import Mock

import yaml
import pytest

import firewheel.control.model_component as model_component_module
from firewheel.control.experiment_builder import (
    build_experiment,
    ExperimentBuildRequest,
)
from firewheel.control.model_component_exceptions import ModelComponentImportError
from firewheel.tests.unit.test_utils import cleanup_repo_db, initalize_repo_db
from firewheel.control.model_component_spec import (
    ModelComponentSpec,
    ModelComponentSpecError,
    build_model_components,
    parse_model_component_spec,
)


@pytest.fixture
def experiment_build_repo():
    base_dir = tempfile.mkdtemp()
    repo_dir = "repo"
    mc_dir = os.path.join(base_dir, repo_dir, "mc")
    os.makedirs(mc_dir)

    manifest = {
        "name": "test.build",
        "attributes": {"depends": [], "provides": ["test.build"]},
        "model_components": {"depends": []},
        "plugin": "plugin.py",
    }
    with open(os.path.join(mc_dir, "MANIFEST"), "w", encoding="utf8") as f:
        f.write(yaml.safe_dump(manifest))

    plugin = """
from firewheel.control.experiment_graph import AbstractPlugin, ExperimentGraph, Vertex

class BuildPlugin(AbstractPlugin):
    def run(self, *args, **kwargs):
        if self.g is None:
            self.g = ExperimentGraph()
        vertex = Vertex(self.g, name="built")
        vertex.args = list(args)
        vertex.kwargs = dict(kwargs)
"""
    with open(os.path.join(mc_dir, "plugin.py"), "w", encoding="utf8") as f:
        f.write(plugin)

    repository_db = initalize_repo_db()
    repository_db.add_repository({"path": os.path.join(base_dir, repo_dir)})

    try:
        yield repository_db
    finally:
        shutil.rmtree(base_dir)
        cleanup_repo_db(repository_db)
        sys.modules.pop("test.build", None)


def test_parse_model_component_spec_keyword_and_positional_args():
    spec = parse_model_component_spec("mc:arg1:arg2:key=value")

    assert spec.name == "mc"
    assert spec.plugin_args == {"": ["arg1", "arg2"], "key": "value"}


def test_parse_model_component_spec_rejects_malformed_keyword_arg():
    with pytest.raises(ModelComponentSpecError):
        parse_model_component_spec("mc:a=b=c")


def test_build_model_components_accepts_strings_and_structured_specs(
    experiment_build_repo,
):
    components = build_model_components(
        [
            "test.build:pos:key=value",
            ModelComponentSpec("test.build", {"other": "value"}),
        ],
        repository_db=experiment_build_repo,
        install_mcs=False,
    )

    assert [component.name for component in components] == [
        "test.build",
        "test.build",
    ]
    assert components[0].arguments == {"plugin": {"": ["pos"], "key": "value"}}
    assert components[1].arguments == {"plugin": {"other": "value"}}


def test_model_component_spec_from_app_style_args():
    spec = ModelComponentSpec.from_args(
        "test.build",
        positional=["pos1", "pos2"],
        keyword={"key": "value"},
    )

    assert spec.name == "test.build"
    assert spec.plugin_args == {"key": "value", "": ["pos1", "pos2"]}
    assert spec.describe() == {
        "name": "test.build",
        "plugin_args": {"key": "value", "": ["pos1", "pos2"]},
    }


def test_build_model_components_rejects_prebuilt_components(experiment_build_repo):
    component = build_model_components(
        ["test.build"], repository_db=experiment_build_repo
    )[0]

    with pytest.raises(TypeError, match="not ModelComponent"):
        build_model_components([component], repository_db=experiment_build_repo)


def test_build_experiment_returns_graph_and_provenance(experiment_build_repo):
    request = ExperimentBuildRequest(
        specs=[
            ModelComponentSpec.from_args(
                "test.build",
                positional=["pos"],
                keyword={"key": "value"},
            )
        ],
        upload_files=False,
    )

    result = build_experiment(
        request,
        repository_db=experiment_build_repo,
    )

    assert result.request == request
    assert result.success is True
    assert result.experiment_graph is not None
    vertex = result.experiment_graph.find_vertex("built")
    assert vertex.args == ["pos"]
    assert vertex.kwargs == {"key": "value"}
    assert result.provenance["resolved_order"] == ["test.build"]
    assert result.provenance["upload_files"] is False
    assert result.execution[0].model_component == "test.build"
    assert result.execution[0].errors is False
    assert result.provenance["execution"][0]["model_component"] == "test.build"
    assert result.provenance["input_specs"] == [
        {"name": "test.build", "plugin_args": {"key": "value", "": ["pos"]}}
    ]
    assert result.provenance["graph_summary"] == {"vertices": 1, "edges": 0}
    assert "dependency_graph_json" in result.provenance

    summary = result.to_summary()
    assert summary["success"] is True
    assert summary["request"] == {
        "specs": [
            {"name": "test.build", "plugin_args": {"key": "value", "": ["pos"]}}
        ],
        "install_mcs": False,
        "dry_run": False,
        "upload_files": False,
        "attribute_defaults_config": None,
    }
    assert summary["execution"][0]["model_component"] == "test.build"


@pytest.fixture
def upload_files(monkeypatch):
    upload = Mock()
    monkeypatch.setattr(model_component_module.ModelComponent, "upload_files", upload)
    return upload


def test_build_experiment_does_not_upload_when_disabled(
    experiment_build_repo, upload_files
):
    result = build_experiment(
        ExperimentBuildRequest(specs=["test.build"], upload_files=False),
        repository_db=experiment_build_repo,
    )

    assert result.experiment_graph is not None
    upload_files.assert_not_called()


def test_build_experiment_uploads_when_enabled(experiment_build_repo, upload_files):
    build_experiment(
        ExperimentBuildRequest(specs=["test.build"], upload_files=True),
        repository_db=experiment_build_repo,
    )

    upload_files.assert_called_once_with()


def test_build_experiment_rejects_unknown_spec_type():
    with pytest.raises(TypeError):
        build_experiment(ExperimentBuildRequest(specs=[object()]))


def test_build_experiment_provenance_parses_string_specs(experiment_build_repo):
    result = build_experiment(
        ExperimentBuildRequest(specs=["test.build:pos:key=value"]),
        repository_db=experiment_build_repo,
    )

    expected_spec = {
        "name": "test.build",
        "plugin_args": {"": ["pos"], "key": "value"},
    }
    assert result.provenance["input_specs"] == [expected_spec]
    assert result.to_summary()["request"]["specs"] == [expected_spec]


def test_build_experiment_records_grouping_for_repeated_components(
    experiment_build_repo,
):
    result = build_experiment(
        ExperimentBuildRequest(specs=["test.build:first", "test.build:second"]),
        repository_db=experiment_build_repo,
    )

    assert [
        (mc["arguments"]["plugin"][""], mc["grouping"])
        for mc in result.model_components
    ] == [(["first"], 0), (["second"], 1)]
    assert result.provenance["resolved_order"] == ["test.build", "test.build"]


def test_model_component_describe_returns_independent_copy(experiment_build_repo):
    component = build_model_components(
        ["test.build:pos:key=value"], repository_db=experiment_build_repo
    )[0]

    description = component.describe()
    description["arguments"]["plugin"]["key"] = "changed"
    description["arguments"]["plugin"][""].append("extra")
    description["manifest"]["name"] = "changed"
    description["attribute_provides"].append("changed")

    assert component.arguments == {"plugin": {"": ["pos"], "key": "value"}}
    assert component.manifest["name"] == "test.build"
    assert component.get_attribute_provides() == ["test.build"]


def test_build_model_components_does_not_share_spec_arguments(
    experiment_build_repo,
):
    spec = ModelComponentSpec.from_args(
        "test.build", positional=["pos"], keyword={"key": "value"}
    )

    component = build_model_components([spec], repository_db=experiment_build_repo)[0]
    component.arguments["plugin"]["key"] = "changed"
    component.arguments["plugin"][""].append("extra")

    assert spec.plugin_args == {"key": "value", "": ["pos"]}


def _build_plugin_path(repository_db):
    component = build_model_components(["test.build"], repository_db=repository_db)[0]
    return os.path.join(component.path, "plugin.py")


def _write_build_plugin(repository_db, source):
    with open(_build_plugin_path(repository_db), "w", encoding="utf8") as f:
        f.write(source)


def test_build_experiment_reports_failed_model_component(experiment_build_repo):
    # A missing plugin file is reported as an execution error, not raised.
    os.remove(_build_plugin_path(experiment_build_repo))

    result = build_experiment(
        ExperimentBuildRequest(specs=["test.build"]),
        repository_db=experiment_build_repo,
    )

    assert result.success is False
    assert [record.errors for record in result.execution] == [True]
    assert result.provenance["execution"][0]["errors"] is True
    assert result.to_summary()["success"] is False


def test_build_experiment_propagates_plugin_import_errors(experiment_build_repo):
    _write_build_plugin(experiment_build_repo, "raise ImportError('broken plugin')\n")

    with pytest.raises(ModelComponentImportError):
        build_experiment(
            ExperimentBuildRequest(specs=["test.build"]),
            repository_db=experiment_build_repo,
        )


def test_build_experiment_propagates_plugin_argument_errors(experiment_build_repo):
    _write_build_plugin(
        experiment_build_repo,
        """
from firewheel.control.experiment_graph import AbstractPlugin

class BuildPlugin(AbstractPlugin):
    def run(self):
        pass
""",
    )
    console = Mock()

    with pytest.raises(TypeError):
        build_experiment(
            ExperimentBuildRequest(specs=["test.build:unexpected"]),
            repository_db=experiment_build_repo,
            console=console,
        )

    console.print.assert_called_once()
    assert "test.build" in console.print.call_args.args[0]


def test_build_experiment_dry_run_does_not_run_plugin_or_upload(
    experiment_build_repo, upload_files
):
    result = build_experiment(
        ExperimentBuildRequest(
            specs=["test.build:pos"], dry_run=True, upload_files=True
        ),
        repository_db=experiment_build_repo,
    )

    assert result.success is True
    assert result.experiment_graph is None
    assert "graph_summary" not in result.provenance
    assert result.provenance["dry_run"] is True
    assert result.provenance["resolved_order"] == ["test.build"]
    upload_files.assert_not_called()


def test_parse_model_component_spec_name_only():
    assert parse_model_component_spec("mc") == ModelComponentSpec("mc", {})


def test_parse_model_component_spec_preserves_positional_order():
    spec = parse_model_component_spec("mc:3:1:2")

    assert spec.plugin_args == {"": ["3", "1", "2"]}


def test_parse_model_component_spec_allows_empty_keyword_value():
    spec = parse_model_component_spec("mc:key=")

    assert spec.plugin_args == {"key": ""}


def test_build_model_components_passes_install_flag(experiment_build_repo):
    components = build_model_components(
        ["test.build", ModelComponentSpec("test.build")],
        repository_db=experiment_build_repo,
        install_mcs=False,
    )

    assert [component._install for component in components] == [False, False]


def test_build_experiment_passes_install_flag_to_components(
    experiment_build_repo, monkeypatch
):
    install = Mock()
    monkeypatch.setattr(model_component_module, "ModelComponentInstall", install)

    build_experiment(
        ExperimentBuildRequest(specs=["test.build"], install_mcs=True),
        repository_db=experiment_build_repo,
    )

    install.assert_called_once()
    install.return_value.run_install_script.assert_called_once_with(insecure=True)


@pytest.mark.parametrize(
    ("spec", "message"),
    [
        (":value", "Missing model component name"),
        ("mc:", "Empty argument"),
        ("mc::value", "Empty argument"),
        ("mc:ip=fe80::1", "cannot contain ':'"),
        ("mc:=value", "empty name"),
        ("mc:=value:pos", "empty name"),
        ("mc:key=1:key=2", "given more than once"),
        ("mc:key=a=b", "Malformed argument"),
    ],
)
def test_parse_model_component_spec_rejects_ambiguous_specs(spec, message):
    with pytest.raises(ModelComponentSpecError, match=message):
        parse_model_component_spec(spec)


def test_model_component_spec_from_args_rejects_empty_keyword_name():
    with pytest.raises(ModelComponentSpecError, match="non-empty name"):
        ModelComponentSpec.from_args("mc", positional=["pos"], keyword={"": "v"})
