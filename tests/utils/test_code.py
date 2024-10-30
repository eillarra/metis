import time

from metis.utils.code import print_runtime


@print_runtime
def sample_function():  # noqa: D103
    time.sleep(1)


def test_print_runtime(capsys):
    """Test the print_runtime decorator."""
    sample_function()
    captured = capsys.readouterr()
    assert "Function sample_function took " in captured.out
