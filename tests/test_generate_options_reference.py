"""Tests for ``tools/generate_options_reference.py``.

The extractor reads the shipped ``parameters.c`` and small C snippets: no build and no run.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

pytestmark = [pytest.mark.unit, pytest.mark.timeout(30)]

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'generate_options_reference', ROOT / 'tools' / 'generate_options_reference.py'
)
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


def test_page_lists_every_fixed_option_that_parameters_c_reads():
    """Every option with a fixed name that ``parameters.c`` reads has a row, the time options
    read with ``PetscOptionsGetReal`` included; the array options stand in the text below."""
    source = (ROOT / 'parameters.c').read_text()
    read = re.findall(r'PetscOptionsGet(\w+)\s*\([^;"]*"(-\w+)"', source)
    fixed = {name for kind, name in read if kind != 'StringArray'}
    listed = [row[0] for row in generator.extract_options(ROOT / 'parameters.c')]
    assert {'-dtmacro', '-t0'} <= fixed
    assert set(listed) == fixed
    assert len(listed) == len(set(listed))


def test_extractor_reads_type_default_and_description(tmp_path):
    """A row takes the type from the getter, the default from the SPIDER helper and the
    description from the comment on the same line; a repeated option gives one row, and an option
    behind a prefix gives none."""
    source = tmp_path / 'parameters.c'
    source.write_text(
        'ierr = PetscOptionsGetPositiveInt("-n",&n, 200 ,NULL);CHKERRQ(ierr);\n'
        'ierr = PetscOptionsGetReal(NULL,NULL,"-dtmacro",&dt,NULL);CHKERRQ(ierr); // years  \n'
        'ierr = PetscOptionsGetReal(NULL,NULL,"-dtmacro",&dt,NULL);CHKERRQ(ierr); // s\n'
        'ierr = PetscOptionsGetInt(NULL,"melt_","-TYPE",&type,NULL);CHKERRQ(ierr);\n'
    )
    assert generator.extract_options(source) == [
        ('-n', 'positive integer', '200', ''),
        ('-dtmacro', 'scalar', '', 'years'),
    ]
    source.write_text('/* "-n" */\n')
    assert generator.extract_options(source) == []
