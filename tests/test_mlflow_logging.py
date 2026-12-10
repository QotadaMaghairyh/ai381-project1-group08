"""Check the real logging API contract without fitting models or using a server."""

import ast
import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, create_autospec

if importlib.util.find_spec("mlflow") is not None:
    from mlflow.sklearn import log_model
else:
    log_model = None

TRAINING_FILE = Path(__file__).resolve().parents[1] / "src/train/train_mlflow.py"


def logging_code(source):
    """Isolate the actual call and URI tag, avoiding the training entry point."""
    tree = ast.parse(source)
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    loop = next(node for node in main.body if isinstance(node, ast.For))
    run = next(node for node in loop.body if isinstance(node, ast.With))
    index = next(
        i for i, node in enumerate(run.body)
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Call)
        and ast.unparse(node.value.func) == "mlflow.sklearn.log_model"
    )
    return compile(ast.Module(body=run.body[index:index + 2], type_ignores=[]), str(TRAINING_FILE), "exec")


@unittest.skipIf(log_model is None, "MLflow is not installed; requires the declared MLflow dependency")
class TestMlflowLogging(unittest.TestCase):
    def test_logging_matches_api_and_preserves_model_uri(self):
        info = SimpleNamespace(model_uri="runs:/test-run/model")
        # Autospec enforces the installed MLflow API, including required args.
        logger = create_autospec(log_model, return_value=info)
        set_tag = Mock()
        model, signature, example = object(), object(), object()
        frame = Mock()
        frame.head.return_value = example
        namespace = {
            "mlflow": SimpleNamespace(
                sklearn=SimpleNamespace(log_model=logger), set_tag=set_tag,
            ),
            "model": model,
            "signature": signature,
            "X_te": frame,
        }

        exec(logging_code(TRAINING_FILE.read_text()), namespace)

        logger.assert_called_once_with(
            model, artifact_path="model", signature=signature, input_example=example,
        )
        frame.head.assert_called_once_with(3)
        set_tag.assert_called_once_with("model_uri", info.model_uri)


if __name__ == "__main__":
    unittest.main()
