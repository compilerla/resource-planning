#!/usr/bin/env bash
set -eu

# run normal pytests
coverage run -m pytest tests/pytest

# clean out old coverage results
rm -rf resource_planning/static/coverage

coverage html --directory resource_planning/static/coverage
