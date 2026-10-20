import pytest
from pydantic import ValidationError

from tone_matcher.validation.models import PatchIssue, Severity


def test_severity_values_are_the_portuguese_labels_used_in_the_cli_output():
    assert Severity.ERROR.value == "erro"
    assert Severity.WARNING.value == "aviso"


def test_patch_issue_is_immutable():
    issue = PatchIssue(path="device", rule="DEV-01", severity=Severity.ERROR, message="x")

    with pytest.raises(ValidationError):
        issue.message = "outra"
