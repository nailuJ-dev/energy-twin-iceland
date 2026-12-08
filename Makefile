.PHONY: doctor foundation check p01 p02 p03 p04 p05 p06 p07 p08 demo benchmark agents-sync agents-check

doctor:
	./scripts/bootstrap.sh
foundation:
	python3 scripts/check_foundation.py
	python3 -m unittest discover -s tests/foundation -v
agents-check:
	python3 scripts/sync_agent_guidance.py --check
agents-sync:
	python3 scripts/sync_agent_guidance.py
p01:
	./scripts/check_p01.sh
p02:
	./scripts/check_p02.sh
p03:
	./scripts/check_p03.sh
p04:
	./scripts/check_p04.sh
p05:
	./scripts/check_p05.sh
p06:
	./scripts/check_p06.sh
p07:
	./scripts/check_p07.sh
p08:
	./scripts/check_p08.sh
check:
	./scripts/check.sh
demo:
	./scripts/demo.sh
benchmark:
	./scripts/benchmarks.sh
