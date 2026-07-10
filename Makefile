.PHONY: format-check lint test test-security-boundaries build-ci governance-check

format-check:
	git diff --check

lint:
	python3 -m compileall -q scripts/governance Tests/Governance
	python3 scripts/governance/validate_repository.py --root .

test:
	python3 -m unittest discover -s Tests/Governance -p 'test_*.py' -v

test-security-boundaries:
	python3 -m unittest Tests.Governance.test_security_boundaries -v

governance-check: format-check lint test test-security-boundaries

build-ci: governance-check
	@echo "Governance-only phase verified; no Swift/Xcode target exists."
